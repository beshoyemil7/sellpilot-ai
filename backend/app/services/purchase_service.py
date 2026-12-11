
from app.ml.purchase_model.src.predict import predict_customer


def get_purchase_prediction(features: dict):
    try:
        required_features = [
            "Recency",
            "Frequency",
            "Monetary",
            "AvgOrderValue",
            "TotalQuantity",
            "ProductDiversity"
        ]

        missing = [
            key for key in required_features
            if key not in features
        ]

        if missing:
            raise ValueError(
                f"Missing required model features: {', '.join(missing)}"
            )

        result = predict_customer(features)

        probability = float(result["probability"])
        threshold = float(result["threshold"])
        predicted_class = int(result["predicted_class"])

        return {
            "probability": probability,
            "predicted_class": predicted_class,
            "threshold": threshold,
            "willPurchase": predicted_class == 1
        }

    except FileNotFoundError as error:
        raise RuntimeError(
            f"Purchase model artifacts are missing: {error}"
        ) from error

    except ValueError:
        raise

    except Exception as error:
        raise RuntimeError(
            f"Purchase prediction failed: {error}"
        ) from error
