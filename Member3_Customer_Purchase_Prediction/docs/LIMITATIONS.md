# Limitations

- The target is extremely imbalanced: 173 positives among 86,638 customers.
- The test split contains only 26 positives, so metric estimates have high variance.
- Validation PR-AUC is approximately `0.0032`, near the positive prevalence.
- The optimized threshold correctly avoids false positives in test but predicts no positives and has zero recall.
- The validation-optimized PyTorch threshold produced 110 false positives and no true positives on test.
- The default threshold predicts many negatives incorrectly and is not operationally reliable.
- Accuracy is misleading because a constant-negative classifier would appear highly accurate.
- The baseline six features capture only aggregate customer behavior and omit recency by order status, temporal sequences, and richer product/payment behavior.
- Threshold selection is unstable with only 26 validation positives.
- No external holdout from a later time range exists beyond the current Olist observation window.
