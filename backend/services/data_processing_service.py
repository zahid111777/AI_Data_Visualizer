import pandas as pd
import numpy as np
import json
import os
import uuid
import logging
from typing import Optional, List, Any

logger = logging.getLogger(__name__)

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "..", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB
CHUNK_SIZE_THRESHOLD = 10 * 1024 * 1024  # 10MB


def save_uploaded_file(file_content: bytes, original_filename: str) -> tuple[str, str]:
    ext = original_filename.rsplit(".", 1)[-1].lower() if "." in original_filename else ""
    if ext not in ("csv", "xlsx", "json"):
        raise ValueError(f"Unsupported format. Accepted: CSV, XLSX, JSON. Got: {ext}")
    if len(file_content) > MAX_FILE_SIZE:
        raise ValueError("File exceeds 50MB limit. Please reduce the file size.")

    unique_name = f"{uuid.uuid4().hex}.{ext}"
    file_path = os.path.join(UPLOAD_DIR, unique_name)
    with open(file_path, "wb") as f:
        f.write(file_content)
    return file_path, ext


def parse_file(file_path: str, file_type: str) -> pd.DataFrame:
    if file_type == "csv":
        for encoding in ["utf-8", "latin-1", "cp1252"]:
            try:
                if os.path.getsize(file_path) > CHUNK_SIZE_THRESHOLD:
                    chunks = pd.read_csv(file_path, encoding=encoding, chunksize=10000)
                    df = pd.concat(chunks, ignore_index=True)
                else:
                    df = pd.read_csv(file_path, encoding=encoding)
                return _post_process(df)
            except UnicodeDecodeError:
                continue
        raise ValueError("Could not read file. Please save as UTF-8.")
    elif file_type == "xlsx":
        df = pd.read_excel(file_path, engine="openpyxl")
        return _post_process(df)
    elif file_type == "json":
        df = pd.read_json(file_path)
        return _post_process(df)
    else:
        raise ValueError(f"Unsupported file type: {file_type}")


def _post_process(df: pd.DataFrame) -> pd.DataFrame:
    if df.shape[0] < 2:
        raise ValueError("Dataset must have at least 2 rows for analysis.")

    first_row = df.iloc[0]
    if all(_looks_like_data(v) for v in first_row):
        if all(isinstance(c, int) for c in df.columns):
            df.columns = [f"Column_{i+1}" for i in range(df.shape[1])]

    for col in df.columns:
        if df[col].dtype == object:
            try:
                df[col] = pd.to_datetime(df[col], infer_datetime_format=True)
            except (ValueError, TypeError):
                pass

    for col in df.columns:
        if df[col].dtype == object:
            unique = df[col].nunique()
            if unique < 50:
                df[col] = df[col].astype("category")

    return df


def _looks_like_data(value) -> bool:
    if isinstance(value, (int, float)):
        return True
    try:
        float(value)
        return True
    except (ValueError, TypeError):
        return False


def profile_dataframe(df: pd.DataFrame) -> dict:
    columns_meta = []
    for col in df.columns:
        meta = {
            "name": col,
            "dtype": _classify_dtype(df[col]),
            "unique_count": int(df[col].nunique()),
            "null_count": int(df[col].isnull().sum()),
            "null_percentage": round(float(df[col].isnull().sum() / len(df) * 100), 2),
            "min": None,
            "max": None,
            "mean": None,
            "median": None,
            "mode": None,
            "std": None,
            "sample_values": [],
        }

        sample = df[col].dropna().unique()[:5]
        meta["sample_values"] = [_make_serializable(v) for v in sample]

        if pd.api.types.is_numeric_dtype(df[col]):
            meta["min"] = _make_serializable(df[col].min())
            meta["max"] = _make_serializable(df[col].max())
            meta["mean"] = round(float(df[col].mean()), 4) if not df[col].isnull().all() else None
            meta["median"] = round(float(df[col].median()), 4) if not df[col].isnull().all() else None
            meta["std"] = round(float(df[col].std()), 4) if not df[col].isnull().all() else None
            mode_vals = df[col].mode()
            meta["mode"] = _make_serializable(mode_vals.iloc[0]) if len(mode_vals) > 0 else None
        elif pd.api.types.is_datetime64_any_dtype(df[col]):
            meta["min"] = str(df[col].min()) if not df[col].isnull().all() else None
            meta["max"] = str(df[col].max()) if not df[col].isnull().all() else None
            meta["sample_values"] = [str(v) for v in sample[:5]]
        else:
            mode_vals = df[col].mode()
            meta["mode"] = str(mode_vals.iloc[0]) if len(mode_vals) > 0 else None

        columns_meta.append(meta)

    outlier_info = _detect_outliers(df)

    profile = {
        "row_count": int(df.shape[0]),
        "column_count": int(df.shape[1]),
        "total_nulls": int(df.isnull().sum().sum()),
        "duplicate_row_count": int(df.duplicated().sum()),
        "memory_size_bytes": int(df.memory_usage(deep=True).sum()),
        "columns": columns_meta,
        "outliers": outlier_info,
    }
    return profile


def _classify_dtype(series: pd.Series) -> str:
    if pd.api.types.is_datetime64_any_dtype(series):
        return "datetime"
    if pd.api.types.is_numeric_dtype(series):
        if pd.api.types.is_integer_dtype(series):
            return "integer"
        return "float"
    if hasattr(series, "cat"):
        return "categorical"
    if series.dtype == object:
        if series.nunique() < 50:
            return "categorical"
        return "text"
    return str(series.dtype)


def _detect_outliers(df: pd.DataFrame) -> list:
    outliers = []
    for col in df.select_dtypes(include=[np.number]).columns:
        q1 = df[col].quantile(0.25)
        q3 = df[col].quantile(0.75)
        iqr = q3 - q1
        if iqr == 0:
            continue
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        count = int(((df[col] < lower) | (df[col] > upper)).sum())
        if count > 0:
            outliers.append({"column": col, "count": count, "lower_bound": round(float(lower), 4), "upper_bound": round(float(upper), 4)})
    return outliers


def _make_serializable(value):
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        return float(value)
    if isinstance(value, np.bool_):
        return bool(value)
    if isinstance(value, (pd.Timestamp, np.datetime64)):
        return str(value)
    if isinstance(value, np.ndarray):
        return value.tolist()
    return value


def clean_dataframe(df: pd.DataFrame, options: dict) -> pd.DataFrame:
    if options.get("remove_duplicates"):
        df = df.drop_duplicates()

    if options.get("fill_numeric_nulls"):
        for col in df.select_dtypes(include=[np.number]).columns:
            df[col] = df[col].fillna(df[col].median())

    if options.get("fill_categorical_nulls"):
        for col in df.select_dtypes(include=["category", "object"]).columns:
            df[col] = df[col].fillna("Unknown")

    if options.get("remove_high_null_rows"):
        threshold = df.shape[1] * 0.5
        df = df.dropna(thresh=int(df.shape[1] - threshold))

    if options.get("remove_outliers"):
        for col in df.select_dtypes(include=[np.number]).columns:
            q1 = df[col].quantile(0.25)
            q3 = df[col].quantile(0.75)
            iqr = q3 - q1
            if iqr == 0:
                continue
            lower = q1 - 3 * iqr
            upper = q3 + 3 * iqr
            df = df[(df[col] >= lower) & (df[col] <= upper)]

    return df.reset_index(drop=True)


def load_dataframe(file_path: str) -> pd.DataFrame:
    ext = file_path.rsplit(".", 1)[-1].lower()
    return parse_file(file_path, ext)


def get_column_values(df: pd.DataFrame, column: str) -> list:
    if column not in df.columns:
        raise ValueError(f"Column '{column}' not found")
    return [_make_serializable(v) for v in df[column].dropna().unique().tolist()]


def get_data_preview(df: pd.DataFrame, rows: int = 20) -> list:
    preview = df.head(rows)
    records = []
    for _, row in preview.iterrows():
        record = {}
        for col in preview.columns:
            record[col] = _make_serializable(row[col])
        records.append(record)
    return records


def get_data_subset_for_ai(df: pd.DataFrame, max_rows: int = 100) -> str:
    subset = df.head(max_rows)
    records = get_data_preview(subset, max_rows)
    return json.dumps(records, default=str)


def get_chart_data(df: pd.DataFrame, x_column: str, y_column: str = None,
                   group_by: str = None, aggregation: str = "sum",
                   filters: dict = None, sort_order: str = None,
                   limit: int = None) -> list:
    filtered_df = df.copy()

    if filters:
        for col, vals in filters.items():
            if col in filtered_df.columns and vals:
                filtered_df = filtered_df[filtered_df[col].isin(vals)]

    if filtered_df.empty:
        return []

    agg_map = {"sum": "sum", "avg": "mean", "count": "count", "min": "min", "max": "max"}
    agg_func = agg_map.get(aggregation, "sum")

    if y_column and group_by:
        grouped = filtered_df.groupby([x_column, group_by])[y_column].agg(agg_func).reset_index()
        pivoted = grouped.pivot(index=x_column, columns=group_by, values=y_column).reset_index()
        pivoted = pivoted.fillna(0)
        result = pivoted.to_dict(orient="records")
    elif y_column:
        grouped = filtered_df.groupby(x_column)[y_column].agg(agg_func).reset_index()
        result = grouped.to_dict(orient="records")
    else:
        grouped = filtered_df.groupby(x_column).size().reset_index(name="count")
        result = grouped.to_dict(orient="records")

    if sort_order == "asc":
        sort_col = y_column or "count"
        result = sorted(result, key=lambda x: x.get(sort_col, 0))
    elif sort_order == "desc":
        sort_col = y_column or "count"
        result = sorted(result, key=lambda x: x.get(sort_col, 0), reverse=True)

    if limit and limit > 0:
        result = result[:limit]

    serialized = []
    for record in result:
        serialized.append({k: _make_serializable(v) for k, v in record.items()})

    return serialized
