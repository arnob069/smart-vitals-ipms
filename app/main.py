import json
import sqlite3
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Annotated

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StringConstraints

from app.clinician_api import router as clinician_router
from app.database import get_connection, initialize_database
from app.reading_store import get_patient, save_reading


PROJECT_ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = PROJECT_ROOT / "models" / "first_model.joblib"
METADATA_PATH = PROJECT_ROOT / "models" / "first_model.json"

# Prototype allowance for differences between sensor and server clocks.
FUTURE_TIMESTAMP_ALLOWANCE = timedelta(minutes=5)

model = joblib.load(MODEL_PATH)

with METADATA_PATH.open(encoding="utf-8") as file:
    metadata = json.load(file)

FEATURES = metadata["features"]
RISK_MAPPING = metadata["risk_mapping"]


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database()
    yield


app = FastAPI(
    title="Smart Vitals IPMS",
    description="Intelligent Patient Monitoring System - CMS22301",
    version="0.2.0",
    lifespan=lifespan,
)

app.include_router(clinician_router)


class VitalReading(BaseModel):
    diabetic: int = Field(ge=0, le=1)
    heart_rate: float = Field(gt=0)
    spo2: float = Field(ge=0, le=100)
    systolic_bp: float = Field(gt=0)
    diastolic_bp: float = Field(gt=0)
    temperature: float
    glucose: float | None = None
    risk_group: str


# Remove surrounding spaces before checking the identifier length.
ReadingIdentifier = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=100),
]


class IncomingReading(BaseModel):
    # Reject unexpected fields and non-finite numbers.
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    event_id: ReadingIdentifier
    patient_id: ReadingIdentifier
    timestamp: AwareDatetime
    heart_rate: float = Field(gt=0)
    spo2: float = Field(ge=0, le=100)
    systolic_bp: float = Field(gt=0)
    diastolic_bp: float = Field(gt=0)
    temperature: float
    glucose: float | None = Field(default=None, gt=0)


def classify_reading(reading: VitalReading):
    """Use the saved model and its original feature order."""
    if reading.risk_group not in RISK_MAPPING:
        raise HTTPException(
            status_code=422,
            detail="Risk group must be Low, Medium or High",
        )

    values = reading.model_dump(exclude={"risk_group"})
    values["risk_score"] = RISK_MAPPING[reading.risk_group]

    input_data = pd.DataFrame([values], columns=FEATURES)
    return str(model.predict(input_data)[0])


def find_matching_stored_reading(reading: IncomingReading):
    """Return the stored prediction only when all submitted fields match."""
    connection = get_connection()

    try:
        stored = connection.execute(
            """
            SELECT patient_id, timestamp, heart_rate, spo2, systolic_bp,
                   diastolic_bp, temperature, glucose, prediction
            FROM readings
            WHERE event_id = ?
            """,
            (reading.event_id,),
        ).fetchone()
    finally:
        connection.close()

    if stored is None:
        return None

    try:
        stored_time = datetime.fromisoformat(stored["timestamp"])

        if stored_time.tzinfo is None or stored_time.utcoffset() is None:
            return None

        stored_time = stored_time.astimezone(timezone.utc)
    except (TypeError, ValueError, OverflowError):
        return None

    submitted_time = reading.timestamp.astimezone(timezone.utc)

    matches = (
        stored["patient_id"] == reading.patient_id
        and stored_time == submitted_time
        and stored["heart_rate"] == reading.heart_rate
        and stored["spo2"] == reading.spo2
        and stored["systolic_bp"] == reading.systolic_bp
        and stored["diastolic_bp"] == reading.diastolic_bp
        and stored["temperature"] == reading.temperature
        and stored["glucose"] == reading.glucose
    )

    return stored["prediction"] if matches else None


@app.get("/health")
def health_check():
    return {
        "status": "running",
        "system": "Smart Vitals IPMS",
        "message": "Backend is working successfully",
    }


@app.post("/predict")
def predict_reading(reading: VitalReading):
    return {
        "prediction": classify_reading(reading),
        "message": "Simulated patient reading classified successfully",
    }


@app.post("/readings", status_code=201)
def receive_reading(reading: IncomingReading):
    # Capture the receipt time once so validation and storage use the same time.
    received_at = datetime.now(timezone.utc)
    measurement_time = reading.timestamp.astimezone(timezone.utc)

    if measurement_time > received_at + FUTURE_TIMESTAMP_ALLOWANCE:
        raise HTTPException(
            status_code=422,
            detail="Measurement timestamp cannot be more than 5 minutes in the future",
        )

    patient = get_patient(reading.patient_id)

    if patient is None:
        raise HTTPException(
            status_code=404,
            detail="Patient not found",
        )

    # Glucose is required for diabetic patients in this prototype.
    if patient["diabetic"] == 1 and reading.glucose is None:
        raise HTTPException(
            status_code=422,
            detail="Glucose is required for a diabetic patient",
        )

    if patient["diabetic"] == 0 and reading.glucose is not None:
        raise HTTPException(
            status_code=422,
            detail="Glucose must be null for a non-diabetic patient",
        )

    # Patient characteristics come from the stored profile.
    model_reading = VitalReading(
        diabetic=patient["diabetic"],
        risk_group=patient["risk_group"],
        heart_rate=reading.heart_rate,
        spo2=reading.spo2,
        systolic_bp=reading.systolic_bp,
        diastolic_bp=reading.diastolic_bp,
        temperature=reading.temperature,
        glucose=reading.glucose,
    )

    prediction = classify_reading(model_reading)

    record = model_reading.model_dump()
    record.update(
        event_id=reading.event_id,
        patient_id=reading.patient_id,
        timestamp=measurement_time.isoformat(),
        received_at=received_at.isoformat(),
        prediction=prediction,
    )

    try:
        save_reading(record)
    except sqlite3.IntegrityError as error:
        if error.sqlite_errorname in {
            "SQLITE_CONSTRAINT_PRIMARYKEY",
            "SQLITE_CONSTRAINT_UNIQUE",
        }:
            stored_prediction = find_matching_stored_reading(reading)

            if stored_prediction is not None:
                return JSONResponse(
                    status_code=200,
                    content={
                        "event_id": reading.event_id,
                        "patient_id": reading.patient_id,
                        "prediction": stored_prediction,
                        "stored": True,
                        "already_stored": True,
                        "message": "An identical reading was already stored.",
                    },
                )

            raise HTTPException(
                status_code=409,
                detail="A different reading with this event ID already exists",
            ) from error

        raise HTTPException(
            status_code=422,
            detail="Reading could not be saved because of a database constraint",
        ) from error

    return {
        "event_id": reading.event_id,
        "patient_id": reading.patient_id,
        "prediction": prediction,
        "stored": True,
        "message": "Simulated patient reading classified and saved successfully",
    }