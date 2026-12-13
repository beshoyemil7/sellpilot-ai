import pandas as pd


def analyze_behavior(summary: pd.DataFrame) -> pd.DataFrame:
    df = summary.copy()
    r_mid = df["Avg_Recency"].median()
    f_mid = df["Avg_Frequency"].median()
    m_mid = df["Avg_Monetary"].median()

    def get_insight(row):
        if row["Avg_Monetary"] >= m_mid and (row["Avg_Recency"] <= r_mid or row["Avg_Frequency"] >= f_mid):
            return "VIP", "Offer exclusive deals and loyalty perks."
        if row["Avg_Recency"] <= r_mid:
            return "Promising", "Encourage a second order with a follow-up offer."
        if row["Avg_Monetary"] >= m_mid:
            return "At Risk", "Send a win-back offer before churn."
        return "Dormant", "Use light reactivation offers."

    df[["Segment", "Action_Insight"]] = df.apply(lambda r: pd.Series(get_insight(r)), axis=1)
    return df
