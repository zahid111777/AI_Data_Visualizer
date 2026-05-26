import io
import json
import logging
import os
from datetime import datetime
from typing import Optional
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from services.data_processing_service import load_dataframe, get_chart_data, _make_serializable

logger = logging.getLogger(__name__)

EXPORT_DIR = os.path.join(os.path.dirname(__file__), "..", "uploads", "exports")
os.makedirs(EXPORT_DIR, exist_ok=True)


def generate_pdf_report(dashboard, dataset, chart_configs: list) -> str:
    pdf_path = os.path.join(EXPORT_DIR, f"report_{dashboard.id}_{datetime.now().strftime('%Y%m%d%H%M%S')}.pdf")
    doc = SimpleDocTemplate(pdf_path, pagesize=A4, topMargin=0.5 * inch, bottomMargin=0.5 * inch)
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle("CustomTitle", parent=styles["Title"], fontSize=20, spaceAfter=20,
                                  textColor=colors.HexColor("#6366F1"))
    subtitle_style = ParagraphStyle("CustomSubtitle", parent=styles["Heading2"], fontSize=14, spaceAfter=12,
                                     textColor=colors.HexColor("#1E293B"))
    body_style = ParagraphStyle("CustomBody", parent=styles["Normal"], fontSize=10, spaceAfter=8,
                                 leading=14)

    elements = []

    elements.append(Paragraph(dashboard.title or "Data Analysis Report", title_style))
    elements.append(Paragraph(f"Dataset: {dataset.original_filename}", subtitle_style))
    elements.append(Paragraph(f"Generated: {datetime.now().strftime('%B %d, %Y %H:%M')}", body_style))
    elements.append(Paragraph(f"Rows: {dataset.row_count:,} | Columns: {dataset.column_count}", body_style))
    elements.append(Spacer(1, 20))

    if dashboard.stat_cards_config:
        try:
            stat_cards = json.loads(dashboard.stat_cards_config)
            elements.append(Paragraph("Key Metrics", subtitle_style))
            for card in stat_cards:
                elements.append(Paragraph(f"<b>{card.get('title', '')}</b>: {card.get('value', 'N/A')}", body_style))
            elements.append(Spacer(1, 15))
        except json.JSONDecodeError:
            pass

    try:
        df = load_dataframe(dataset.file_path)
        for i, chart_config in enumerate(chart_configs):
            try:
                chart_img_path = _render_chart_image(df, chart_config, i)
                if chart_img_path:
                    elements.append(Paragraph(chart_config.title, subtitle_style))
                    elements.append(Image(chart_img_path, width=5.5 * inch, height=3.5 * inch))
                    if chart_config.ai_reasoning:
                        elements.append(Paragraph(f"<i>{chart_config.ai_reasoning}</i>", body_style))
                    elements.append(Spacer(1, 15))
            except Exception as e:
                logger.error(f"Failed to render chart {chart_config.title}: {e}")
    except Exception as e:
        logger.error(f"Failed to load dataframe for PDF: {e}")

    if dashboard.ai_narrative:
        elements.append(Paragraph("AI Analysis Summary", subtitle_style))
        narrative = dashboard.ai_narrative.replace("\n", "<br/>")
        elements.append(Paragraph(narrative, body_style))
        elements.append(Spacer(1, 15))

    if dataset.columns_metadata:
        try:
            cols_meta = json.loads(dataset.columns_metadata)
            null_cols = [c for c in cols_meta if c.get("null_count", 0) > 0]
            if null_cols:
                elements.append(Paragraph("Data Quality Notes", subtitle_style))
                for col in null_cols:
                    elements.append(Paragraph(
                        f"Column '{col['name']}' has {col['null_count']} missing values ({col.get('null_percentage', 0)}%)",
                        body_style
                    ))
        except json.JSONDecodeError:
            pass

    doc.build(elements)
    return pdf_path


def _render_chart_image(df, chart_config, index: int) -> Optional[str]:
    chart_data = get_chart_data(
        df,
        x_column=chart_config.x_column or df.columns[0],
        y_column=chart_config.y_column,
        group_by=chart_config.group_by_column,
        aggregation=chart_config.aggregation,
        sort_order=chart_config.sort_order,
        limit=chart_config.limit
    )

    if not chart_data:
        return None

    fig, ax = plt.subplots(figsize=(8, 5))
    palette = ["#6366F1", "#8B5CF6", "#EC4899", "#F59E0B", "#10B981", "#3B82F6"]

    x_col = chart_config.x_column or list(chart_data[0].keys())[0]
    y_col = chart_config.y_column or "count"

    chart_type = chart_config.chart_type

    if chart_type in ("bar", "stacked_bar"):
        x_vals = [str(d.get(x_col, "")) for d in chart_data]
        y_vals = [float(d.get(y_col, 0)) for d in chart_data]
        ax.bar(x_vals[:20], y_vals[:20], color=palette[0])
        ax.set_xlabel(x_col)
        ax.set_ylabel(y_col)
        plt.xticks(rotation=45, ha="right")
    elif chart_type == "line":
        x_vals = [str(d.get(x_col, "")) for d in chart_data]
        y_vals = [float(d.get(y_col, 0)) for d in chart_data]
        ax.plot(x_vals, y_vals, color=palette[0], marker="o", markersize=3)
        ax.set_xlabel(x_col)
        ax.set_ylabel(y_col)
        plt.xticks(rotation=45, ha="right")
    elif chart_type in ("pie", "donut"):
        labels = [str(d.get(x_col, "")) for d in chart_data[:10]]
        values = [float(d.get(y_col, 0)) for d in chart_data[:10]]
        wedgeprops = {"width": 0.6} if chart_type == "donut" else {}
        ax.pie(values, labels=labels, colors=palette * 3, autopct="%1.1f%%", wedgeprops=wedgeprops)
    elif chart_type == "scatter":
        x_vals = [float(d.get(x_col, 0)) for d in chart_data]
        y_vals = [float(d.get(y_col, 0)) for d in chart_data]
        ax.scatter(x_vals, y_vals, color=palette[0], alpha=0.6)
        ax.set_xlabel(x_col)
        ax.set_ylabel(y_col)
    elif chart_type == "histogram":
        values = [float(d.get(x_col, 0)) for d in chart_data if d.get(x_col) is not None]
        ax.hist(values, bins=20, color=palette[0], edgecolor="white")
        ax.set_xlabel(x_col)
        ax.set_ylabel("Frequency")
    elif chart_type == "area":
        x_vals = [str(d.get(x_col, "")) for d in chart_data]
        y_vals = [float(d.get(y_col, 0)) for d in chart_data]
        ax.fill_between(range(len(x_vals)), y_vals, color=palette[0], alpha=0.3)
        ax.plot(range(len(x_vals)), y_vals, color=palette[0])
        ax.set_xticks(range(0, len(x_vals), max(1, len(x_vals) // 10)))
        ax.set_xticklabels([x_vals[i] for i in range(0, len(x_vals), max(1, len(x_vals) // 10))], rotation=45, ha="right")
    else:
        x_vals = [str(d.get(x_col, "")) for d in chart_data]
        y_vals = [float(d.get(y_col, 0)) for d in chart_data]
        ax.bar(x_vals[:20], y_vals[:20], color=palette[0])

    ax.set_title(chart_config.title, fontsize=12, fontweight="bold")
    plt.tight_layout()

    img_path = os.path.join(EXPORT_DIR, f"chart_{index}_{chart_config.id}.png")
    fig.savefig(img_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return img_path


def export_cleaned_csv(file_path: str) -> str:
    df = load_dataframe(file_path)
    csv_path = file_path.rsplit(".", 1)[0] + "_cleaned.csv"
    df.to_csv(csv_path, index=False)
    return csv_path
