import os
import re
import io
import uuid
import logging
import subprocess
import aiofiles
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from PIL import Image
from app.auth import get_current_user
from app.models import User
from app.config import get_settings

# Register AVIF/HEIF support
try:
    import pillow_heif
    pillow_heif.register_heif_opener()
except ImportError:
    pass

logger = logging.getLogger("upload")

router = APIRouter(prefix="/api", tags=["upload"])
settings = get_settings()

ALLOWED_TYPES = {
    "image/jpeg", "image/png", "image/webp", "image/gif",
    "image/bmp", "image/tiff", "image/svg+xml", "image/heic",
    "image/heif", "image/avif", "application/octet-stream",
}
ALLOWED_EXTS = {"jpg", "jpeg", "png", "webp", "gif", "bmp", "tiff", "tif", "svg", "heic", "heif", "avif"}

# 视频上传支持
VIDEO_TYPES = {
    "video/mp4", "video/quicktime", "video/x-msvideo", "video/webm",
    "video/x-matroska", "video/avi", "application/octet-stream",
}
VIDEO_EXTS = {"mp4", "mov", "avi", "mkv", "webm", "flv", "m4v"}
MAX_VIDEO_SIZE = 100 * 1024 * 1024  # 100MB


class UploadResponse(BaseModel):
    file_id: str
    url: str
    filename: str


def _parse_multipart(body: bytes, boundary: str):
    """手动解析 multipart body，完全不依赖 Starlette 的 form 解析。"""
    sep = f"--{boundary}".encode()
    parts = body.split(sep)

    for part in parts:
        part = part.strip(b"\r\n")
        if not part or part == b"--":
            continue

        header_end = part.find(b"\r\n\r\n")
        if header_end < 0:
            continue

        raw_headers = part[:header_end].decode("utf-8", errors="replace")
        file_data = part[header_end + 4:]
        if file_data.endswith(b"\r\n"):
            file_data = file_data[:-2]

        # 只处理 name="file" 的 part
        if 'name="file"' not in raw_headers:
            continue

        # 提取 filename
        m = re.search(r'filename="([^"]*)"', raw_headers)
        filename = m.group(1) if m else "upload.jpg"

        # 提取 Content-Type
        ct_match = re.search(r"Content-Type:\s*(\S+)", raw_headers, re.IGNORECASE)
        content_type = ct_match.group(1) if ct_match else "application/octet-stream"

        return file_data, filename, content_type

    return None, None, None


@router.post("/upload")
async def upload_file(
    request: Request,
    user: User = Depends(get_current_user),
):
    """
    文件上传接口。
    完全手动解析 multipart body，兼容 Content-Type 缺少 boundary 的情况。
    不使用 response_model 以避免 FastAPI 对请求做额外处理。
    """
    # 直接从 ASGI scope 读取原始 content-type header，绕过 Starlette 的 Headers 缓存
    raw_ct = ""
    for key, val in request.scope.get("headers", []):
        if key == b"content-type":
            raw_ct = val.decode("utf-8", errors="replace")
            break

    logger.warning(f"[UPLOAD] Content-Type: {raw_ct[:200]}")

    body = await request.body()
    logger.warning(f"[UPLOAD] Body length: {len(body)}, first 80 bytes: {body[:80]!r}")

    if not body:
        raise HTTPException(status_code=400, detail="请求体为空")

    # ── 提取 boundary ──
    boundary = None

    # 1) 先从 Content-Type header 提取
    if "boundary=" in raw_ct:
        boundary = raw_ct.split("boundary=")[-1].strip().strip('"')

    # 2) 如果 header 中没有，从 body 第一行提取
    if not boundary and body.startswith(b"--"):
        end = body.find(b"\r\n")
        if end > 2:
            boundary = body[2:end].decode("utf-8", errors="replace")

    logger.warning(f"[UPLOAD] Extracted boundary: {boundary!r}")

    if not boundary:
        raise HTTPException(
            status_code=400,
            detail=f"无法解析上传数据，缺少 boundary。Content-Type: {raw_ct[:100]}, body前20字节: {body[:20]!r}"
        )

    # ── 手动解析 multipart ──
    file_data, filename, file_ct = _parse_multipart(body, boundary)
    logger.warning(f"[UPLOAD] Parse result: filename={filename}, content_type={file_ct}, data_len={len(file_data) if file_data else 0}")

    if file_data is None:
        raise HTTPException(status_code=400, detail="未找到上传文件 (name='file')")

    if file_ct not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail=f"仅支持 JPG/PNG/WebP/GIF/BMP/HEIC/AVIF 等图片格式，收到: {file_ct}")

    if len(file_data) > settings.MAX_UPLOAD_SIZE:
        raise HTTPException(status_code=400, detail="文件大小不能超过 10MB")

    # ── Convert exotic formats to PNG for maximum compatibility ──
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "jpg"
    if ext not in ALLOWED_EXTS:
        ext = "jpg"

    NEEDS_CONVERT = {"avif", "heic", "heif", "tiff", "tif", "bmp", "svg"}
    if ext in NEEDS_CONVERT:
        logger.info(f"[UPLOAD] Converting {ext} to PNG for compatibility")
        try:
            img = Image.open(io.BytesIO(file_data))
            buf = io.BytesIO()
            img.convert("RGBA" if img.mode == "RGBA" else "RGB").save(buf, format="PNG")
            file_data = buf.getvalue()
            ext = "png"
            logger.info(f"[UPLOAD] Converted to PNG, size={len(file_data)}")
        except Exception:
            # Fallback: try ffmpeg
            try:
                tmp_in = f"/tmp/upload_in_{uuid.uuid4().hex}.{ext}"
                tmp_out = f"/tmp/upload_out_{uuid.uuid4().hex}.png"
                with open(tmp_in, "wb") as tf:
                    tf.write(file_data)
                result = subprocess.run(
                    ["ffmpeg", "-y", "-i", tmp_in, tmp_out],
                    capture_output=True, timeout=30,
                )
                if result.returncode == 0 and os.path.exists(tmp_out):
                    with open(tmp_out, "rb") as tf:
                        file_data = tf.read()
                    ext = "png"
                    logger.info(f"[UPLOAD] Converted via ffmpeg to PNG, size={len(file_data)}")
                os.remove(tmp_in)
                if os.path.exists(tmp_out):
                    os.remove(tmp_out)
            except Exception as e2:
                logger.error(f"[UPLOAD] Format conversion failed: {e2}, saving original")

    # ── 保存文件 ──
    file_id = str(uuid.uuid4())
    save_name = f"{file_id}.{ext}"

    user_dir = os.path.join(settings.UPLOAD_DIR, user.id)
    os.makedirs(user_dir, exist_ok=True)
    filepath = os.path.join(user_dir, save_name)

    async with aiofiles.open(filepath, "wb") as f:
        await f.write(file_data)

    url = f"/api/files/{user.id}/{save_name}"
    return JSONResponse(content={"file_id": file_id, "url": url, "filename": save_name})


@router.post("/upload-video")
async def upload_video_file(
    request: Request,
    user: User = Depends(get_current_user),
):
    """
    视频文件上传接口。
    支持 mp4/mov/avi/mkv/webm，最大 100MB。
    返回 file_id 和 url，用于后续爆款复刻分析。
    """
    raw_ct = ""
    for key, val in request.scope.get("headers", []):
        if key == b"content-type":
            raw_ct = val.decode("utf-8", errors="replace")
            break

    body = await request.body()
    if not body:
        raise HTTPException(status_code=400, detail="请求体为空")

    # 提取 boundary
    boundary = None
    if "boundary=" in raw_ct:
        boundary = raw_ct.split("boundary=")[-1].strip().strip('"')
    if not boundary and body.startswith(b"--"):
        end = body.find(b"\r\n")
        if end > 2:
            boundary = body[2:end].decode("utf-8", errors="replace")

    if not boundary:
        raise HTTPException(status_code=400, detail="无法解析上传数据")

    file_data, filename, file_ct = _parse_multipart(body, boundary)
    if file_data is None:
        raise HTTPException(status_code=400, detail="未找到上传文件")

    # 检查文件扩展名
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in VIDEO_EXTS:
        raise HTTPException(
            status_code=400,
            detail=f"仅支持 MP4/MOV/AVI/MKV/WebM 视频格式，收到: .{ext}"
        )

    if len(file_data) > MAX_VIDEO_SIZE:
        raise HTTPException(status_code=400, detail="视频文件不能超过 100MB")

    # 保存视频文件
    file_id = str(uuid.uuid4())
    save_name = f"{file_id}.{ext}"

    user_dir = os.path.join(settings.UPLOAD_DIR, user.id)
    os.makedirs(user_dir, exist_ok=True)
    filepath = os.path.join(user_dir, save_name)

    async with aiofiles.open(filepath, "wb") as f:
        await f.write(file_data)

    logger.info(f"[UPLOAD-VIDEO] Saved: {filepath}, size={len(file_data)}")

    url = f"/api/files/{user.id}/{save_name}"
    return JSONResponse(content={
        "file_id": file_id,
        "url": url,
        "filename": save_name,
        "type": "video",
    })
