
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

PURCHASE_MODEL_PATH = (
    BASE_DIR
    / "ml"
    / "purchase_model"
    / "Member3_Customer_Purchase_Prediction"
    / "models"
    / "customer_purchase_mlp.pt"
)

SALES_MODEL_PATH = (
    BASE_DIR
    / "ml"
    / "sales_model"
    / "sales_forecasting_model.pt"
)

def get_models_status():

    models = {
        "sales_forecast": SALES_MODEL_PATH,
        "purchase_prediction": PURCHASE_MODEL_PATH
    }

    status = {}

    for model_name, model_path in models.items():

        status[model_name] = {
            "available": model_path.is_file(),
            "status": (
                "file_found"
                if model_path.is_file()
                else "not_integrated"
            )
        }

    return status
