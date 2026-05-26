from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models.user import User
from models.dataset import Dataset
from models.dashboard import Dashboard
from models.chart_config import ChartConfig
from schemas.chart import ChartConfigResponse
from services.auth_service import get_current_user
from services.data_processing_service import load_dataframe, profile_dataframe
from services.chart_recommendation_service import get_chart_recommendations
from services.narrative_service import generate_narrative
import json

router = APIRouter(prefix="/analysis", tags=["Analysis"])


@router.post("/{dataset_id}/recommend")
def recommend_charts(
    dataset_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    columns_metadata = json.loads(dataset.columns_metadata) if dataset.columns_metadata else []
    preferred = current_user.preferred_provider if current_user else "auto"

    try:
        recommendations = get_chart_recommendations(columns_metadata, dataset.row_count, preferred)
        return recommendations
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Chart recommendation failed: {str(e)}")


@router.post("/{dataset_id}/narrative")
def generate_data_narrative(
    dataset_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    columns_metadata = json.loads(dataset.columns_metadata) if dataset.columns_metadata else []
    preferred = current_user.preferred_provider if current_user else "auto"

    try:
        narrative = generate_narrative(columns_metadata, dataset.row_count, preferred_provider=preferred)
        return {"narrative": narrative}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Narrative generation failed: {str(e)}")
