# Member 3 - Customer Purchase Prediction

Member 3 predicts whether a customer will make a delivered purchase within 30 days.

## Dataset and target

- Source: root `Dataset/` Olist CSV files.
- Customer identifier: `customer_unique_id`.
- Historical features end at cutoff `2018-07-30`.
- Future observation window ends `2018-08-29`.
- Target is 1 when that customer has a delivered order in `(cutoff, cutoff + 30 days]`.

## Features

`Recency`, `Frequency`, `Monetary`, `AvgOrderValue`, `TotalQuantity`, and `ProductDiversity`.

## Run

Commands are relative to the project root:

```powershell
python src\feature_engineering.py
python src\train.py
python src\predict.py
python -m unittest tests.test_member3
```

## Artifacts

- Dataset: `Member3_Customer_Purchase_Prediction/data/customer_purchase_prediction_generated.csv`
- Models: `Member3_Customer_Purchase_Prediction/models/`
- Scaler: `models/feature_scaler.joblib`
- Configuration: `models/training_config.json`
- Experiment results: `models/experiment_results.json`
- Test predictions: `models/test_predictions.csv`
- Test split manifest: `models/test_split_manifest.json`

## Known limitations

The positive class is extremely rare. PR-AUC, recall, precision, and confusion matrices are more informative than accuracy. Threshold optimization is sensitive to the small validation-positive count.

## Models

The required final inference model is the PyTorch MLP `mlp_1`. It is saved as
`models/customer_purchase_mlp.pt` and loaded by `src/predict.py`.

Balanced logistic regression is retained as a baseline in
`models/customer_purchase_logistic.joblib`. The full comparison is in
`models/experiment_results.json`.

## Monetary calculation

Monetary uses summed `payment_value` for an order when available. It does not
add item freight on top of payment value. If payment data is absent, it falls
back to the sum of item `price + freight_value`.
