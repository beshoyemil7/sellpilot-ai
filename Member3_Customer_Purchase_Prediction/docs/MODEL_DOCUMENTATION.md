# Model Documentation

## Feature definitions

- Recency: cutoff date minus the customer's most recent historical delivered purchase date, in days.
- Frequency: count of unique historical delivered order IDs.
- Monetary: sum of `payment_value` per order. For an order with no payment record,
  fall back to sum of item `price + freight_value`; freight is not added to payment totals.
- AvgOrderValue: Monetary divided by Frequency.
- TotalQuantity: sum of unique order-item line IDs.
- ProductDiversity: count of unique historical product IDs.

## Target and leakage prevention

Only delivered orders are valid purchases. Customer IDs are mapped through `customer_unique_id`. Historical features use orders on or before the cutoff. Future delivered orders only set the binary target. Canceled, unavailable, invoiced, and processing orders are excluded from valid purchase history and target evidence.

## Model

The PyTorch MLP returns raw logits:

`Linear(input,64) -> ReLU -> Dropout(optional) -> Linear(64,32) -> ReLU -> Dropout(optional) -> Linear(32,1)`

Training uses `BCEWithLogitsLoss` with positive-class weight `negative_count / positive_count`. Probabilities are generated with `torch.sigmoid` only during evaluation and inference.

The logistic regression baseline uses `class_weight="balanced"` and is trained on the identical 70/15/15 split.

## Evaluation

The test set is not used for scaling, model selection, or threshold selection. The validation data determines threshold and model selection. The test set is evaluated once.

## Verified results

Primary model: PyTorch `mlp_1`. Validation PR-AUC `0.003147`, ROC-AUC `0.556964`, threshold `0.6920322179794312`.

PyTorch default-threshold test:
- Accuracy `0.737996`
- Precision `0.002649`
- Recall `0.346154`
- F1 `0.005259`
- ROC-AUC `0.617460`
- PR-AUC `0.002956`
- Confusion matrix `[[9582,3388],[17,9]]`

PyTorch optimized-threshold test:
- Accuracy `0.989535`
- Precision `0.000000`
- Recall `0.000000`
- F1 `0.000000`
- ROC-AUC `0.617460`
- PR-AUC `0.002956`
- Confusion matrix `[[12860,110],[26,0]]`

Logistic baseline validation PR-AUC `0.003224`, ROC-AUC `0.553271`, threshold `0.8346163213380815`.

Logistic default-threshold test:
- Accuracy `0.631733`
- Precision `0.002716`
- Recall `0.500000`
- F1 `0.005403`
- ROC-AUC `0.609522`
- PR-AUC `0.002784`
- Confusion matrix `[[8197,4773],[13,13]]`

The available features do not provide reliable positive-class discrimination.
