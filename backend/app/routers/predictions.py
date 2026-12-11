
from fastapi import APIRouter, HTTPException

from app.schemas.prediction import PurchasePredictionRequest
from app.services.purchase_service import get_purchase_prediction

router = APIRouter(prefix="/predictions", tags=["Predictions"])


@router.post("/purchase")
def predict_purchase(request: PurchasePredictionRequest):

    feature_names = [
        "Recency",
        "Frequency",
        "Monetary",
        "AvgOrderValue",
        "TotalQuantity",
        "ProductDiversity"
    ]

    features = {}

    for name in feature_names:
        value = getattr(request, name)

        if value is None:
            raise HTTPException(
                status_code=422,
                detail=(
                    f"Missing feature: {name}. "
                    "The purchase model requires all six features."
                )
            )

        features[name] = float(value)

    try:
        result = get_purchase_prediction(features)

        probability = float(result["probability"])
        predicted_class = int(result["predicted_class"])
        threshold = float(result["threshold"])

        return {
            "probability": probability,
            "predicted_class": predicted_class,
            "threshold": threshold,
            "willPurchase": predicted_class == 1
        }

    except FileNotFoundError as error:
        raise HTTPException(status_code=503, detail=str(error))

    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))

    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error))
