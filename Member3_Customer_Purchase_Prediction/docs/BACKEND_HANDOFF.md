# Backend Handoff - Member 5

## Module

```python
from src.predict import predict_customer, predict_customers
```

Run Python imports from the project root.

## Single-customer contract

```python
def predict_customer(
    customer_features: dict[str, float] | list[float],
) -> dict[str, float | int]:
```

When passing a dictionary, all six keys are required and no extra keys are accepted.

Exact feature order:

1. `Recency`
2. `Frequency`
3. `Monetary`
4. `AvgOrderValue`
5. `TotalQuantity`
6. `ProductDiversity`

Output:

```json
{
  "probability": 0.7144270539283752,
  "predicted_class": 1,
  "threshold": 0.6920322179794312
}
```

## Batch contract

```python
predict_customers(customer_features_dataframe)
```

The DataFrame must contain the exact feature names as columns in the listed order. The result is a list of prediction dictionaries.

## Example

```python
from src.predict import predict_customer

result = predict_customer({
    "Recency": 45,
    "Frequency": 2,
    "Monetary": 250.0,
    "AvgOrderValue": 125.0,
    "TotalQuantity": 3,
    "ProductDiversity": 2,
})
```

## Errors

- `ValueError`: missing/extra keys, wrong sequence length, nonnumeric or negative features, invalid threshold.
- `FileNotFoundError`: training artifacts missing. Run `python src/train.py`.

Inference loads artifacts only and never retrains the model.
