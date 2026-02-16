from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager
import logging
import os

from app.database import engine
from app.models import Base
from app.core.nats_client import nats_client

# Import modules
from app.modules.auth import router as auth_router
from app.modules.auth import register_auth_handlers
from app.modules.notes import router as notes_router  # Add
from app.modules.notes import register_notes_handlers  # Add
from app.modules.grammar import register_grammar_handlers  # Add

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events"""
    # Startup
    logger.info("Starting application...")
    
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created")
    
    nats_url = os.getenv("NATS_URL", "nats://localhost:4222")
    await nats_client.connect([nats_url])
    logger.info("Connected to NATS")
    
    # Register all NATS handlers
    await register_auth_handlers()
    await register_notes_handlers()  # Add
    await register_grammar_handlers()  # Add
    
    logger.info("Application started successfully!")
    
    yield
    
    # Shutdown
    logger.info("Shutting down...")
    await nats_client.disconnect()

app = FastAPI(
    title="Markdown Notes - Modular Monolith with NATS",
    description="Note-taking app with NATS messaging",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth_router)
app.include_router(notes_router)  # Add

@app.get("/")
def root():
    return {
        "message": "Markdown Notes API with NATS",
        "status": "running",
        "architecture": "Modular Monolith"
    }

@app.get("/health")
def health():
    return {
        "status": "healthy",
        "nats": "connected" if nats_client.nc else "disconnected"
    }

if os.path.exists('frontend/index.html'):
    @app.get("/app")
    def serve_frontend():
        return FileResponse('frontend/index.html')