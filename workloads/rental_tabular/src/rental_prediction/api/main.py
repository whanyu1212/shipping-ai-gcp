"""FastAPI application for rental prediction model serving.

Run with:
    uvicorn rental_prediction.api.main:app --reload

Or in production:
    uvicorn rental_prediction.api.main:app --host 0.0.0.0 --port 8000
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from platform_common.logging import configure_logging
from rental_prediction.api.predictor import PredictionService
from rental_prediction.api.schemas import (
    BatchPredictionRequest,
    BatchPredictionResponse,
    HealthResponse,
    ModelInfo,
    PredictionRequest,
    PredictionResponse,
)
from rental_prediction.config.settings import ServingSettings

# Global runtime settings and prediction service configured from env vars
serving_settings = ServingSettings()
prediction_service = PredictionService.from_settings(serving_settings)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle manager for FastAPI app."""
    configure_logging(service_name="rental-prediction-api")
    logger.info("Starting up API server...")
    try:
        prediction_service.load_model()
        logger.info("Model loaded successfully")
    except Exception as e:
        logger.error(f"Failed to load model on startup: {e}")
        logger.warning(
            "API will start but readiness probe & predictions will return 503"
        )

    yield

    logger.info("Shutting down API server...")


app = FastAPI(
    title="Rental Prediction API",
    description="Production ML API for predicting apartment rental prices",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # TODO: Restrict origins when fronted by a web app
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _build_health_payload() -> dict:
    is_ready = prediction_service.is_ready()
    payload: dict = {
        "status": "healthy" if is_ready else "unhealthy",
        "model_loaded": is_ready,
        "model_info": None,
    }
    if is_ready:
        try:
            payload["model_info"] = prediction_service.get_model_info()
        except Exception as e:
            logger.error(f"Error getting model info: {e}")
    return payload


@app.get("/", status_code=status.HTTP_200_OK)
async def root():
    """Root endpoint with API information."""
    return {
        "name": "Rental Prediction API",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
        "health": "/health",
        "ready": "/health/ready",
        "live": "/health/live",
    }


@app.get("/health/live", status_code=status.HTTP_200_OK)
async def liveness_probe():
    """Cloud Run liveness probe: returns 200 while the process is responsive."""
    return {"status": "alive"}


@app.get("/health/ready", response_model=HealthResponse, status_code=status.HTTP_200_OK)
async def readiness_probe():
    """Cloud Run startup/readiness probe: returns 200 only once the model is loaded."""
    if not prediction_service.is_ready():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Model not loaded yet",
        )
    return _build_health_payload()


@app.get("/health", response_model=HealthResponse, status_code=status.HTTP_200_OK)
async def health_check():
    """Informational health endpoint reporting model load status."""
    return _build_health_payload()


@app.get("/model/info", response_model=ModelInfo, status_code=status.HTTP_200_OK)
async def get_model_info():
    """Get information about the currently loaded model."""
    if not prediction_service.is_ready():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Model not loaded. Service not ready.",
        )

    try:
        return prediction_service.get_model_info()
    except Exception as e:
        logger.error(f"Error getting model info: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get model info: {str(e)}",
        )


@app.post("/predict", response_model=PredictionResponse, status_code=status.HTTP_200_OK)
async def predict(request: PredictionRequest):
    """Make a single rental price prediction."""
    if not prediction_service.is_ready():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Model not loaded. Service not ready.",
        )

    try:
        features = request.features.model_dump()
        predicted_rent = prediction_service.predict_single(features)
        model_info = prediction_service.get_model_info()

        return PredictionResponse(
            predicted_rent=predicted_rent,
            model_name=model_info["model_name"],
            model_version=model_info["version"],
        )

    except Exception as e:
        logger.error(f"Prediction failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Prediction failed: {str(e)}",
        )


@app.post(
    "/predict/batch",
    response_model=BatchPredictionResponse,
    status_code=status.HTTP_200_OK,
)
async def predict_batch(request: BatchPredictionRequest):
    """Make batch rental price predictions."""
    if not prediction_service.is_ready():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Model not loaded. Service not ready.",
        )

    try:
        apartments = [apt.model_dump() for apt in request.apartments]
        predictions = prediction_service.predict_batch(apartments)
        model_info = prediction_service.get_model_info()

        return BatchPredictionResponse(
            predictions=predictions,
            model_name=model_info["model_name"],
            model_version=model_info["version"],
            count=len(predictions),
        )

    except Exception as e:
        logger.error(f"Batch prediction failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Batch prediction failed: {str(e)}",
        )


@app.post("/model/reload", status_code=status.HTTP_200_OK)
async def reload_model():
    """Reload the production model from the configured registry.

    Disabled by default (set ``ENABLE_RELOAD_ENDPOINT=true`` only behind IAM auth
    or in local development) so public callers cannot trigger GCS downloads.
    """
    if not serving_settings.enable_reload_endpoint:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Model reload endpoint is disabled.",
        )

    try:
        logger.info("Reloading model...")
        prediction_service.load_model()
        logger.info("Model reloaded successfully")

        return {
            "status": "success",
            "message": "Model reloaded successfully",
            "model_info": prediction_service.get_model_info(),
        }

    except Exception as e:
        logger.error(f"Model reload failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Model reload failed: {str(e)}",
        )
