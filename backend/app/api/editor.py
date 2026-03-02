import os
import uuid
import base64
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models import User
from app.auth import get_current_user

router = APIRouter(prefix="/api", tags=["editor"])


class SaveEditRequest(BaseModel):
    image_data: str  # base64 encoded image
    task_id: str
    original_image_url: str = ""


class SaveEditResponse(BaseModel):
    url: str
    file_id: str


@router.post("/editor/save", response_model=SaveEditResponse)
async def save_edited_image(
    req: SaveEditRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    # Decode base64 image
    try:
        # Remove data URL prefix if present
        data = req.image_data
        if "," in data:
            data = data.split(",", 1)[1]
        image_bytes = base64.b64decode(data)
    except Exception:
        raise HTTPException(status_code=400, detail="无效的图片数据")

    # Save to file
    file_id = str(uuid.uuid4())
    save_dir = os.path.join("./generated", req.task_id, "edited")
    os.makedirs(save_dir, exist_ok=True)
    filename = f"{file_id}.png"
    filepath = os.path.join(save_dir, filename)

    with open(filepath, "wb") as f:
        f.write(image_bytes)

    url = f"/api/generated/{req.task_id}/edited/{filename}"
    return SaveEditResponse(url=url, file_id=file_id)
