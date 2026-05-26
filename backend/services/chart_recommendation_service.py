import json
import logging
from services.llm_service import llm_service

logger = logging.getLogger(__name__)

CHART_RECOMMENDATION_PROMPT = """You are a data visualization expert. Analyze the dataset profile below and recommend the best charts and stat cards.

Rules for chart type selection:
- DateTime + Numeric → Line chart (trends over time)
- Categorical + Numeric → Bar chart (comparison)
- Two Numerics → Scatter plot (correlation)
- Single Categorical → Pie/Donut chart (distribution)
- Single Numeric → Histogram (frequency distribution)
- Multiple Numerics → Heatmap (correlation matrix)
- DateTime + Numeric + Categorical group → Area chart (trends by group)
- Categorical + Numeric + Categorical group → Stacked bar (grouped comparison)

Recommend 5-8 charts that tell a complete data story (trend → comparison → distribution → correlation).
Also recommend 3-4 stat cards showing important totals/averages.

Return ONLY valid JSON in this exact format:
{
  "stat_cards": [
    {"title": "Total Revenue", "value_expression": "sum of revenue column", "description": "Total revenue across all records"}
  ],
  "charts": [
    {
      "chart_type": "bar",
      "title": "Revenue by Category",
      "x_column": "category",
      "y_column": "revenue",
      "group_by_column": null,
      "aggregation": "sum",
      "reasoning": "Shows revenue distribution across categories",
      "insight_question": "Which category generates the most revenue?"
    }
  ]
}

Valid chart_type values: line, bar, pie, scatter, histogram, heatmap, area, donut, stacked_bar
Valid aggregation values: sum, avg, count, min, max"""


def get_chart_recommendations(columns_metadata: list, row_count: int, preferred_provider: str = "auto") -> dict:
    user_content = f"""Dataset has {row_count} rows.

Column details:
{json.dumps(columns_metadata, indent=2, default=str)}

Based on these columns, their types, and statistics, recommend the best charts and stat cards."""

    try:
        response = llm_service.call_llm(CHART_RECOMMENDATION_PROMPT, user_content, preferred_provider)
        cleaned = _extract_json(response)
        result = json.loads(cleaned)

        if "charts" not in result or "stat_cards" not in result:
            raise ValueError("Missing required keys in response")
        return result
    except (json.JSONDecodeError, ValueError) as e:
        logger.warning(f"LLM returned invalid JSON for chart recommendations: {e}. Retrying...")
        try:
            response = llm_service.call_llm(CHART_RECOMMENDATION_PROMPT, user_content, preferred_provider)
            cleaned = _extract_json(response)
            result = json.loads(cleaned)
            return result
        except Exception:
            logger.error("Retry also failed. Generating default recommendations.")
            return _generate_default_recommendations(columns_metadata)


def _extract_json(text: str) -> str:
    text = text.strip()
    if text.startswith("```json"):
        text = text[7:]
    if text.startswith("```"):
        text = text[3:]
    if text.endswith("```"):
        text = text[:-3]

    start = text.find("{")
    end = text.rfind("}") + 1
    if start != -1 and end > start:
        return text[start:end]
    return text


def _generate_default_recommendations(columns_metadata: list) -> dict:
    categorical_cols = [c for c in columns_metadata if c.get("dtype") in ("categorical", "text")]
    numeric_cols = [c for c in columns_metadata if c.get("dtype") in ("integer", "float")]

    charts = []
    stat_cards = []

    if numeric_cols:
        stat_cards.append({
            "title": f"Total Records",
            "value_expression": f"count",
            "description": "Total number of records"
        })
        for nc in numeric_cols[:2]:
            stat_cards.append({
                "title": f"Avg {nc['name']}",
                "value_expression": f"average of {nc['name']}",
                "description": f"Average value of {nc['name']}"
            })

    if categorical_cols and numeric_cols:
        charts.append({
            "chart_type": "bar",
            "title": f"{numeric_cols[0]['name']} by {categorical_cols[0]['name']}",
            "x_column": categorical_cols[0]["name"],
            "y_column": numeric_cols[0]["name"],
            "group_by_column": None,
            "aggregation": "sum",
            "reasoning": "Default bar chart showing distribution",
            "insight_question": f"How does {numeric_cols[0]['name']} vary by {categorical_cols[0]['name']}?"
        })

    if categorical_cols:
        charts.append({
            "chart_type": "pie",
            "title": f"Distribution of {categorical_cols[0]['name']}",
            "x_column": categorical_cols[0]["name"],
            "y_column": None,
            "group_by_column": None,
            "aggregation": "count",
            "reasoning": "Default pie chart showing category distribution",
            "insight_question": f"What is the distribution of {categorical_cols[0]['name']}?"
        })

    if not charts and numeric_cols:
        charts.append({
            "chart_type": "histogram",
            "title": f"Distribution of {numeric_cols[0]['name']}",
            "x_column": numeric_cols[0]["name"],
            "y_column": None,
            "group_by_column": None,
            "aggregation": "count",
            "reasoning": "Default histogram",
            "insight_question": f"What is the distribution of {numeric_cols[0]['name']}?"
        })

    return {"stat_cards": stat_cards, "charts": charts}
