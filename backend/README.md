
# SellPilot AI - Backend

## Project Overview
SellPilot AI is an AI-powered sales management system designed to help online sellers analyze sales, understand customer behavior, and predict future purchasing activity.

## Backend Technologies
- Python
- FastAPI
- PostgreSQL
- SQLAlchemy
- Pydantic
- PyTorch

## Main Features
- Customer Management (CRUD)
- Order Management (CRUD)
- Sales Dashboard and Analytics
- Daily Sales Analysis
- Sales Forecasting
- Customer Segmentation
- Purchase Prediction
- Model Evaluation
- Model Availability Status
- Business Insights

## API Endpoints

| Endpoint | Method | Description |
|---|---|---|
| /api/customers | GET | Retrieve customers |
| /api/customers | POST | Create customer |
| /api/customers/{id} | PUT | Update customer |
| /api/customers/{id} | DELETE | Delete customer |
| /api/orders | GET | Retrieve orders |
| /api/orders | POST | Create order |
| /api/orders/{id} | PUT | Update order |
| /api/orders/{id} | DELETE | Delete order |
| /api/dashboard/summary | GET | Dashboard statistics |
| /api/sales/daily | GET | Daily sales |
| /api/sales/forecast | GET | Sales forecasting |
| /api/sales/top-states | GET | Top states by sales |
| /api/sales/top-categories | GET | Top categories by sales |
| /api/segments | GET | Customer segmentation |
| /api/insights | GET | Business insights |
| /api/predictions/purchase | POST | Purchase prediction |
| /api/models/status | GET | Model availability |
| /api/evaluation | GET | Model evaluation |

## Installation

Create and activate a virtual environment:

```bash
python -m venv venv
```

Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## Environment Variables

Create a `.env` file in the backend directory:

```env
DB_USER=your_database_user
DB_PASSWORD=your_database_password
DB_HOST=localhost
DB_PORT=5432
DB_NAME=sellpilot
```

Do not upload `.env` or database credentials to GitHub.

## Run the Backend

From the backend directory:

```bash
uvicorn app.main:app --reload
```

## API Documentation

After starting the server, open:

http://127.0.0.1:8000/docs

## Machine Learning Modules

### Sales Forecasting
Uses a PyTorch neural network to forecast sales.

### Purchase Prediction
Uses customer behavioral features to estimate purchase probability.

Required features:
- Recency
- Frequency
- Monetary
- AvgOrderValue
- TotalQuantity
- ProductDiversity

## Known Limitations

- Purchase prediction performance is limited by severe class imbalance.
- Sales forecasting performance should be interpreted against the baseline model.
- Reliable predictions require representative and up-to-date data.
- Product-level analytics require complete product and order-item data.

## Project Status

Backend API integration and endpoint testing completed.
