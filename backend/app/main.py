
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from app.database import Base, engine
from app.models.customer import Customer
from app.routers.customers import router as customers_router
from app.models.order import Order
from app.routers.orders import router as orders_router
from app.routers.sales import router as sales_router
from app.routers.dashboard import router as dashboard_router
from app.models.customer_segment import CustomerSegment
from app.routers.segments import router as segments_router
from app.routers.insights import router as insights_router
from app.routers.predictions import router as predictions_router
from app.routers.models import router as models_router
from app.routers.evaluation import router as evaluation_router


Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="SellPilot AI API",
    description="Sales Prediction and Customer Analytics",
    version="1.0.0"
)
app.include_router(dashboard_router, prefix="/api")
app.include_router(orders_router, prefix="/api")
Base.metadata.create_all(bind=engine)
app.include_router(sales_router, prefix="/api")
app.include_router(customers_router,prefix="/api")
app.include_router(segments_router, prefix="/api")
app.include_router(insights_router, prefix="/api")
app.include_router(predictions_router, prefix="/api")
app.include_router(models_router, prefix="/api")
app.include_router(evaluation_router, prefix="/api")

# Allow React Frontend to communicate with Backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

@app.get("/")
def home():
    return {
        "message": "SellPilot AI Backend is running"
    }

@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }

@app.get("/db-check")
def check_database():

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "success",
            "message": "PostgreSQL connected successfully!"
        }

    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }
