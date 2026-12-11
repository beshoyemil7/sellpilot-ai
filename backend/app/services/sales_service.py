from pathlib import Path
from datetime import timedelta
import math

import torch
import torch.nn as nn

from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.order import Order


# Model paths
BASE_DIR = Path(__file__).resolve().parents[1]
MODEL_DIR = BASE_DIR / "ml" / "sales_model"

MODEL_PATH = MODEL_DIR / "sales_forecasting_model.pt"
CONFIG_PATH = MODEL_DIR / "sales_config.pt"


# Same architecture used during training
class SalesForecastingModel(nn.Module):

    def __init__(self, num_inputs, num_hidden1, num_hidden2, num_outputs):
        super().__init__()

        self.input_hidden = nn.Linear(num_inputs, num_hidden1)
        self.activation1 = nn.ReLU()

        self.hidden_hidden = nn.Linear(num_hidden1, num_hidden2)
        self.activation2 = nn.ReLU()

        self.output_layer = nn.Linear(num_hidden2, num_outputs)

    def forward(self, x):
        x = self.activation1(self.input_hidden(x))
        x = self.activation2(self.hidden_hidden(x))
        return self.output_layer(x)


def load_sales_model():

    if not MODEL_PATH.is_file():
        raise FileNotFoundError(f"Model file not found: {MODEL_PATH}")

    if not CONFIG_PATH.is_file():
        raise FileNotFoundError(f"Config file not found: {CONFIG_PATH}")

    config = torch.load(
        CONFIG_PATH,
        map_location="cpu",
        weights_only=True
    )

    model = SalesForecastingModel(
        num_inputs=config["num_inputs"],
        num_hidden1=config["num_hidden1"],
        num_hidden2=config["num_hidden2"],
        num_outputs=1
    )

    state_dict = torch.load(
        MODEL_PATH,
        map_location="cpu",
        weights_only=True
    )

    model.load_state_dict(state_dict)
    model.eval()

    return model, config


def calendar_features(day_of_week, month):

    return torch.tensor([
        math.sin(2 * math.pi * day_of_week / 7),
        math.cos(2 * math.pi * day_of_week / 7),
        math.sin(2 * math.pi * month / 12),
        math.cos(2 * math.pi * month / 12)
    ], dtype=torch.float32)


def forecast_sales(db: Session, days: int = 14):

    # Get daily revenue from database
    results = (
        db.query(
            func.date(Order.created_at).label("date"),
            func.sum(Order.total_amount).label("revenue")
        )
        .filter(Order.created_at.isnot(None))
        .group_by(func.date(Order.created_at))
        .order_by(func.date(Order.created_at))
        .all()
    )

    if not results:
        raise ValueError("No sales data found in the database.")

    daily_sales = {
        row.date: float(row.revenue or 0)
        for row in results
    }

    last_date = max(daily_sales.keys())

    # Build the last 7 calendar days, filling missing days with zero
    last_window = []

    for i in range(6, -1, -1):
        current_date = last_date - timedelta(days=i)
        last_window.append(daily_sales.get(current_date, 0.0))

    model, config = load_sales_model()

    sales_mean = float(config["sales_mean"])
    sales_std = float(config["sales_std"])
    window_size = int(config["window_size"])

    if sales_std == 0:
        raise ValueError("Invalid sales standard deviation in model config.")

    if window_size != 7:
        raise ValueError("Unexpected model window size.")

    # Scale input exactly as in training
    window = torch.tensor(
        [(value - sales_mean) / sales_std for value in last_window],
        dtype=torch.float32
    )

    forecasts = []

    # Recursive forecasting
    with torch.no_grad():

        for i in range(days):

            forecast_date = last_date + timedelta(days=i + 1)

            calendar = calendar_features(
                forecast_date.weekday(),
                forecast_date.month - 1
            )

            features = torch.cat([
                window[-window_size:],
                calendar
            ]).unsqueeze(0)

            prediction = model(features).squeeze()

            # Convert prediction back to original sales scale
            predicted_sales = (
                prediction.item() * sales_std + sales_mean
            )

            forecasts.append({
                "date": forecast_date.isoformat(),
                "predicted_sales": round(predicted_sales, 2)
            })

            # Add prediction to the window for the next day
            window = torch.cat([
                window,
                prediction.reshape(1)
            ])

    return {
        "forecast": forecasts,
        "input_window_start": (
            last_date - timedelta(days=6)
        ).isoformat(),
        "input_window_end": last_date.isoformat()
    }