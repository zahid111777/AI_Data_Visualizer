from pydantic import BaseModel
from typing import Optional, List, Any
from datetime import datetime


class ColumnMetadata(BaseModel):
    name: str
    dtype: str
    unique_count: int
    null_count: int
    null_percentage: float
    min: Optional[Any] = None
    max: Optional[Any] = None
    mean: Optional[float] = None
    median: Optional[float] = None
    mode: Optional[Any] = None
    std: Optional[float] = None
    sample_values: List[Any] = []


class DatasetProfile(BaseModel):
    row_count: int
    column_count: int
    total_nulls: int
    duplicate_row_count: int
    memory_size_bytes: int
    columns: List[ColumnMetadata]


class DatasetResponse(BaseModel):
    id: int
    user_id: Optional[int] = None
    original_filename: str
    file_type: str
    row_count: int
    column_count: int
    columns_metadata: Optional[str] = None
    data_profile: Optional[str] = None
    file_size_bytes: int
    is_cleaned: bool
    created_at: datetime

    class Config:
        from_attributes = True


class DatasetListResponse(BaseModel):
    id: int
    original_filename: str
    file_type: str
    row_count: int
    column_count: int
    file_size_bytes: int
    is_cleaned: bool
    created_at: datetime

    class Config:
        from_attributes = True


class CleaningOptions(BaseModel):
    remove_duplicates: bool = False
    fill_numeric_nulls: bool = False
    fill_categorical_nulls: bool = False
    remove_high_null_rows: bool = False
    remove_outliers: bool = False
