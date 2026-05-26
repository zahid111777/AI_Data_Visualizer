import json
import logging
from services.llm_service import llm_service
from services.data_processing_service import get_data_subset_for_ai

logger = logging.getLogger(__name__)

QA_SYSTEM_PROMPT = """You are a data analyst answering questions about a dataset. 

Rules:
- Answer based ONLY on the actual data provided
- Include specific numbers and percentages
- If you suggest a chart to visualize the answer, include it in the suggested_chart field
- If the data cannot answer the question, say so honestly
- Keep answers concise but informative

Return ONLY valid JSON in this format:
{
  "answer": "Your detailed answer here",
  "key_numbers": [
    {"label": "Metric Name", "value": "123"}
  ],
  "suggested_chart": null
}

For suggested_chart, use this format if applicable (or null if not):
{
  "chart_type": "bar",
  "title": "Chart Title",
  "x_column": "column_name",
  "y_column": "column_name",
  "aggregation": "sum"
}"""


def ask_question(question: str, columns_metadata: list, df, conversation_history: list = None,
                 preferred_provider: str = "auto") -> dict:
    data_subset = get_data_subset_for_ai(df)

    history_text = ""
    if conversation_history:
        history_parts = []
        for msg in conversation_history[-6:]:
            history_parts.append(f"{msg['role'].upper()}: {msg['content']}")
        history_text = f"\n\nPrevious conversation:\n" + "\n".join(history_parts)

    user_content = f"""Dataset columns:
{json.dumps(columns_metadata, indent=2, default=str)}

Data sample (first 100 rows):
{data_subset}
{history_text}

Question: {question}"""

    try:
        response = llm_service.call_llm(QA_SYSTEM_PROMPT, user_content, preferred_provider)
        cleaned = _extract_json(response)
        result = json.loads(cleaned)

        if "answer" not in result:
            result = {"answer": response, "key_numbers": None, "suggested_chart": None}

        return result
    except (json.JSONDecodeError, Exception) as e:
        logger.error(f"Q&A failed: {e}")
        return {
            "answer": f"I encountered an issue analyzing your data. The error was: {str(e)}. Please try rephrasing your question.",
            "key_numbers": None,
            "suggested_chart": None,
        }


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
