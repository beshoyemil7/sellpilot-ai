
from fastapi import APIRouter
from app.services.model_service import get_models_status

router = APIRouter(prefix="/models", tags=["Models"])


@router.get("/status")
def models_status():
    status = get_models_status()

    return {
        "forecast": status["sales_forecast"]["status"],
        "purchase": status["purchase_prediction"]["status"],
        "sales_forecast": status["sales_forecast"],
        "purchase_prediction": status["purchase_prediction"]
    }
