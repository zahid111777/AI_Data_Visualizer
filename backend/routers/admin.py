from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from database import get_db
from models.user import User
from models.dataset import Dataset
from models.dashboard import Dashboard
from models.chart_config import ChartConfig
from services.auth_service import require_admin

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/stats")
def get_admin_stats(current_user: User = Depends(require_admin), db: Session = Depends(get_db)):
    total_users = db.query(func.count(User.id)).scalar()
    total_datasets = db.query(func.count(Dataset.id)).scalar()
    total_dashboards = db.query(func.count(Dashboard.id)).scalar()
    total_charts = db.query(func.count(ChartConfig.id)).scalar()

    most_used_chart = (
        db.query(ChartConfig.chart_type, func.count(ChartConfig.id).label("count"))
        .group_by(ChartConfig.chart_type)
        .order_by(func.count(ChartConfig.id).desc())
        .first()
    )

    return {
        "total_users": total_users,
        "total_datasets": total_datasets,
        "total_dashboards": total_dashboards,
        "total_charts": total_charts,
        "most_used_chart_type": most_used_chart[0] if most_used_chart else None,
    }


@router.get("/users")
def list_users(current_user: User = Depends(require_admin), db: Session = Depends(get_db)):
    users = db.query(User).order_by(User.created_at.desc()).all()
    return [
        {
            "id": u.id,
            "full_name": u.full_name,
            "email": u.email,
            "role": u.role,
            "datasets_count": u.datasets_count,
            "is_active": u.is_active,
            "created_at": str(u.created_at),
        }
        for u in users
    ]


@router.put("/users/{user_id}/deactivate")
def deactivate_user(
    user_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot deactivate yourself")

    user.is_active = not user.is_active
    db.commit()
    return {"message": f"User {'deactivated' if not user.is_active else 'activated'}", "is_active": user.is_active}
