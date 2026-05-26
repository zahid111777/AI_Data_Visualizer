import json
import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from database import get_db
from models.user import User
from models.dataset import Dataset
from models.dashboard import Dashboard
from models.chart_config import ChartConfig
from schemas.dashboard import (
    DashboardResponse, DashboardGenerateRequest, DashboardLayoutUpdate,
    DashboardTitleUpdate, DashboardFiltersUpdate
)
from schemas.chart import ChartConfigResponse
from services.auth_service import get_current_user, require_user
from services.data_processing_service import load_dataframe, profile_dataframe
from services.chart_recommendation_service import get_chart_recommendations
from services.narrative_service import generate_narrative

router = APIRouter(prefix="/dashboards", tags=["Dashboards"])


@router.post("/generate", response_model=DashboardResponse, status_code=status.HTTP_201_CREATED)
def generate_dashboard(
    data: DashboardGenerateRequest,
    current_user: Optional[User] = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    dataset = db.query(Dataset).filter(Dataset.id == data.dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    existing = db.query(Dashboard).filter(Dashboard.dataset_id == dataset.id).first()
    if existing:
        for chart in existing.charts:
            db.delete(chart)
        db.delete(existing)
        db.commit()

    columns_metadata = json.loads(dataset.columns_metadata) if dataset.columns_metadata else []
    preferred = current_user.preferred_provider if current_user else "auto"

    try:
        recommendations = get_chart_recommendations(columns_metadata, dataset.row_count, preferred)
    except Exception:
        recommendations = {"stat_cards": [], "charts": []}

    try:
        chart_descriptions = [
            {"type": c.get("chart_type"), "title": c.get("title"), "columns": f"{c.get('x_column')} vs {c.get('y_column')}"}
            for c in recommendations.get("charts", [])
        ]
        narrative = generate_narrative(columns_metadata, dataset.row_count, chart_descriptions, preferred)
    except Exception:
        narrative = ""

    dashboard = Dashboard(
        dataset_id=dataset.id,
        user_id=current_user.id if current_user else None,
        title=dataset.original_filename.rsplit(".", 1)[0] if dataset.original_filename else "Dashboard",
        stat_cards_config=json.dumps(recommendations.get("stat_cards", []), default=str),
        ai_narrative=narrative,
    )
    db.add(dashboard)
    db.flush()

    layout_items = []
    for i, chart_rec in enumerate(recommendations.get("charts", [])):
        col = (i % 2) * 6
        row = (i // 2) * 4
        chart = ChartConfig(
            dashboard_id=dashboard.id,
            chart_type=chart_rec.get("chart_type", "bar"),
            title=chart_rec.get("title", f"Chart {i+1}"),
            x_column=chart_rec.get("x_column"),
            y_column=chart_rec.get("y_column"),
            group_by_column=chart_rec.get("group_by_column"),
            aggregation=chart_rec.get("aggregation", "sum"),
            ai_reasoning=chart_rec.get("reasoning", ""),
            position_x=col,
            position_y=row,
            width=6,
            height=4,
        )
        db.add(chart)
        layout_items.append({"i": str(i), "x": col, "y": row, "w": 6, "h": 4})

    dashboard.layout_config = json.dumps(layout_items)
    db.commit()
    db.refresh(dashboard)
    return dashboard


@router.get("/{dashboard_id}", response_model=DashboardResponse)
def get_dashboard(dashboard_id: int, current_user: Optional[User] = Depends(get_current_user), db: Session = Depends(get_db)):
    dashboard = db.query(Dashboard).filter(Dashboard.id == dashboard_id).first()
    if not dashboard:
        raise HTTPException(status_code=404, detail="Dashboard not found")
    return dashboard


@router.put("/{dashboard_id}/layout", response_model=DashboardResponse)
def update_layout(
    dashboard_id: int,
    data: DashboardLayoutUpdate,
    current_user: User = Depends(require_user),
    db: Session = Depends(get_db)
):
    dashboard = db.query(Dashboard).filter(Dashboard.id == dashboard_id).first()
    if not dashboard:
        raise HTTPException(status_code=404, detail="Dashboard not found")
    if dashboard.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    dashboard.layout_config = data.layout_config
    db.commit()
    db.refresh(dashboard)
    return dashboard


@router.put("/{dashboard_id}/title", response_model=DashboardResponse)
def update_title(
    dashboard_id: int,
    data: DashboardTitleUpdate,
    current_user: User = Depends(require_user),
    db: Session = Depends(get_db)
):
    dashboard = db.query(Dashboard).filter(Dashboard.id == dashboard_id).first()
    if not dashboard:
        raise HTTPException(status_code=404, detail="Dashboard not found")
    if dashboard.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    dashboard.title = data.title
    db.commit()
    db.refresh(dashboard)
    return dashboard


@router.put("/{dashboard_id}/filters", response_model=DashboardResponse)
def update_filters(
    dashboard_id: int,
    data: DashboardFiltersUpdate,
    current_user: User = Depends(require_user),
    db: Session = Depends(get_db)
):
    dashboard = db.query(Dashboard).filter(Dashboard.id == dashboard_id).first()
    if not dashboard:
        raise HTTPException(status_code=404, detail="Dashboard not found")
    if dashboard.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    dashboard.global_filters = data.global_filters
    db.commit()
    db.refresh(dashboard)
    return dashboard


@router.post("/{dashboard_id}/share")
def share_dashboard(
    dashboard_id: int,
    current_user: User = Depends(require_user),
    db: Session = Depends(get_db)
):
    dashboard = db.query(Dashboard).filter(Dashboard.id == dashboard_id).first()
    if not dashboard:
        raise HTTPException(status_code=404, detail="Dashboard not found")
    if dashboard.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    if not dashboard.share_token:
        dashboard.share_token = str(uuid.uuid4())
        dashboard.is_public = True
        db.commit()

    return {"share_token": dashboard.share_token, "share_url": f"/dashboards/shared/{dashboard.share_token}"}


@router.get("/shared/{token}", response_model=DashboardResponse)
def get_shared_dashboard(token: str, db: Session = Depends(get_db)):
    dashboard = db.query(Dashboard).filter(Dashboard.share_token == token, Dashboard.is_public == True).first()
    if not dashboard:
        raise HTTPException(status_code=404, detail="Shared dashboard not found")
    return dashboard
