"""
火山方舟 (Volcengine Ark) 图生图服务。
API: POST https://ark.cn-beijing.volces.com/api/v3/images/generations
Model: doubao-seedream-4-0-i2i-250708 (图生图)

使用 ARK_API_KEY Bearer Token 认证，比 V4 HMAC 签名更简单。
直接把原图URL/base64 + prompt 丢给模型，模型生成完整新图。
"""

import os
import io
import base64
import json
import asyncio
import logging
from typing import Optional

import httpx
from PIL import Image

from app.config import get_settings

logger = logging.getLogger("volcengine_image")

# ── Ark API 配置 ──
ARK_API_URL = "https://ark.cn-beijing.volces.com/api/v3/images/generations"
ARK_MODEL = "doubao-seedream-4-0-i2i-250708"

# 尺寸映射 (宽x高 → Ark size 字符串)
SIZE_MAP = {
    (800, 800): "1024x1024",
    (750, 1000): "768x1024",
    (1242, 1660): "768x1024",
    (1600, 1600): "1024x1024",
    (1024, 1024): "1024x1024",
}


def _map_size(width: int, height: int) -> str:
    """将目标尺寸映射到 Ark 支持的尺寸。"""
    if (width, height) in SIZE_MAP:
        return SIZE_MAP[(width, height)]
    ratio = width / height
    if ratio > 1.3:
        return "1280x720"      # 横向
    elif ratio < 0.77:
        return "720x1280"      # 纵向
    else:
        return "1024x1024"     # 正方形


def _prepare_image_url(image_path: str) -> str:
    """读取本地图片，转成 data URI (base64)。"""
    local_path = image_path
    if local_path.startswith("file://"):
        local_path = local_path[7:]

    if not os.path.exists(local_path):
        raise FileNotFoundError(f"图片不存在: {local_path}")

    with Image.open(local_path) as img:
        if img.mode in ("RGBA", "P", "LA"):
            img = img.convert("RGB")

        # 限制最大边 2048 (Ark 限制)
        w, h = img.size
        max_dim = max(w, h)
        if max_dim > 2048:
            scale = 2048 / max_dim
            img = img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)

        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=90)
        img_bytes = buf.getvalue()

    # Ark API 接受 data URI 格式
    b64 = base64.b64encode(img_bytes).decode("utf-8")
    return f"data:image/jpeg;base64,{b64}"


async def generate_image_jimeng(
    image_path: str,
    prompt: str,
    save_path: str,
    seed: int = -1,
    scale: float = 0.5,
    width: int = 1024,
    height: int = 1024,
    max_wait: int = 120,
    poll_interval: int = 3,
) -> str:
    """
    图生图：原图 + prompt → 模型直接生成完整场景图。

    使用火山方舟 Ark API v3 (Bearer Token)。

    Args:
        image_path: 本地产品图路径
        prompt: 场景描述
        save_path: 保存路径
        scale: prompt 权重 (0-1)
        width/height: 期望输出尺寸
        max_wait: 最大等待秒数（Ark API 同步返回，此参数保留兼容）
        poll_interval: 保留兼容

    Returns:
        保存的图片路径，失败返回空字符串
    """
    settings = get_settings()
    api_key = settings.ARK_API_KEY

    if not api_key:
        logger.error("[JIMENG-IMG] ARK_API_KEY 未配置")
        return ""

    try:
        # 准备图片
        image_data_uri = _prepare_image_url(image_path)
        ark_size = _map_size(width, height)

        logger.info(
            f"[JIMENG-IMG] Ark i2i: prompt={prompt[:80]}..., "
            f"size={ark_size}, model={ARK_MODEL}"
        )

        # 构建请求
        payload = {
            "model": ARK_MODEL,
            "prompt": prompt,
            "image": [image_data_uri],
            "size": ark_size,
            "response_format": "url",
            "watermark": False,
            "seed": seed if seed > 0 else None,
        }
        # 去除 None 值
        payload = {k: v for k, v in payload.items() if v is not None}

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        }

        # 调用 API (同步返回结果)
        async with httpx.AsyncClient(timeout=120) as client:
            resp = await client.post(ARK_API_URL, json=payload, headers=headers)

            if resp.status_code != 200:
                error_data = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {}
                error_info = error_data.get("error", {})
                error_code = error_info.get("code", resp.status_code)
                error_msg = error_info.get("message", resp.text[:200])
                logger.error(f"[JIMENG-IMG] Ark API error: {error_code} - {error_msg}")
                return ""

            result = resp.json()

        # 解析结果
        images = result.get("data", [])
        if not images:
            logger.error(f"[JIMENG-IMG] Ark API returned no images: {json.dumps(result, ensure_ascii=False)[:300]}")
            return ""

        image_url = images[0].get("url", "")
        if not image_url:
            # 尝试 b64_json 格式
            b64_data = images[0].get("b64_json", "")
            if b64_data:
                os.makedirs(os.path.dirname(save_path), exist_ok=True)
                img_bytes = base64.b64decode(b64_data)
                with open(save_path, "wb") as f:
                    f.write(img_bytes)
                file_size = os.path.getsize(save_path)
                logger.info(f"[JIMENG-IMG] ✅ Image saved (b64): {save_path} ({file_size // 1024}KB)")
                return save_path
            logger.error("[JIMENG-IMG] No url or b64_json in response")
            return ""

        # 下载图片
        logger.info(f"[JIMENG-IMG] Downloading from URL...")
        async with httpx.AsyncClient(timeout=60) as client:
            dl_resp = await client.get(image_url)
            if dl_resp.status_code == 200:
                os.makedirs(os.path.dirname(save_path), exist_ok=True)
                with open(save_path, "wb") as f:
                    f.write(dl_resp.content)
                file_size = os.path.getsize(save_path)
                logger.info(f"[JIMENG-IMG] ✅ Image saved: {save_path} ({file_size // 1024}KB)")
                return save_path
            else:
                logger.error(f"[JIMENG-IMG] Download failed: HTTP {dl_resp.status_code}")
                return ""

    except Exception as e:
        logger.error(f"[JIMENG-IMG] Image generation error: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return ""
