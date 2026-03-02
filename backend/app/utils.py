import os
from app.config import get_settings

settings = get_settings()


def get_full_url(path: str) -> str:
    """Convert relative path to full URL."""
    if path.startswith("http"):
        return path
    return f"{settings.SITE_URL}{path}"


def ensure_dir(path: str):
    """Ensure directory exists."""
    os.makedirs(path, exist_ok=True)
