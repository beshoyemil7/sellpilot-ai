# Evaluation Handoff - Member 4

## Test export

- `Member3_Customer_Purchase_Prediction/models/test_predictions.csv`
- `Member3_Customer_Purchase_Prediction/models/test_split_manifest.json`
- `Member3_Customer_Purchase_Prediction/models/experiment_results.json`

`test_predictions.csv` contains PyTorch and logistic probabilities/labels plus `customer_unique_id` and `actual_label`. It contains 12,996 test customers: 12,970 negatives and 26 positives.

## Split

- Seed: `42`
- Train: 60,646 rows, 121 positives
- Validation: 12,996 rows, 26 positives
- Test: 12,996 rows, 26 positives
- Method: stratified 70/15/15 customer split

The scaler is fitted only on train rows. The test set is not used for feature scaling, model selection, or threshold selection.

## Final model

- Primary: PyTorch `mlp_1`
- PyTorch threshold: `0.6920322179794312`
- Logistic baseline threshold: `0.8346163213380815`
- Threshold objective: maximize validation F1, then precision, then threshold
- PyTorch artifact: `Member3_Customer_Purchase_Prediction/models/customer_purchase_mlp.pt`
- Logistic artifact: `Member3_Customer_Purchase_Prediction/models/customer_purchase_logistic.joblib`
- Scaler artifact: `Member3_Customer_Purchase_Prediction/models/feature_scaler.joblib`
- Configuration: `Member3_Customer_Purchase_Prediction/models/training_config.json`

## Reproduction

```powershell
python src\feature_engineering.py
python src\train.py
python -m unittest tests.test_member3
```
