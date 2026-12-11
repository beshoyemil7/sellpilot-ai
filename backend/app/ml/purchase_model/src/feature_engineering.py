from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parents[1]
DATASET_DIR = PROJECT_DIR / "Dataset"
OUTPUT_PATH = PROJECT_DIR / "Member3_Customer_Purchase_Prediction" / "data" / "customer_purchase_prediction_generated.csv"
REQUIRED_FILES = {
    "customers": "olist_customers_dataset.csv",
    "orders": "olist_orders_dataset.csv",
    "items": "olist_order_items_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
}
FEATURE_COLUMNS = ["Recency", "Frequency", "Monetary", "AvgOrderValue", "TotalQuantity", "ProductDiversity"]
TARGET_COLUMN = "will_purchase_again"
FORECAST_DAYS = 30


def require_columns(frame: pd.DataFrame, required: Iterable[str], source: str) -> None:
    missing = sorted(set(required).difference(frame.columns))
    if missing:
        raise ValueError(f"{source} is missing required columns: {', '.join(missing)}")


def load_source_csv(filename: str) -> pd.DataFrame:
    path = DATASET_DIR / filename
    if not path.is_file():
        raise FileNotFoundError(f"Required dataset not found: {path}")
    frame = pd.read_csv(path)
    if frame.empty:
        raise ValueError(f"Required dataset is empty: {path}")
    return frame


def build_customer_purchase_dataset() -> tuple[pd.DataFrame, pd.Timestamp]:
    customers = load_source_csv(REQUIRED_FILES["customers"])
    orders = load_source_csv(REQUIRED_FILES["orders"])
    items = load_source_csv(REQUIRED_FILES["items"])
    payments = load_source_csv(REQUIRED_FILES["payments"])
    require_columns(customers, ["customer_id", "customer_unique_id"], REQUIRED_FILES["customers"])
    require_columns(orders, ["order_id", "customer_id", "order_status", "order_purchase_timestamp"], REQUIRED_FILES["orders"])
    require_columns(items, ["order_id", "order_item_id", "product_id", "price", "freight_value"], REQUIRED_FILES["items"])
    require_columns(payments, ["order_id", "payment_value"], REQUIRED_FILES["payments"])

    customers = customers[["customer_id", "customer_unique_id"]].dropna().drop_duplicates("customer_id")
    customers = customers.drop_duplicates("customer_id", keep="first")
    orders = orders[["order_id", "customer_id", "order_status", "order_purchase_timestamp"]].copy()
    orders["order_purchase_timestamp"] = pd.to_datetime(orders["order_purchase_timestamp"], errors="coerce")
    orders["order_status"] = orders["order_status"].astype("string").str.strip().str.lower()
    orders = orders.dropna(subset=["order_id", "customer_id", "order_purchase_timestamp"])
    orders = orders.drop_duplicates("order_id", keep="first")
    orders = orders.loc[orders.order_status.eq("delivered")].merge(customers, on="customer_id", how="inner", validate="many_to_one")
    if orders.empty:
        raise ValueError("No delivered orders map to valid customer_unique_id values")

    items = items[["order_id", "order_item_id", "product_id", "price", "freight_value"]].copy()
    items["price"] = pd.to_numeric(items.price, errors="coerce")
    items["freight_value"] = pd.to_numeric(items.freight_value, errors="coerce")
    items = items.dropna(subset=["order_id", "order_item_id", "product_id", "price", "freight_value"])
    items = items.loc[np.isfinite(items.price) & np.isfinite(items.freight_value) & items.price.ge(0) & items.freight_value.ge(0)]
    # A repeated order/item key is a duplicated line, not another unit.
    items = items.drop_duplicates(["order_id", "order_item_id"], keep="first")
    items["line_value"] = items.price + items.freight_value
    order_items = items.groupby("order_id", as_index=False).agg(
        order_monetary=("line_value", "sum"), quantity=("order_item_id", "nunique")
    )
    payments = payments[["order_id", "payment_value"]].copy()
    payments["payment_value"] = pd.to_numeric(payments["payment_value"], errors="coerce")
    payments = payments.dropna(subset=["order_id", "payment_value"])
    payments = payments.loc[payments["payment_value"].ge(0)]
    payment_totals = payments.groupby("order_id", as_index=False).agg(
        payment_monetary=("payment_value", "sum")
    )
    order_products = items[["order_id", "product_id"]].drop_duplicates()
    order_features = (
        orders.merge(order_items, on="order_id", how="inner", validate="one_to_one")
        .merge(payment_totals, on="order_id", how="left", validate="one_to_one")
    )
    # Payment total is the realized order value. Item total is only a fallback
    # when payment data is absent; freight is not added to payment totals.
    order_features["order_monetary"] = order_features["payment_monetary"].fillna(
        order_features["order_monetary"]
    )
    if order_features.empty:
        raise ValueError("No delivered orders have valid order items")

    # The latest delivered purchase date anchors a fully observed 30-day label window.
    cutoff = order_features.order_purchase_timestamp.max().normalize() - pd.Timedelta(days=FORECAST_DAYS)
    end = cutoff + pd.Timedelta(days=FORECAST_DAYS)
    if end > order_features.order_purchase_timestamp.max().normalize():
        raise ValueError("Insufficient data for a complete 30-day future window")
    historical = order_features.loc[order_features.order_purchase_timestamp.lt(cutoff)].copy()
    future = order_features.loc[
        order_features.order_purchase_timestamp.gt(cutoff)
        & order_features.order_purchase_timestamp.le(end)
    ]
    if historical.empty:
        raise ValueError("No delivered historical orders exist before cutoff")

    by_customer = historical.groupby("customer_unique_id").agg(
        LastPurchase=("order_purchase_timestamp", "max"),
        Frequency=("order_id", "nunique"),
        Monetary=("order_monetary", "sum"),
        TotalQuantity=("quantity", "sum"),
    )
    hist_products = historical[["order_id", "customer_unique_id"]].merge(order_products, on="order_id", how="inner", validate="many_to_many")
    diversity = hist_products.groupby("customer_unique_id").product_id.nunique()
    by_customer["ProductDiversity"] = diversity
    by_customer["Recency"] = (cutoff - by_customer.LastPurchase.dt.normalize()).dt.days
    by_customer["AvgOrderValue"] = by_customer.Monetary / by_customer.Frequency.clip(lower=1)
    future_ids = set(future.customer_unique_id.dropna())
    by_customer[TARGET_COLUMN] = by_customer.index.isin(future_ids).astype("int8")
    result = by_customer.reset_index().rename(columns={"index": "customer_unique_id"})
    result = result[["customer_unique_id"] + FEATURE_COLUMNS + [TARGET_COLUMN]]
    result[FEATURE_COLUMNS] = result[FEATURE_COLUMNS].apply(pd.to_numeric, errors="coerce")
    result[FEATURE_COLUMNS] = result[FEATURE_COLUMNS].replace([np.inf, -np.inf], np.nan).fillna(0)
    result = result.dropna(subset=["customer_unique_id"]).drop_duplicates("customer_unique_id")
    if (result.Recency < 0).any() or not result[TARGET_COLUMN].isin([0, 1]).all():
        raise ValueError("Generated recency or target values failed validation")
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(OUTPUT_PATH, index=False)
    return result, cutoff


def main() -> None:
    dataset, cutoff = build_customer_purchase_dataset()
    print(f"Dataset shape: {dataset.shape}")
    print(f"Cutoff date: {cutoff:%Y-%m-%d}; label window ends: {(cutoff + pd.Timedelta(days=FORECAST_DAYS)):%Y-%m-%d}")
    print(f"Feature columns: {FEATURE_COLUMNS}")
    print(f"Missing values: {int(dataset.isna().sum().sum())}")
    print(f"Target distribution:\n{dataset[TARGET_COLUMN].value_counts().sort_index()}")
    print(f"Saved dataset: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()


