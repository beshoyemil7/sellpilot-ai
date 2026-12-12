import sys
from pathlib import Path
import unittest

import numpy as np
import pandas as pd
import torch
import joblib
import json

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from feature_engineering import FEATURE_COLUMNS, TARGET_COLUMN, build_customer_purchase_dataset
from model import CustomerPurchaseMLP
from predict import predict_customer, predict_customers
from train import fit_mlp, make_split, make_split_indices, select_threshold


class Member3PipelineTests(unittest.TestCase):
    def test_feature_dataset_contract_and_temporal_recency(self):
        data, cutoff = build_customer_purchase_dataset()
        self.assertEqual(data.columns.tolist(), ["customer_unique_id"] + FEATURE_COLUMNS + [TARGET_COLUMN])
        self.assertFalse(data.isna().any().any())
        self.assertFalse(data.customer_unique_id.duplicated().any())
        self.assertTrue(data[TARGET_COLUMN].isin([0, 1]).all())
        self.assertTrue((data[FEATURE_COLUMNS] >= 0).all().all())
        self.assertGreater(cutoff, pd.Timestamp("2017-01-01"))

    def test_model_returns_finite_logits_and_validates_inputs(self):
        model = CustomerPurchaseMLP(len(FEATURE_COLUMNS), hidden_sizes=[16, 8], dropout=0.2)
        logits = model(torch.zeros(3, len(FEATURE_COLUMNS), dtype=torch.float32))
        self.assertEqual(tuple(logits.shape), (3,))
        self.assertTrue(torch.isfinite(logits).all())
        with self.assertRaises(ValueError):
            model(torch.zeros(3, 5))
        with self.assertRaises(ValueError):
            model(torch.full((2, 6), float("nan")))

    def test_split_is_reproducible_and_stratified(self):
        y = np.array([0] * 90 + [1] * 10)
        x = np.arange(200).reshape(100, 2)
        a, b = make_split(x, y), make_split(x, y)
        for key in ("train", "validation", "test"):
            np.testing.assert_array_equal(a[key][0], b[key][0])
            np.testing.assert_array_equal(a[key][1], b[key][1])
            self.assertGreater(a[key][1].sum(), 0)
        indices = make_split_indices(y)
        self.assertEqual(set(indices["train"][0]) & set(indices["validation"][0]), set())
        self.assertEqual(set(indices["train"][0]) & set(indices["test"][0]), set())
        self.assertEqual(set(indices["validation"][0]) & set(indices["test"][0]), set())

    def test_validation_threshold_selection(self):
        y = np.array([0, 0, 0, 1, 1])
        probabilities = np.array([0.05, 0.1, 0.2, 0.8, 0.9])
        result = select_threshold(y, probabilities)
        self.assertAlmostEqual(result["validation_f1"], 1.0)
        self.assertGreaterEqual(result["threshold"], 0.8)
        with self.assertRaises(ValueError):
            select_threshold(y, probabilities * 2)

    def test_training_step_uses_logits_and_produces_probabilities(self):
        rng = np.random.default_rng(4)
        x = rng.normal(size=(50, 6)).astype(np.float32)
        y = np.array([0] * 30 + [1] * 20)
        model, val_probs, _, epoch = fit_mlp(x[:40], y[:40], x[40:], y[40:],
            {"hidden_sizes": [8], "dropout": 0.1, "learning_rate": 1e-3, "batch_size": 16, "weight_decay": 1e-3},
            max_epochs=3, patience=2)
        self.assertGreaterEqual(epoch, 1)
        self.assertEqual(val_probs.shape, (10,))
        self.assertTrue(((val_probs >= 0) & (val_probs <= 1)).all())

    def test_prediction_input_validation_and_saved_artifacts(self):
        values = {name: value for name, value in zip(FEATURE_COLUMNS, [10, 2, 30.0, 15.0, 2, 2])}
        with self.assertRaises(ValueError):
            predict_customer([1, 2])
        with self.assertRaises(ValueError):
            predict_customer(values, threshold=1.1)
        # End-to-end prediction is checked after src/train.py has created artifacts.
        from train import CONFIG_PATH, SCALER_PATH
        if not CONFIG_PATH.exists() or not SCALER_PATH.exists():
            self.skipTest("Run src/train.py before saved artifact prediction test")
        prediction = predict_customer(values)
        self.assertGreaterEqual(prediction["probability"], 0.0)
        self.assertLessEqual(prediction["probability"], 1.0)
        self.assertIn(prediction["predicted_class"], [0, 1])
        self.assertGreaterEqual(prediction["threshold"], 0.0)
        self.assertLessEqual(prediction["threshold"], 1.0)

    def test_batch_prediction_and_saved_exports(self):
        frame = pd.DataFrame([
            {name: value for name, value in zip(FEATURE_COLUMNS, [10, 2, 30.0, 15.0, 2, 2])},
            {name: value for name, value in zip(FEATURE_COLUMNS, [45, 1, 120.0, 120.0, 1, 1])},
        ])
        from train import CONFIG_PATH, SCALER_PATH
        if not CONFIG_PATH.exists() or not SCALER_PATH.exists():
            self.skipTest("Run src/train.py before saved artifact prediction test")
        predictions = predict_customers(frame)
        self.assertEqual(len(predictions), 2)
        for prediction in predictions:
            self.assertGreaterEqual(prediction["probability"], 0.0)
            self.assertLessEqual(prediction["probability"], 1.0)
            self.assertIn(prediction["predicted_class"], [0, 1])

    def test_evaluation_exports_match_test_set_size(self):
        from train import ARTIFACT_DIR
        predictions_path = ARTIFACT_DIR / "test_predictions.csv"
        if not predictions_path.exists():
            self.skipTest("Run src/train.py before evaluation export test")
        predictions = pd.read_csv(predictions_path)
        self.assertEqual(len(predictions), 12996)
        required = {
            "customer_unique_id",
            "actual_label",
            "probability",
            "predicted_label_default",
            "predicted_label_selected",
            "logistic_probability",
            "logistic_predicted_label_default",
            "logistic_predicted_label_selected",
        }
        self.assertTrue(required.issubset(set(predictions.columns)))
        self.assertTrue(predictions["probability"].between(0, 1).all())
        self.assertTrue(predictions["logistic_probability"].between(0, 1).all())

    def test_saved_pytorch_and_logistic_models_load(self):
        from train import ARTIFACT_DIR
        mlp_path = ARTIFACT_DIR / "customer_purchase_mlp.pt"
        logistic_path = ARTIFACT_DIR / "customer_purchase_logistic.joblib"
        scaler_path = ARTIFACT_DIR / "feature_scaler.joblib"
        config_path = ARTIFACT_DIR / "training_config.json"
        for path in (mlp_path, logistic_path, scaler_path, config_path):
            self.assertTrue(path.is_file(), path)
        checkpoint = torch.load(mlp_path, map_location="cpu", weights_only=True)
        model = CustomerPurchaseMLP(
            checkpoint["input_size"],
            hidden_sizes=checkpoint["model_config"].get("hidden_sizes", (64, 32)),
            dropout=float(checkpoint["model_config"].get("dropout", 0.0)),
        )
        model.load_state_dict(checkpoint["state_dict"])
        model.eval()
        logits = model(torch.zeros(2, checkpoint["input_size"], dtype=torch.float32))
        probabilities = torch.sigmoid(logits)
        self.assertTrue(torch.all((probabilities >= 0) & (probabilities <= 1)))
        logistic = joblib.load(logistic_path)
        scaler = joblib.load(scaler_path)["scaler"]
        scaled = scaler.transform(np.zeros((2, len(FEATURE_COLUMNS)), dtype=np.float64))
        baseline_probabilities = logistic.predict_proba(scaled)[:, 1]
        self.assertEqual(baseline_probabilities.shape, (2,))
        config = json.loads(config_path.read_text(encoding="utf-8"))
        self.assertEqual(config["model_type"], "mlp")
        self.assertEqual(config["features"], FEATURE_COLUMNS)


if __name__ == "__main__":
    unittest.main()
