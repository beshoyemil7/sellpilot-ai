from __future__ import annotations

import copy
import json
import random
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import torch
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, average_precision_score, classification_report,
    confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

try:
    from .feature_engineering import FEATURE_COLUMNS, TARGET_COLUMN
    from .model import CustomerPurchaseMLP
except ImportError:
    from feature_engineering import FEATURE_COLUMNS, TARGET_COLUMN
    from model import CustomerPurchaseMLP

PROJECT_DIR = Path(__file__).resolve().parents[1]
DATA_PATH = PROJECT_DIR / "Member3_Customer_Purchase_Prediction" / "data" / "customer_purchase_prediction_generated.csv"
ARTIFACT_DIR = PROJECT_DIR / "Member3_Customer_Purchase_Prediction" / "models"
MODEL_PATH = ARTIFACT_DIR / "customer_purchase_mlp.pt"
SCALER_PATH = ARTIFACT_DIR / "feature_scaler.joblib"
CONFIG_PATH = ARTIFACT_DIR / "training_config.json"
RESULTS_PATH = ARTIFACT_DIR / "experiment_results.json"
SEED = 42


def set_seed(seed: int = SEED) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.set_num_threads(1)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    torch.use_deterministic_algorithms(True, warn_only=True)


def load_dataset(path: Path = DATA_PATH) -> pd.DataFrame:
    if not path.is_file():
        raise FileNotFoundError(f"Generated feature dataset not found: {path}. Run src/feature_engineering.py first.")
    data = pd.read_csv(path)
    required = ["customer_unique_id"] + FEATURE_COLUMNS + [TARGET_COLUMN]
    missing = sorted(set(required) - set(data.columns))
    if missing:
        raise ValueError(f"Feature dataset is missing columns: {missing}")
    if data.empty or data.customer_unique_id.isna().any() or data.customer_unique_id.duplicated().any():
        raise ValueError("Dataset must contain nonempty rows with unique, nonmissing customer IDs")
    x = data[FEATURE_COLUMNS].apply(pd.to_numeric, errors="coerce").to_numpy(dtype=np.float64)
    y = pd.to_numeric(data[TARGET_COLUMN], errors="coerce").to_numpy(dtype=np.float64)
    if not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError("Features and target must be finite numeric values")
    if (x < 0).any():
        raise ValueError("Customer behavior features must be nonnegative")
    if not np.isin(y, [0, 1]).all() or len(np.unique(y)) != 2:
        raise ValueError("Training requires a binary target containing both classes")
    return data


def make_split(x: np.ndarray, y: np.ndarray, seed: int = SEED) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """Create one fixed 70/15/15 customer split shared by all candidates."""
    counts = np.bincount(y.astype(int), minlength=2)
    if counts.min() < 3:
        raise ValueError("At least three examples of each class are required for train/validation/test splitting")
    x_train, x_temp, y_train, y_temp = train_test_split(
        x, y, test_size=0.30, random_state=seed, stratify=y
    )
    x_val, x_test, y_val, y_test = train_test_split(
        x_temp, y_temp, test_size=0.50, random_state=seed, stratify=y_temp
    )
    return {"train": (x_train, y_train), "validation": (x_val, y_val), "test": (x_test, y_test)}


def make_split_indices(y: np.ndarray, seed: int = SEED) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """Return original-row indices using the exact stratified split used for arrays."""
    y = np.asarray(y, dtype=np.int64)
    indices = np.arange(len(y))
    train_indices, temp_indices, train_y, temp_y = train_test_split(
        indices, y, test_size=0.30, random_state=seed, stratify=y
    )
    val_indices, test_indices, val_y, test_y = train_test_split(
        temp_indices, temp_y, test_size=0.50, random_state=seed, stratify=temp_y
    )
    return {
        "train": (train_indices, train_y),
        "validation": (val_indices, val_y),
        "test": (test_indices, test_y),
    }


def select_threshold(y_true: np.ndarray, probabilities: np.ndarray) -> dict[str, float]:
    """Choose the threshold maximizing validation F1; ties favor precision, then larger threshold."""
    y_true = np.asarray(y_true, dtype=np.int64)
    probabilities = np.asarray(probabilities, dtype=np.float64)
    if y_true.ndim != 1 or probabilities.ndim != 1 or len(y_true) != len(probabilities) or len(y_true) == 0:
        raise ValueError("y_true and probabilities must be nonempty one-dimensional arrays of equal length")
    if not np.isin(y_true, [0, 1]).all() or not np.isfinite(probabilities).all() or ((probabilities < 0) | (probabilities > 1)).any():
        raise ValueError("Targets must be binary and probabilities must be finite values in [0, 1]")
    candidates = np.unique(np.r_[0.0, probabilities, 1.0])
    order = np.argsort(probabilities, kind="stable")
    sorted_probabilities = probabilities[order]
    sorted_targets = y_true[order]
    cumulative_positives = np.cumsum(sorted_targets)
    total_positives = int(y_true.sum())
    rows = []
    for threshold in candidates:
        cut = int(np.searchsorted(sorted_probabilities, threshold, side="left"))
        positives_before_cut = int(cumulative_positives[cut - 1]) if cut else 0
        predicted_positive = len(probabilities) - cut
        true_positive = total_positives - positives_before_cut
        precision = true_positive / predicted_positive if predicted_positive else 0.0
        recall = true_positive / total_positives if total_positives else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        rows.append((float(f1), float(precision), float(threshold), float(recall)))
    best = max(rows, key=lambda row: (row[0], row[1], row[2]))
    return {"threshold": best[2], "validation_f1": best[0], "validation_precision": best[1], "validation_recall": best[3]}


def calculate_metrics(y_true: np.ndarray, probabilities: np.ndarray, threshold: float) -> dict[str, Any]:
    pred = (probabilities >= threshold).astype(int)
    return {
        "accuracy": float(accuracy_score(y_true, pred)),
        "precision": float(precision_score(y_true, pred, zero_division=0)),
        "recall": float(recall_score(y_true, pred, zero_division=0)),
        "f1": float(f1_score(y_true, pred, zero_division=0)),
        "roc_auc": float(roc_auc_score(y_true, probabilities)) if len(np.unique(y_true)) == 2 else None,
        "pr_auc": float(average_precision_score(y_true, probabilities)),
        "confusion_matrix": confusion_matrix(y_true, pred, labels=[0, 1]).tolist(),
        "positive_prediction_rate": float(np.mean(pred)),
        "classification_report": classification_report(y_true, pred, labels=[0, 1], target_names=["no_purchase", "purchase"], zero_division=0, output_dict=True),
    }


def fit_mlp(x_train: np.ndarray, y_train: np.ndarray, x_val: np.ndarray, y_val: np.ndarray,
            config: dict[str, Any], max_epochs: int = 100, patience: int = 12) -> tuple[CustomerPurchaseMLP, np.ndarray, float, int]:
    set_seed(SEED)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = CustomerPurchaseMLP(len(FEATURE_COLUMNS), hidden_sizes=config["hidden_sizes"], dropout=config["dropout"]).to(device)
    n_pos, n_neg = int(y_train.sum()), int(len(y_train) - y_train.sum())
    if not n_pos or not n_neg:
        raise ValueError("Training partition must contain both target classes")
    pos_weight = torch.tensor([n_neg / n_pos], dtype=torch.float32, device=device)
    loss_fn = nn.BCEWithLogitsLoss(pos_weight=pos_weight)
    optimizer = torch.optim.Adam(model.parameters(), lr=config["learning_rate"], weight_decay=config["weight_decay"])
    train_ds = TensorDataset(torch.from_numpy(x_train), torch.from_numpy(y_train.astype(np.float32)))
    loader = DataLoader(train_ds, batch_size=min(config["batch_size"], len(train_ds)), shuffle=True,
                        generator=torch.Generator().manual_seed(SEED))
    vx = torch.from_numpy(x_val).to(device)
    vy = torch.from_numpy(y_val.astype(np.float32)).to(device)
    best_loss, best_state, best_epoch, stale = float("inf"), None, 0, 0
    for epoch in range(1, max_epochs + 1):
        model.train()
        for bx, by in loader:
            bx, by = bx.to(device), by.to(device)
            optimizer.zero_grad(set_to_none=True)
            loss = loss_fn(model(bx), by)
            loss.backward()
            optimizer.step()
        model.eval()
        with torch.no_grad():
            val_loss = float(loss_fn(model(vx), vy).item())
        if val_loss < best_loss - 1e-5:
            best_loss, best_state, best_epoch, stale = val_loss, copy.deepcopy(model.state_dict()), epoch, 0
        else:
            stale += 1
            if stale >= patience:
                break
    if best_state is None:
        raise RuntimeError("MLP training did not produce a valid validation checkpoint")
    model.load_state_dict(best_state)
    model.eval()
    with torch.no_grad():
        val_probs = torch.sigmoid(model(vx)).cpu().numpy()
    return model, val_probs, best_loss, best_epoch


def run_experiments(data: pd.DataFrame | None = None, max_epochs: int = 15, patience: int = 4) -> dict[str, Any]:
    set_seed(SEED)
    data = load_dataset() if data is None else data.copy()
    required = ["customer_unique_id"] + FEATURE_COLUMNS + [TARGET_COLUMN]
    if any(c not in data for c in required):
        raise ValueError(f"Input data must include columns: {required}")
    if data.customer_unique_id.isna().any() or data.customer_unique_id.duplicated().any():
        raise ValueError("Each row must represent a unique, nonmissing customer_unique_id")
    x = data[FEATURE_COLUMNS].apply(pd.to_numeric, errors="coerce").to_numpy(dtype=np.float64)
    y_float = pd.to_numeric(data[TARGET_COLUMN], errors="coerce").to_numpy(dtype=np.float64)
    if not np.isfinite(x).all() or (x < 0).any() or not np.isin(y_float, [0, 1]).all():
        raise ValueError("Features must be finite and nonnegative; target must be binary")
    y = y_float.astype(np.int64)
    split = make_split(x, y)
    split_indices = make_split_indices(y)
    (x_train, y_train), (x_val, y_val), (x_test, y_test) = split["train"], split["validation"], split["test"]
    # Fit once on train only; every model receives the exact same transformed split.
    scaler = StandardScaler().fit(x_train)
    xt = scaler.transform(x_train).astype(np.float32)
    xv = scaler.transform(x_val).astype(np.float32)
    xte = scaler.transform(x_test).astype(np.float32)

    candidates: list[dict[str, Any]] = []
    # Single regularized logistic regression baseline; all candidates share this split.
    lr_model = LogisticRegression(C=1.0, class_weight="balanced", solver="lbfgs", max_iter=500, random_state=SEED)
    with threadpool_limits(limits=1):
        lr_model.fit(xt, y_train)
    probs = lr_model.predict_proba(xv)[:, 1]
    candidates.append({"name": "logistic_balanced_c1", "kind": "logistic", "config": {"C": 1.0, "class_weight": "balanced", "max_iter": 500},
                       "validation_pr_auc": float(average_precision_score(y_val, probs)), "validation_roc_auc": float(roc_auc_score(y_val, probs)),
                       "validation_probabilities": probs, "model": lr_model})

    mlp_configs = [
        {"hidden_sizes": [64, 32], "dropout": 0.0, "learning_rate": 1e-3, "batch_size": 4096, "weight_decay": 1e-4},
        {"hidden_sizes": [64, 32], "dropout": 0.2, "learning_rate": 1e-3, "batch_size": 8192, "weight_decay": 1e-3},
        {"hidden_sizes": [64, 32], "dropout": 0.2, "learning_rate": 3e-4, "batch_size": 4096, "weight_decay": 1e-3},
    ]
    for index, cfg in enumerate(mlp_configs, 1):
        model, probs, val_loss, epoch = fit_mlp(xt, y_train, xv, y_val, cfg, max_epochs=max_epochs, patience=patience)
        candidates.append({"name": f"mlp_{index}", "kind": "mlp", "config": cfg,
                           "validation_pr_auc": float(average_precision_score(y_val, probs)),
                           "validation_roc_auc": float(roc_auc_score(y_val, probs)), "validation_loss": val_loss,
                           "best_epoch": epoch, "validation_probabilities": probs, "model": model})

    # The required PyTorch model is selected among MLP candidates only.
    mlp_candidates = [item for item in candidates if item["kind"] == "mlp"]
    pytorch_model = max(
        mlp_candidates,
        key=lambda item: (item["validation_pr_auc"], item["validation_roc_auc"]),
    )
    logistic_model = next(
        item for item in candidates if item["kind"] == "logistic"
    )
    pytorch_threshold_info = select_threshold(
        y_val, pytorch_model["validation_probabilities"]
    )
    logistic_threshold_info = select_threshold(
        y_val, logistic_model["validation_probabilities"]
    )

    # Evaluate both once on the untouched test partition.
    pytorch_model["model"].eval()
    with torch.no_grad():
        pytorch_test_probs = torch.sigmoid(
            pytorch_model["model"](torch.from_numpy(xte))
        ).cpu().numpy()
    logistic_test_probs = logistic_model["model"].predict_proba(xte)[:, 1]

    pytorch_default_metrics = calculate_metrics(
        y_test, pytorch_test_probs, 0.5
    )
    pytorch_optimized_metrics = calculate_metrics(
        y_test, pytorch_test_probs, pytorch_threshold_info["threshold"]
    )
    logistic_default_metrics = calculate_metrics(
        y_test, logistic_test_probs, 0.5
    )
    logistic_optimized_metrics = calculate_metrics(
        y_test, logistic_test_probs, logistic_threshold_info["threshold"]
    )
    majority_pred = np.zeros_like(y_test, dtype=np.int64)
    majority_metrics = calculate_metrics(y_test, np.zeros_like(y_test, dtype=np.float64), 1.0)
    majority_metrics["name"] = "majority_class"

    comparison = []
    for c in candidates:
        threshold = select_threshold(y_val, c["validation_probabilities"])["threshold"]
        comparison.append({"model": c["name"], "validation_pr_auc": c["validation_pr_auc"], "validation_roc_auc": c["validation_roc_auc"],
                           "validation_f1_at_selected_threshold": select_threshold(y_val, c["validation_probabilities"])["validation_f1"],
                           "selected_threshold": threshold})

    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    torch.save(
        {
            "state_dict": pytorch_model["model"].cpu().state_dict(),
            "input_size": len(FEATURE_COLUMNS),
            "features": FEATURE_COLUMNS,
            "model_type": "mlp",
            "model_config": pytorch_model["config"],
        },
        MODEL_PATH,
    )
    pytorch_artifact = MODEL_PATH.relative_to(PROJECT_DIR).as_posix()
    LOGISTIC_PATH = ARTIFACT_DIR / "customer_purchase_logistic.joblib"
    joblib.dump(logistic_model["model"], LOGISTIC_PATH)
    logistic_artifact = LOGISTIC_PATH.relative_to(PROJECT_DIR).as_posix()
    joblib.dump({"scaler": scaler, "features": FEATURE_COLUMNS}, SCALER_PATH)

    test_indices = split_indices["test"][0]
    test_predictions = pd.DataFrame({
        "customer_unique_id": data.iloc[test_indices]["customer_unique_id"].to_numpy(),
        "actual_label": y_test,
        "probability": pytorch_test_probs,
        "predicted_label_default": (pytorch_test_probs >= 0.5).astype(np.int64),
        "predicted_label_selected": (
            pytorch_test_probs >= pytorch_threshold_info["threshold"]
        ).astype(np.int64),
        "logistic_probability": logistic_test_probs,
        "logistic_predicted_label_default": (
            logistic_test_probs >= 0.5
        ).astype(np.int64),
        "logistic_predicted_label_selected": (
            logistic_test_probs >= logistic_threshold_info["threshold"]
        ).astype(np.int64),
    })
    TEST_PREDICTIONS_PATH = ARTIFACT_DIR / "test_predictions.csv"
    TEST_PREDICTIONS_PATH.write_text(
        test_predictions.to_csv(index=False),
        encoding="utf-8",
    )
    split_manifest = {
        "seed": SEED,
        "method": "stratified 70/15/15 customer split",
        "train_row_indices": split_indices["train"][0].tolist(),
        "validation_row_indices": split_indices["validation"][0].tolist(),
        "test_row_indices": test_indices.tolist(),
    }
    SPLIT_PATH = ARTIFACT_DIR / "test_split_manifest.json"
    SPLIT_PATH.write_text(json.dumps(split_manifest, indent=2), encoding="utf-8")

    configuration = {
        "seed": SEED,
        "features": FEATURE_COLUMNS,
        "target": TARGET_COLUMN,
        "forecast_days": 30,
        "selected_model": pytorch_model["name"],
        "model_type": "mlp",
        "model_config": pytorch_model["config"],
        "threshold": pytorch_threshold_info["threshold"],
        "threshold_objective": "maximize validation F1; ties favor precision then larger threshold",
        "selection_metric": "validation PR-AUC among PyTorch MLP candidates",
        "test_split": "stratified held-out 15%",
        "scaler": "StandardScaler fitted on training partition only",
        "artifact": pytorch_artifact,
        "baseline_model": logistic_model["name"],
        "baseline_model_type": "logistic",
        "baseline_artifact": logistic_artifact,
        "baseline_threshold": logistic_threshold_info["threshold"],
        "monetary_formula": "payment_value sum; fallback to sum(price + freight_value)",
    }
    CONFIG_PATH.write_text(json.dumps(configuration, indent=2), encoding="utf-8")
    result = {
        "rows": len(data),
        "class_counts": {"negative": int((y == 0).sum()), "positive": int((y == 1).sum())},
        "split_sizes": {key: len(value[1]) for key, value in split.items()},
        "split_positive_counts": {key: int(value[1].sum()) for key, value in split.items()},
        "comparison": comparison,
        "selected_model": pytorch_model["name"],
        "selected_kind": "mlp",
        "pytorch": {
            "model": pytorch_model["name"],
            "validation_pr_auc": pytorch_model["validation_pr_auc"],
            "validation_roc_auc": pytorch_model["validation_roc_auc"],
            "threshold": pytorch_threshold_info,
            "default_test_metrics": pytorch_default_metrics,
            "optimized_test_metrics": pytorch_optimized_metrics,
        },
        "logistic_baseline": {
            "model": logistic_model["name"],
            "validation_pr_auc": logistic_model["validation_pr_auc"],
            "validation_roc_auc": logistic_model["validation_roc_auc"],
            "threshold": logistic_threshold_info,
            "default_test_metrics": logistic_default_metrics,
            "optimized_test_metrics": logistic_optimized_metrics,
        },
        "majority_baseline_metrics": majority_metrics,
        "positive_prevalence": float(y_test.mean()),
        "test_predictions_path": TEST_PREDICTIONS_PATH.relative_to(PROJECT_DIR).as_posix(),
        "test_split_manifest_path": SPLIT_PATH.relative_to(PROJECT_DIR).as_posix(),
        "model_path": pytorch_artifact,
        "baseline_model_path": logistic_artifact,
        "scaler_path": SCALER_PATH.relative_to(PROJECT_DIR).as_posix(),
        "config_path": CONFIG_PATH.relative_to(PROJECT_DIR).as_posix(),
    }
    RESULTS_PATH.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def main() -> None:
    result = run_experiments()
    print(f"Rows: {result['rows']} | classes: {result['class_counts']} | split positives: {result['split_positive_counts']}")
    print("Validation comparison (same fixed split):")
    for row in result["comparison"]:
        print(f"  {row['model']}: PR-AUC={row['validation_pr_auc']:.6f}, ROC-AUC={row['validation_roc_auc']:.6f}, threshold={row['selected_threshold']:.6f}, F1={row['validation_f1_at_selected_threshold']:.6f}")
    print(f"Selected PyTorch model: {result['pytorch']['model']}")
    print(f"PyTorch validation threshold: {result['pytorch']['threshold']}")
    for label in ("default_test_metrics", "optimized_test_metrics"):
        print(f"PyTorch {label}:")
        for key, value in result["pytorch"][label].items():
            print(f"  {key}: {value}")
    print(f"Logistic baseline: {result['logistic_baseline']['model']}")
    print(f"Logistic validation threshold: {result['logistic_baseline']['threshold']}")
    for label in ("default_test_metrics", "optimized_test_metrics"):
        print(f"Logistic {label}:")
        for key, value in result["logistic_baseline"][label].items():
            print(f"  {key}: {value}")
    print(f"Artifacts: {result['model_path']}, {result['scaler_path']}, {result['config_path']}")


if __name__ == "__main__":
    main()







