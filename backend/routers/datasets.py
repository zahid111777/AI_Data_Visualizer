import json
import os
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy.orm import Session
from database import get_db
from models.user import User
from models.dataset import Dataset
from schemas.dataset import DatasetResponse, DatasetListResponse, CleaningOptions
from services.auth_service import get_current_user, require_user
from services.data_processing_service import (
    save_uploaded_file, parse_file, profile_dataframe, clean_dataframe,
    load_dataframe, get_column_values, get_data_preview
)

router = APIRouter(prefix="/datasets", tags=["Datasets"])


@router.post("/upload", response_model=DatasetResponse, status_code=status.HTTP_201_CREATED)
async def upload_dataset(
    file: UploadFile = File(...),
    current_user: Optional[User] = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    content = await file.read()

    try:
        file_path, file_type = save_uploaded_file(content, file.filename)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    try:
        df = parse_file(file_path, file_type)
    except ValueError as e:
        os.remove(file_path)
        raise HTTPException(status_code=422, detail=str(e))

    profile = profile_dataframe(df)

    dataset = Dataset(
        user_id=current_user.id if current_user else None,
        original_filename=file.filename,
        file_type=file_type,
        row_count=profile["row_count"],
        column_count=profile["column_count"],
        columns_metadata=json.dumps(profile["columns"], default=str),
        data_profile=json.dumps(profile, default=str),
        file_path=file_path,
        file_size_bytes=len(content),
    )
    db.add(dataset)

    if current_user:
        current_user.datasets_count = (current_user.datasets_count or 0) + 1

    db.commit()
    db.refresh(dataset)
    return dataset


@router.get("", response_model=list[DatasetListResponse])
def list_datasets(current_user: User = Depends(require_user), db: Session = Depends(get_db)):
    datasets = db.query(Dataset).filter(Dataset.user_id == current_user.id).order_by(Dataset.created_at.desc()).all()
    return datasets


@router.get("/{dataset_id}", response_model=DatasetResponse)
def get_dataset(dataset_id: int, current_user: Optional[User] = Depends(get_current_user), db: Session = Depends(get_db)):
    dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
    if dataset.user_id and current_user and dataset.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    return dataset


@router.get("/{dataset_id}/preview")
def preview_dataset(dataset_id: int, current_user: Optional[User] = Depends(get_current_user), db: Session = Depends(get_db)):
    dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    try:
        df = load_dataframe(dataset.file_path)
        preview = get_data_preview(df, 20)
        return {"rows": preview, "columns": list(df.columns)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load preview: {str(e)}")


@router.post("/{dataset_id}/clean", response_model=DatasetResponse)
def clean_dataset(
    dataset_id: int,
    options: CleaningOptions,
    current_user: User = Depends(require_user),
    db: Session = Depends(get_db)
):
    dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
    if dataset.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    try:
        df = load_dataframe(dataset.file_path)
        cleaned_df = clean_dataframe(df, options.model_dump())
        cleaned_df.to_csv(dataset.file_path, index=False)

        profile = profile_dataframe(cleaned_df)
        dataset.row_count = profile["row_count"]
        dataset.column_count = profile["column_count"]
        dataset.columns_metadata = json.dumps(profile["columns"], default=str)
        dataset.data_profile = json.dumps(profile, default=str)
        dataset.is_cleaned = True
        db.commit()
        db.refresh(dataset)
        return dataset
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Cleaning failed: {str(e)}")


@router.delete("/{dataset_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_dataset(dataset_id: int, current_user: User = Depends(require_user), db: Session = Depends(get_db)):
    dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
    if dataset.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    if dataset.file_path and os.path.exists(dataset.file_path):
        os.remove(dataset.file_path)

    if dataset.dashboard:
        db.delete(dataset.dashboard)

    for msg in dataset.chat_messages:
        db.delete(msg)

    db.delete(dataset)
    db.commit()


@router.get("/{dataset_id}/columns/{column_name}/values")
def get_column_unique_values(
    dataset_id: int,
    column_name: str,
    current_user: Optional[User] = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    try:
        df = load_dataframe(dataset.file_path)
        values = get_column_values(df, column_name)
        return {"column": column_name, "values": values[:100]}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
