import json
import logging
from services.llm_service import llm_service

logger = logging.getLogger(__name__)

NARRATIVE_PROMPT = """You are a data analyst writing a narrative summary for a business audience.

Write a 200-300 word narrative structured as:
1. **Overview**: What this data is about
2. **Trends**: What's changing or notable patterns
3. **Comparisons**: What stands out when comparing groups
4. **Anomalies**: Anything unusual in the data
5. **Recommendations**: Suggested actions based on the data

Requirements:
- Use specific numbers and percentages from the data
- Written for a non-technical audience (business manager level)
- Be concise and actionable
- Do NOT use markdown headers, just write flowing paragraphs with section labels in bold"""


def generate_narrative(columns_metadata: list, row_count: int, chart_descriptions: list = None,
                       preferred_provider: str = "auto") -> str:
    chart_info = ""
    if chart_descriptions:
        chart_info = f"\n\nCharts generated:\n{json.dumps(chart_descriptions, indent=2, default=str)}"

    user_content = f"""Dataset has {row_count} rows.

Column statistics:
{json.dumps(columns_metadata, indent=2, default=str)}
{chart_info}

Write a narrative summary of this data."""

    try:
        narrative = llm_service.call_llm(NARRATIVE_PROMPT, user_content, preferred_provider)
        return narrative.strip()
    except Exception as e:
        logger.error(f"Failed to generate narrative: {e}")
        return _generate_default_narrative(columns_metadata, row_count)


def _generate_default_narrative(columns_metadata: list, row_count: int) -> str:
    col_names = [c["name"] for c in columns_metadata]
    numeric_cols = [c for c in columns_metadata if c.get("dtype") in ("integer", "float")]

    narrative = f"**Overview**: This dataset contains {row_count} records across {len(columns_metadata)} columns ({', '.join(col_names[:5])}"
    if len(col_names) > 5:
        narrative += f", and {len(col_names) - 5} more"
    narrative += ")."

    if numeric_cols:
        stats_parts = []
        for nc in numeric_cols[:3]:
            if nc.get("mean") is not None:
                stats_parts.append(f"{nc['name']} averages {nc['mean']}")
        if stats_parts:
            narrative += f" **Trends**: Key metrics show that {'; '.join(stats_parts)}."

    null_cols = [c for c in columns_metadata if c.get("null_count", 0) > 0]
    if null_cols:
        narrative += f" **Anomalies**: {len(null_cols)} column(s) contain missing values that may need attention."

    narrative += " **Recommendations**: Review the dashboard charts for detailed patterns and use the Q&A feature to explore specific questions about this data."

    return narrative
