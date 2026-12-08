import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="RSI Engine API",
    description="Backend API for the Recursive Self-Improvement research engine.",
    version="1.0.0"
)

# Configure permitted frontend origins through an environment variable.
origins = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "").split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"],
)


@app.get("/")
def root():
    return {
        "name": "RSI Engine API",
        "status": "online",
        "version": "1.0.0"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "rsi-backend"
    }


@app.get("/api/status")
def api_status():
    return {
        "engine": "RSI",
        "status": "initializing",
        "autonomous_execution": False,
        "message": "Backend foundation created. Engine integration is pending."
    }
