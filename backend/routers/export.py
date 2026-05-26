from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from database import get_db
from models.user import User
from models.dataset import Dataset
from models.dashboard import Dashboard
from services.auth_service import require_user
from services.export_service import generate_pdf_report, export_cleaned_csv

router = APIRouter(prefix="/export", tags=["Export"])


@router.get("/{dashboard_id}/pdf")
def download_pdf(
    dashboard_id: int,
    current_user: User = Depends(require_user),
    db: Session = Depends(get_db)
):
    dashboard = db.query(Dashboard).filter(Dashboard.id == dashboard_id).first()
    if not dashboard:
        raise HTTPException(status_code=404, detail="Dashboard not found")
    if dashboard.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    dataset = db.query(Dataset).filter(Dataset.id == dashboard.dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    try:
        pdf_path = generate_pdf_report(dashboard, dataset, dashboard.charts)
        return FileResponse(
            path=pdf_path,
            media_type="application/pdf",
            filename=f"{dashboard.title or 'report'}.pdf"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF generation failed: {str(e)}")


@router.get("/{dataset_id}/csv")
def download_csv(
    dataset_id: int,
    current_user: User = Depends(require_user),
    db: Session = Depends(get_db)
):
    dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
    if dataset.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    try:
        csv_path = export_cleaned_csv(dataset.file_path)
        return FileResponse(
            path=csv_path,
            media_type="text/csv",
            filename=f"{dataset.original_filename.rsplit('.', 1)[0]}_cleaned.csv"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"CSV export failed: {str(e)}")
