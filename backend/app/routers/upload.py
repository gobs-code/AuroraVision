import os
import uuid
import aiofiles
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from pydantic import BaseModel
from app.auth import get_current_user
from app.models import User
from app.config import get_settings

router = APIRouter(prefix="/api", tags=["upload"])
settings = get_settings()

ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp"}


class UploadResponse(BaseModel):
    file_id: str
    url: str
    filename: str


@router.post("/upload", response_model=UploadResponse)
async def upload_file(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
):
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail="仅支持 JPG/PNG/WebP 格式")

    content = await file.read()
    if len(content) > settings.MAX_UPLOAD_SIZE:
        raise HTTPException(status_code=400, detail="文件大小不能超过 10MB")

    # Generate unique filename
    ext = file.filename.split(".")[-1] if file.filename else "jpg"
    file_id = str(uuid.uuid4())
    filename = f"{file_id}.{ext}"

    # Save to uploads directory
    user_dir = os.path.join(settings.UPLOAD_DIR, user.id)
    os.makedirs(user_dir, exist_ok=True)
    filepath = os.path.join(user_dir, filename)

    async with aiofiles.open(filepath, "wb") as f:
        await f.write(content)

    url = f"/api/files/{user.id}/{filename}"
    return UploadResponse(file_id=file_id, url=url, filename=filename)
