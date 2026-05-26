import logging
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from database import engine, Base

from models.user import User
from models.dataset import Dataset
from models.dashboard import Dashboard
from models.chart_config import ChartConfig
from models.chat_message import ChatMessage

from routers import auth, datasets, dashboards, charts, chat, export, settings, admin, analysis

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

Base.metadata.create_all(bind=engine)

os.makedirs(os.path.join(os.path.dirname(__file__), "uploads"), exist_ok=True)
os.makedirs(os.path.join(os.path.dirname(__file__), "uploads", "exports"), exist_ok=True)

app = FastAPI(
    title="AI Data Visualizer",
    description="AI-powered data visualization platform with multi-provider LLM support",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(datasets.router)
app.include_router(dashboards.router)
app.include_router(charts.router)
app.include_router(analysis.router)
app.include_router(chat.router)
app.include_router(export.router)
app.include_router(settings.router)
app.include_router(admin.router)


@app.get("/")
def root():
    return {
        "message": "AI Data Visualizer API",
        "version": "1.0.0",
        "docs": "/docs",
    }


@app.get("/health")
def health():
    return {"status": "healthy"}
