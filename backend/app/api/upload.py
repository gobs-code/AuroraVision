import os
import uuid
import aiofiles
from fastapi import APIRouter, Depends, HTTPException, Request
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
    request: Request,
    user: User = Depends(get_current_user),
):
    """
    处理文件上传。
    兼容前端 axios 错误设置 Content-Type: multipart/form-data（缺少 boundary）的情况。
    """
    content_type = request.headers.get("content-type", "")

    # ── 修复缺少 boundary 的 Content-Type ──
    if "multipart/form-data" in content_type and "boundary" not in content_type:
        body = await request.body()  # 读取并缓存 body
        if body.startswith(b"--"):
            end = body.find(b"\r\n")
            if end > 2:
                boundary = body[2:end].decode()
                fixed_ct = f"multipart/form-data; boundary={boundary}"
                # 修改 ASGI scope 中的 headers，让 Starlette form 解析器能正常工作
                new_headers = []
                for k, v in request.scope["headers"]:
                    if k == b"content-type":
                        new_headers.append((k, fixed_ct.encode()))
                    else:
                        new_headers.append((k, v))
                request.scope["headers"] = new_headers

    # ── 解析 form 数据 ──
    form = await request.form()
    file = form.get("file")

    if not file:
        raise HTTPException(status_code=400, detail="未找到上传文件")

    if hasattr(file, "content_type") and file.content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail="仅支持 JPG/PNG/WebP 格式")

    content = await file.read()
    if len(content) > settings.MAX_UPLOAD_SIZE:
        raise HTTPException(status_code=400, detail="文件大小不能超过 10MB")

    # Generate unique filename
    original_name = getattr(file, "filename", "") or "upload.jpg"
    ext = original_name.split(".")[-1] if "." in original_name else "jpg"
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
