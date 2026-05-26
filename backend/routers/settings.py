from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models.user import User
from schemas.llm import ProviderListResponse, ProviderUpdateRequest, ProviderTestRequest, ProviderTestResponse
from services.auth_service import require_user
from services.llm_service import llm_service
from services.encryption_service import encrypt_value, decrypt_value
from services.groq_provider import GroqProvider
from services.openrouter_provider import OpenRouterProvider
from services.openai_provider import OpenAIProvider
from services.gemini_provider import GeminiProvider

router = APIRouter(prefix="/settings", tags=["Settings"])


@router.get("/providers", response_model=ProviderListResponse)
def list_providers(current_user: User = Depends(require_user)):
    providers = llm_service.get_available_providers()

    user_providers = _get_user_provider_status(current_user)
    for p in providers:
        if p["name"] in user_providers:
            p["is_active"] = True

    return ProviderListResponse(
        providers=[{"name": p["name"], "is_active": p["is_active"], "model": p.get("model")} for p in providers],
        preferred=current_user.preferred_provider or "auto"
    )


@router.put("/providers")
def update_providers(
    data: ProviderUpdateRequest,
    current_user: User = Depends(require_user),
    db: Session = Depends(get_db)
):
    if data.preferred_provider is not None:
        current_user.preferred_provider = data.preferred_provider

    if data.groq_api_key is not None:
        if data.groq_api_key:
            current_user.encrypted_groq_key = encrypt_value(data.groq_api_key)
            llm_service.add_provider("groq", data.groq_api_key)
        else:
            current_user.encrypted_groq_key = None
            llm_service.remove_provider("groq")

    if data.openrouter_api_key is not None:
        if data.openrouter_api_key:
            current_user.encrypted_openrouter_key = encrypt_value(data.openrouter_api_key)
            llm_service.add_provider("openrouter", data.openrouter_api_key)
        else:
            current_user.encrypted_openrouter_key = None
            llm_service.remove_provider("openrouter")

    if data.openai_api_key is not None:
        if data.openai_api_key:
            current_user.encrypted_openai_key = encrypt_value(data.openai_api_key)
            llm_service.add_provider("openai", data.openai_api_key)
        else:
            current_user.encrypted_openai_key = None
            llm_service.remove_provider("openai")

    if data.gemini_api_key is not None:
        if data.gemini_api_key:
            current_user.encrypted_gemini_key = encrypt_value(data.gemini_api_key)
            llm_service.add_provider("gemini", data.gemini_api_key)
        else:
            current_user.encrypted_gemini_key = None
            llm_service.remove_provider("gemini")

    db.commit()
    return {"message": "Provider settings updated successfully"}


@router.post("/providers/test", response_model=ProviderTestResponse)
def test_provider(data: ProviderTestRequest, current_user: User = Depends(require_user)):
    api_key = data.api_key

    if not api_key:
        key_map = {
            "groq": current_user.encrypted_groq_key,
            "openrouter": current_user.encrypted_openrouter_key,
            "openai": current_user.encrypted_openai_key,
            "gemini": current_user.encrypted_gemini_key,
        }
        encrypted = key_map.get(data.provider)
        if encrypted:
            api_key = decrypt_value(encrypted)

    if not api_key:
        return ProviderTestResponse(success=False, message="No API key provided", provider=data.provider)

    provider_map = {
        "groq": lambda k: GroqProvider(api_key=k),
        "openrouter": lambda k: OpenRouterProvider(api_key=k),
        "openai": lambda k: OpenAIProvider(api_key=k),
        "gemini": lambda k: GeminiProvider(api_key=k),
    }

    factory = provider_map.get(data.provider)
    if not factory:
        return ProviderTestResponse(success=False, message="Unknown provider", provider=data.provider)

    try:
        provider = factory(api_key)
        response = provider.call("You are a test assistant.", "Say 'Connection successful!' in exactly those words.")
        return ProviderTestResponse(
            success=True,
            message=f"Connected successfully: {response[:100]}",
            provider=data.provider,
            model=provider.model
        )
    except Exception as e:
        return ProviderTestResponse(success=False, message=f"Connection failed: {str(e)}", provider=data.provider)


def _get_user_provider_status(user: User) -> set:
    active = set()
    if user.encrypted_groq_key:
        active.add("groq")
    if user.encrypted_openrouter_key:
        active.add("openrouter")
    if user.encrypted_openai_key:
        active.add("openai")
    if user.encrypted_gemini_key:
        active.add("gemini")
    return active
