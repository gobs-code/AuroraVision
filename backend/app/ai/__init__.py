from app.config import get_settings
from app.services.ai_provider import AIProvider


def get_ai_provider() -> AIProvider:
    """Factory: return the configured AI provider instance."""
    settings = get_settings()
    provider_name = settings.AI_PROVIDER.lower()

    if provider_name == "gemini":
        from app.ai.gemini_provider import GeminiProvider
        return GeminiProvider()
    else:
        from app.ai.qwen_provider import QwenProvider
        return QwenProvider()
