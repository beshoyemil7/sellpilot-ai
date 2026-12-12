import pandas as pd

customers = pd.read_csv("Dataset/olist_customers_dataset.csv")
orders = pd.read_csv("Dataset/olist_orders_dataset.csv")
payments = pd.read_csv("Dataset/olist_order_payments_dataset.csv")

delivered_orders = orders[orders["order_status"] == "delivered"].copy()
delivered_orders["order_purchase_timestamp"] = pd.to_datetime(
    delivered_orders["order_purchase_timestamp"]
)

df = delivered_orders.merge(
    customers[["customer_id", "customer_unique_id"]],
    on="customer_id",
    how="inner",
)

order_payments = payments.groupby("order_id", as_index=False)["payment_value"].sum()
df = df.merge(order_payments, on="order_id", how="inner")

reference_date = df["order_purchase_timestamp"].max() + pd.Timedelta(days=1)

rfm = (
    df.groupby("customer_unique_id")
    .agg(
        Recency=("order_purchase_timestamp", lambda x: (reference_date - x.max()).days),
        Frequency=("order_id", "nunique"),
        Monetary=("payment_value", "sum"),
    )
    .reset_index()
)

print("Total customers:", len(rfm))
print(rfm.head())
