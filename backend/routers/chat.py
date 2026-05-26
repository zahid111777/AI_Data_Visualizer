import json
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models.user import User
from models.dataset import Dataset
from models.chat_message import ChatMessage
from schemas.chat import ChatAskRequest, ChatResponse, ChatMessageResponse
from services.auth_service import get_current_user, require_user
from services.data_processing_service import load_dataframe
from services.qa_service import ask_question

router = APIRouter(prefix="/chat", tags=["Chat Q&A"])


@router.post("/{dataset_id}/ask", response_model=ChatResponse)
def ask_data_question(
    dataset_id: int,
    data: ChatAskRequest,
    current_user: Optional[User] = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    columns_metadata = json.loads(dataset.columns_metadata) if dataset.columns_metadata else []

    try:
        df = load_dataframe(dataset.file_path)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load dataset: {str(e)}")

    history = []
    if current_user:
        messages = (
            db.query(ChatMessage)
            .filter(ChatMessage.dataset_id == dataset_id, ChatMessage.user_id == current_user.id)
            .order_by(ChatMessage.created_at.desc())
            .limit(10)
            .all()
        )
        messages.reverse()
        history = [{"role": m.role, "content": m.content} for m in messages]

    preferred = current_user.preferred_provider if current_user else "auto"
    result = ask_question(data.question, columns_metadata, df, history, preferred)

    user_msg = ChatMessage(
        dataset_id=dataset_id,
        user_id=current_user.id if current_user else None,
        role="user",
        content=data.question,
    )
    db.add(user_msg)

    assistant_msg = ChatMessage(
        dataset_id=dataset_id,
        user_id=current_user.id if current_user else None,
        role="assistant",
        content=result.get("answer", ""),
        suggested_chart=json.dumps(result.get("suggested_chart")) if result.get("suggested_chart") else None,
        key_numbers=json.dumps(result.get("key_numbers"), default=str) if result.get("key_numbers") else None,
    )
    db.add(assistant_msg)
    db.commit()

    return ChatResponse(
        answer=result.get("answer", ""),
        key_numbers=result.get("key_numbers"),
        suggested_chart=result.get("suggested_chart"),
    )


@router.get("/{dataset_id}/history", response_model=list[ChatMessageResponse])
def get_chat_history(
    dataset_id: int,
    current_user: User = Depends(require_user),
    db: Session = Depends(get_db)
):
    messages = (
        db.query(ChatMessage)
        .filter(ChatMessage.dataset_id == dataset_id, ChatMessage.user_id == current_user.id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )
    return messages
