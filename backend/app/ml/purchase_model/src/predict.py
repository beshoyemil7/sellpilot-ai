from __future__ import annotations

from pathlib import Path
from typing import Mapping, Sequence
import json

import joblib
import numpy as np
import pandas as pd
import torch

try:
    from .feature_engineering import FEATURE_COLUMNS
    from .model import CustomerPurchaseMLP
    from .train import ARTIFACT_DIR, CONFIG_PATH, MODEL_PATH, SCALER_PATH
except ImportError:
    from feature_engineering import FEATURE_COLUMNS
    from model import CustomerPurchaseMLP
    from train import ARTIFACT_DIR, CONFIG_PATH, MODEL_PATH, SCALER_PATH

LOGISTIC_PATH = ARTIFACT_DIR / "customer_purchase_logistic.joblib"


def _resolve_project_artifact(path: Path) -> Path:
    path = Path(path)
    return path if path.is_absolute() else ARTIFACT_DIR.parents[1] / path


def predict_customer(features: Mapping[str, float] | Sequence[float], threshold: float | None = None,
                     model_path: Path | None = None, scaler_path: Path = SCALER_PATH,
                     config_path: Path = CONFIG_PATH) -> dict[str, float | int]:
    if isinstance(features, Mapping):
        missing = [name for name in FEATURE_COLUMNS if name not in features]
        extra = [name for name in features if name not in FEATURE_COLUMNS]
        if missing or extra:
            raise ValueError(f"Feature keys must match this exact schema; missing={missing}, extra={extra}")
        values = [features[name] for name in FEATURE_COLUMNS]
    else:
        try:
            values = list(features)
        except TypeError as exc:
            raise ValueError("features must be a mapping or six-value sequence") from exc
        if len(values) != len(FEATURE_COLUMNS):
            raise ValueError(f"Expected {len(FEATURE_COLUMNS)} values in this order: {FEATURE_COLUMNS}")
    try:
        row = np.asarray(values, dtype=np.float64).reshape(1, -1)
    except (TypeError, ValueError) as exc:
        raise ValueError("All feature values must be numeric") from exc
    if not np.isfinite(row).all() or (row < 0).any():
        raise ValueError("Feature values must be finite and nonnegative")
    if threshold is not None and (not np.isfinite(threshold) or not 0 <= threshold <= 1):
        raise ValueError("threshold must be a finite value between 0 and 1")
    scaler_path = _resolve_project_artifact(scaler_path)
    config_path = _resolve_project_artifact(config_path)
    if not scaler_path.is_file() or not config_path.is_file():
        raise FileNotFoundError("Scaler/config artifact missing; run src/train.py first")
    bundle = joblib.load(scaler_path)
    if bundle.get("features") != FEATURE_COLUMNS:
        raise ValueError("Saved scaler feature order does not match predictor feature order")
    config = json.loads(config_path.read_text(encoding="utf-8"))
    if config.get("features") != FEATURE_COLUMNS:
        raise ValueError("Saved model config feature order does not match predictor feature order")
    selected_threshold = float(config["threshold"] if threshold is None else threshold)
    scaled = bundle["scaler"].transform(row).astype(np.float32)
    model_type = config.get("model_type")
    artifact = _resolve_project_artifact(
        Path(model_path) if model_path is not None else Path(config["artifact"])
    )
    if not artifact.is_file():
        raise FileNotFoundError(f"Saved model artifact not found: {artifact}")
    if model_type == "mlp":
        checkpoint = torch.load(artifact, map_location="cpu", weights_only=True)
        if checkpoint.get("features") != FEATURE_COLUMNS or checkpoint.get("input_size") != len(FEATURE_COLUMNS):
            raise ValueError("Saved model feature configuration is incompatible")
        model_config = checkpoint["model_config"]
        model = CustomerPurchaseMLP(
            len(FEATURE_COLUMNS),
            hidden_sizes=model_config.get("hidden_sizes", (64, 32)),
            dropout=float(model_config.get("dropout", 0.0)),
        )
        model.load_state_dict(checkpoint["state_dict"])
        model.eval()
        with torch.no_grad():
            probability = float(torch.sigmoid(model(torch.from_numpy(scaled))).item())
    elif model_type == "logistic":
        model = joblib.load(artifact)
        probability = float(model.predict_proba(scaled)[:, 1][0])
    else:
        raise ValueError(f"Unsupported saved model type: {model_type}")
    return {"probability": probability, "predicted_class": int(probability >= selected_threshold), "threshold": selected_threshold}


def predict_customers(
    features: pd.DataFrame | Sequence[Mapping[str, float] | Sequence[float]],
    threshold: float | None = None,
    model_path: Path | None = None,
    scaler_path: Path = SCALER_PATH,
    config_path: Path = CONFIG_PATH,
) -> list[dict[str, float | int]]:
    """Run inference for multiple customers without retraining or changing the model."""
    if isinstance(features, pd.DataFrame):
        if list(features.columns) != FEATURE_COLUMNS:
            raise ValueError(
                f"DataFrame columns must exactly match FEATURE_COLUMNS in order: {FEATURE_COLUMNS}"
            )
        rows: list[Mapping[str, float] | Sequence[float]] = [
            row for row in features.to_dict(orient="records")
        ]
    elif isinstance(features, Sequence) and not isinstance(features, (str, bytes)):
        rows = list(features)
        if not rows:
            raise ValueError("features must contain at least one customer")
    else:
        raise ValueError("features must be a DataFrame or a nonempty sequence")

    return [
        predict_customer(
            row,
            threshold=threshold,
            model_path=model_path,
            scaler_path=scaler_path,
            config_path=config_path,
        )
        for row in rows
    ]


def main() -> None:
    example = {"Recency": 45, "Frequency": 2, "Monetary": 250.0, "AvgOrderValue": 125.0, "TotalQuantity": 3, "ProductDiversity": 2}
    print(f"Example input: {example}")
    print(f"Prediction: {predict_customer(example)}")


if __name__ == "__main__":
    main()
