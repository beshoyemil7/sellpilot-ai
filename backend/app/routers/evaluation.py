
from fastapi import APIRouter

router = APIRouter(prefix="/evaluation", tags=["Model Evaluation"])


@router.get("/")
def get_evaluation():

    return {
        "forecasting": {
            "best": {
                "hidden": [64, 32]
            },
            "test": {
                "mae": 6974.03,
                "mse": 77890392.44,
                "rmse": 8825.55
            },
            "baseline": {
                "mae": 6432.68,
                "mse": 63528030.16,
                "rmse": 7970.45
            },
            "improvementOverBaselinePct": -10.72,
            "experiments": [
                {
                    "name": "h32-32_lr0.001",
                    "hidden": [32, 32],
                    "learningRate": 0.001,
                    "trainMSE": 0.4073,
                    "validationMSE": 0.4157,
                    "validationMAE": 6994.89,
                    "validationRMSE": 8660.66
                },
                {
                    "name": "h64-32_lr0.001",
                    "hidden": [64, 32],
                    "learningRate": 0.001,
                    "trainMSE": 0.3794,
                    "validationMSE": 0.4176,
                    "validationMAE": 6710.68,
                    "validationRMSE": 8680.87
                },
                {
                    "name": "h32-32_lr0.01",
                    "hidden": [32, 32],
                    "learningRate": 0.01,
                    "trainMSE": 0.2794,
                    "validationMSE": 0.4227,
                    "validationMAE": 6906.22,
                    "validationRMSE": 8733.29
                },
                {
                    "name": "h64-32_lr0.01",
                    "hidden": [64, 32],
                    "learningRate": 0.01,
                    "trainMSE": 0.1816,
                    "validationMSE": 0.5189,
                    "validationMAE": 7564.76,
                    "validationRMSE": 9676.50
                }
            ]
        },

        "purchase": {
            "best": {
                "hidden": [64, 32]
            },
            "test": {
                "accuracy": 0.9895,
                "precision": 0.0,
                "recall": 0.0,
                "f1": 0.0,
                "auc": 0.6175,
                "prAuc": 0.0030
            },
            "logisticRegression": {
                "accuracy": 0.9920,
                "precision": 0.0,
                "recall": 0.0,
                "f1": 0.0,
                "auc": 0.6095,
                "prAuc": 0.0028
            },
            "positiveRate": 0.002,
            "experiments": [
                {
                    "name": "MLP - Default Threshold",
                    "threshold": 0.5,
                    "accuracy": 0.7380,
                    "precision": 0.0026,
                    "recall": 0.3462,
                    "f1": 0.0053,
                    "auc": 0.6175,
                    "prAuc": 0.0030
                },
                {
                    "name": "MLP - Selected Threshold",
                    "threshold": 0.692,
                    "accuracy": 0.9895,
                    "precision": 0.0,
                    "recall": 0.0,
                    "f1": 0.0,
                    "auc": 0.6175,
                    "prAuc": 0.0030
                },
                {
                    "name": "Logistic - Default Threshold",
                    "threshold": 0.5,
                    "accuracy": 0.6317,
                    "precision": 0.0027,
                    "recall": 0.5,
                    "f1": 0.0054,
                    "auc": 0.6095,
                    "prAuc": 0.0028
                },
                {
                    "name": "Logistic - Selected Threshold",
                    "threshold": 0.835,
                    "accuracy": 0.9920,
                    "precision": 0.0,
                    "recall": 0.0,
                    "f1": 0.0,
                    "auc": 0.6095,
                    "prAuc": 0.0028
                }
            ]
        },

        "plots": []
    }
