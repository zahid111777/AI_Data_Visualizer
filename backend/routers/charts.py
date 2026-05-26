import json
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from database import get_db
from models.user import User
from models.dataset import Dataset
from models.dashboard import Dashboard
from models.chart_config import ChartConfig
from schemas.chart import ChartConfigCreate, ChartConfigUpdate, ChartConfigResponse, ChartDataRequest
from services.auth_service import get_current_user, require_user
from services.data_processing_service import load_dataframe, get_chart_data

router = APIRouter(prefix="/charts", tags=["Charts"])


@router.post("", response_model=ChartConfigResponse, status_code=status.HTTP_201_CREATED)
def create_chart(
    data: ChartConfigCreate,
    current_user: User = Depends(require_user),
    db: Session = Depends(get_db)
):
    dashboard = db.query(Dashboard).filter(Dashboard.id == data.dashboard_id).first()
    if not dashboard:
        raise HTTPException(status_code=404, detail="Dashboard not found")
    if dashboard.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    chart = ChartConfig(
        dashboard_id=data.dashboard_id,
        chart_type=data.chart_type,
        title=data.title,
        x_column=data.x_column,
        y_column=data.y_column,
        group_by_column=data.group_by_column,
        aggregation=data.aggregation,
        filters=data.filters,
        color_scheme=data.color_scheme,
        sort_order=data.sort_order,
        limit=data.limit,
        position_x=data.position_x,
        position_y=data.position_y,
        width=data.width,
        height=data.height,
    )
    db.add(chart)
    db.commit()
    db.refresh(chart)
    return chart


@router.put("/{chart_id}", response_model=ChartConfigResponse)
def update_chart(
    chart_id: int,
    data: ChartConfigUpdate,
    current_user: User = Depends(require_user),
    db: Session = Depends(get_db)
):
    chart = db.query(ChartConfig).filter(ChartConfig.id == chart_id).first()
    if not chart:
        raise HTTPException(status_code=404, detail="Chart not found")

    dashboard = db.query(Dashboard).filter(Dashboard.id == chart.dashboard_id).first()
    if dashboard.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(chart, key, value)

    db.commit()
    db.refresh(chart)
    return chart


@router.delete("/{chart_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_chart(
    chart_id: int,
    current_user: User = Depends(require_user),
    db: Session = Depends(get_db)
):
    chart = db.query(ChartConfig).filter(ChartConfig.id == chart_id).first()
    if not chart:
        raise HTTPException(status_code=404, detail="Chart not found")

    dashboard = db.query(Dashboard).filter(Dashboard.id == chart.dashboard_id).first()
    if dashboard.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    db.delete(chart)
    db.commit()


@router.get("/{chart_id}/data")
def get_chart_data_endpoint(
    chart_id: int,
    current_user: Optional[User] = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    chart = db.query(ChartConfig).filter(ChartConfig.id == chart_id).first()
    if not chart:
        raise HTTPException(status_code=404, detail="Chart not found")

    dashboard = db.query(Dashboard).filter(Dashboard.id == chart.dashboard_id).first()
    dataset = db.query(Dataset).filter(Dataset.id == dashboard.dataset_id).first()

    try:
        df = load_dataframe(dataset.file_path)

        global_filters = None
        if dashboard.global_filters:
            try:
                global_filters = json.loads(dashboard.global_filters)
            except json.JSONDecodeError:
                pass

        chart_filters = None
        if chart.filters:
            try:
                chart_filters = json.loads(chart.filters)
            except json.JSONDecodeError:
                pass

        combined_filters = {}
        if global_filters:
            combined_filters.update(global_filters)
        if chart_filters:
            combined_filters.update(chart_filters)

        data = get_chart_data(
            df,
            x_column=chart.x_column or df.columns[0],
            y_column=chart.y_column,
            group_by=chart.group_by_column,
            aggregation=chart.aggregation,
            filters=combined_filters if combined_filters else None,
            sort_order=chart.sort_order,
            limit=chart.limit,
        )
        return {"data": data, "chart_type": chart.chart_type, "title": chart.title}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to compute chart data: {str(e)}")
