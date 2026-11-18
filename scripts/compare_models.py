"""Compare models on the project's synthetic patient-grouped holdout.

This script reads the dataset and saved model. It does not overwrite them.
Results are educational and do not establish clinical validity.
"""

import hashlib
import json
import platform
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.dummy import DummyClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    recall_score,
)
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import make_pipeline
from sklearn.tree import DecisionTreeClassifier


ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "ml_readings.csv"
MODEL_PATH = ROOT / "models" / "first_model.joblib"
METADATA_PATH = ROOT / "models" / "first_model.json"

LABELS = ["Normal", "Warning", "Critical"]


def file_hash(path):
    """Return a SHA-256 fingerprint for a file."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    data = pd.read_csv(DATA_PATH)
    data = data.dropna(subset=["status"]).reset_index(drop=True)

    with METADATA_PATH.open(encoding="utf-8") as file:
        metadata = json.load(file)

    # Recreate the notebook's risk mapping and use the saved feature order.
    features = data.copy()
    features["risk_score"] = features["risk_level"].map(
        metadata["risk_mapping"]
    )

    feature_names = metadata["features"]
    X = features[feature_names]
    y = data["status"]
    groups = data["patient_id"]

    if X["risk_score"].isna().any():
        raise ValueError("At least one patient has an unknown risk level.")

    splitter = GroupShuffleSplit(
        n_splits=1,
        test_size=0.25,
        random_state=42,
    )

    train_index, test_index = next(
        splitter.split(X, y, groups=groups)
    )

    X_train = X.iloc[train_index]
    X_test = X.iloc[test_index]
    y_train = y.iloc[train_index]
    y_test = y.iloc[test_index]

    train_patients = set(groups.iloc[train_index])
    test_patients = set(groups.iloc[test_index])

    if not train_patients.isdisjoint(test_patients):
        raise ValueError("Patient overlap detected between train and test.")

    if "Critical" not in set(y_test):
        raise ValueError("The test set contains no Critical examples.")

    # The saved Random Forest was previously trained by the notebook.
    saved_forest = joblib.load(MODEL_PATH)

    # The alternative is trained only on the training patients.
    decision_tree = make_pipeline(
        SimpleImputer(strategy="median"),
        DecisionTreeClassifier(
            max_depth=5,
            class_weight="balanced",
            random_state=42,
        ),
    )
    decision_tree.fit(X_train, y_train)

    baseline = DummyClassifier(strategy="most_frequent")
    baseline.fit(X_train, y_train)

    models = {
        "Most-frequent baseline": baseline,
        "Decision Tree": decision_tree,
        "Saved Random Forest": saved_forest,
    }

    print("SMART VITALS: SYNTHETIC MODEL COMPARISON")
    print("----------------------------------------")
    print(f"Dataset: {DATA_PATH.name}")
    print(f"Dataset SHA-256: {file_hash(DATA_PATH)}")
    print(f"Saved model SHA-256: {file_hash(MODEL_PATH)}")
    print(f"Python: {platform.python_version()}")
    print(f"scikit-learn: {sklearn.__version__}")
    print(f"pandas: {pd.__version__}")
    print(f"numpy: {np.__version__}")
    print(f"Features: {feature_names}")
    print("Split: GroupShuffleSplit, test_size=0.25, random_state=42")
    print(
        f"Training: {len(train_patients)} patients, "
        f"{len(X_train)} readings"
    )
    print(
        f"Testing: {len(test_patients)} patients, "
        f"{len(X_test)} readings"
    )
    print("Patient overlap:", len(train_patients & test_patients))
    print("Test labels:", y_test.value_counts().to_dict())
    print(
        "Decision Tree: max_depth=5, class_weight=balanced, "
        "random_state=42"
    )

    for name, model in models.items():
        predicted = model.predict(X_test)

        matrix = confusion_matrix(
            y_test,
            predicted,
            labels=LABELS,
        )

        critical_total = int((y_test == "Critical").sum())
        critical_caught = int(
            ((y_test == "Critical") & (predicted == "Critical")).sum()
        )
        critical_missed = critical_total - critical_caught

        normal_total = int((y_test == "Normal").sum())
        normal_flagged = int(
            ((y_test == "Normal") & (predicted != "Normal")).sum()
        )

        print(f"\n{name}")
        print("-" * len(name))
        print(f"Accuracy: {accuracy_score(y_test, predicted):.3f}")
        print(
            "Macro F1: "
            f"{f1_score(y_test, predicted, average='macro', zero_division=0):.3f}"
        )
        print(
            "Critical recall: "
            f"{recall_score(y_test, predicted, labels=['Critical'], average='macro', zero_division=0):.3f}"
        )
        print(
            f"Critical caught: {critical_caught}/{critical_total}; "
            f"missed: {critical_missed}"
        )
        print(
            f"Normal readings classified Warning or Critical: "
            f"{normal_flagged}/{normal_total}"
        )
        print("Confusion matrix: rows=actual, columns=predicted")
        print(
            pd.DataFrame(
                matrix,
                index=LABELS,
                columns=LABELS,
            ).to_string()
        )

    print("\nLIMITATIONS")
    print(
        "This is one patient-grouped holdout, not repeated evaluation."
    )
    print(
        "The labels were generated from synthetic rules; "
        "the scores do not demonstrate clinical safety."
    )
    print(
        "The saved forest is being evaluated on the notebook's recorded "
        "split. Confirm the dataset and training provenance before "
        "treating it as an independent holdout."
    )
    print(
        "This comparison does not change the saved model or dataset."
    )


if __name__ == "__main__":
    main()