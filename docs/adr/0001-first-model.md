# ADR 1: Retain the Random Forest for the prototype

**Status:** Current prototype decision

**Evidence date:** 18 November 2026

## Context

The classifier labels complete synthetic readings Normal, Warning or Critical. Missed Critical classifications and unnecessary alerts both matter for the demonstration.

## Options and decision

Retain the saved Random Forest. On the recorded patient-grouped holdout, it caught 33 of 35 Critical-labelled readings, compared with 27 for the Decision Tree and zero for the most-frequent baseline. It classified 12 of 148 Normal-labelled readings as Warning or Critical, compared with 90 for the tree and zero for the baseline. See the [comparison](../results/model_comparison_2026-11-18.md) and [confusion matrix](../results/first_model_confusion_matrix.png).

## Consequences

The forest gave better Critical recall and fewer Normal-to-Warning-or-Critical errors than the tested tree on this split. A single tree would be easier to inspect. The forest still missed two Critical-labelled readings and the rule-generated labels limit what the results establish. The [saved-model audit](../results/model_comparison_2026-11-18.md#saved-model-training-provenance) verified that all 15 test patients were held out during fitting. The synthetic split may have influenced model selection. Keep rule-based incomplete-event alerts distinct from model predictions.
