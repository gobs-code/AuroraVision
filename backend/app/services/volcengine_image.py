"""
火山引擎即梦 (Jimeng) 图生图服务。
API: CVSync2AsyncSubmitTask / CVSync2AsyncGetResult
Model: jimeng_t2i_v40 (图片生成 v4.0)

直接把原图+prompt丢给模型，模型直接生成完整新图。
"""

import os
import io
import base64
import hashlib
import hmac
import json
import asyncio
import logging
from datetime import datetime, timezone
from typing import Optional
from urllib.parse import quote

import httpx
from PIL import Image

from app.config import get_settings

logger = logging.getLogger("volcengine_image")

# ── 火山引擎 V4 签名常量 ──
VOLCENGINE_HOST = "visual.volcengineapi.com"
VOLCENGINE_REGION = "cn-north-1"
VOLCENGINE_SERVICE = "cv"
API_VERSION = "2022-08-31"
# 图生图用 jimeng_i2i_v30（不是 jimeng_t2i_v40 文生图）
REQ_KEY = "jimeng_i2i_v30"


# ═══════════════════════════════════════════
# 火山引擎 V4 签名（与 volcengine_video.py 相同）
# ═══════════════════════════════════════════

def _hmac_sha256(key: bytes, msg: str) -> bytes:
    return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()


def _sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _get_signing_key(secret_key: str, date_stamp: str, region: str, service: str) -> bytes:
    k_date = _hmac_sha256(secret_key.encode("utf-8"), date_stamp)
    k_region = _hmac_sha256(k_date, region)
    k_service = _hmac_sha256(k_region, service)
    k_signing = _hmac_sha256(k_service, "request")
    return k_signing


def _sign_request(
    access_key: str,
    secret_key: str,
    method: str,
    action: str,
    body: bytes,
    content_type: str = "application/json",
) -> dict[str, str]:
    """生成火山引擎 V4 签名 Headers。"""
    now = datetime.now(timezone.utc)
    date_stamp = now.strftime("%Y%m%d")
    amz_date = now.strftime("%Y%m%dT%H%M%SZ")

    canonical_uri = "/"
    query_params = {
        "Action": action,
        "Version": API_VERSION,
    }
    canonical_querystring = "&".join(
        f"{quote(k, safe='')}={quote(v, safe='')}"
        for k, v in sorted(query_params.items())
    )

    payload_hash = _sha256_hex(body)
    canonical_headers = (
        f"content-type:{content_type}\n"
        f"host:{VOLCENGINE_HOST}\n"
        f"x-content-sha256:{payload_hash}\n"
        f"x-date:{amz_date}\n"
    )
    signed_headers = "content-type;host;x-content-sha256;x-date"

    canonical_request = (
        f"{method}\n"
        f"{canonical_uri}\n"
        f"{canonical_querystring}\n"
        f"{canonical_headers}\n"
        f"{signed_headers}\n"
        f"{payload_hash}"
    )

    credential_scope = f"{date_stamp}/{VOLCENGINE_REGION}/{VOLCENGINE_SERVICE}/request"
    string_to_sign = (
        f"HMAC-SHA256\n"
        f"{amz_date}\n"
        f"{credential_scope}\n"
        f"{_sha256_hex(canonical_request.encode('utf-8'))}"
    )

    signing_key = _get_signing_key(secret_key, date_stamp, VOLCENGINE_REGION, VOLCENGINE_SERVICE)
    signature = hmac.new(signing_key, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()

    authorization = (
        f"HMAC-SHA256 "
        f"Credential={access_key}/{credential_scope}, "
        f"SignedHeaders={signed_headers}, "
        f"Signature={signature}"
    )

    return {
        "Content-Type": content_type,
        "Host": VOLCENGINE_HOST,
        "X-Date": amz_date,
        "X-Content-Sha256": payload_hash,
        "Authorization": authorization,
    }


# ═══════════════════════════════════════════
# API 调用
# ═══════════════════════════════════════════

async def _call_volcengine_api(action: str, body: dict) -> dict:
    """调用火山引擎 CV API，返回 JSON 响应。"""
    settings = get_settings()
    ak = settings.VOLCENGINE_ACCESS_KEY_ID
    sk = settings.VOLCENGINE_SECRET_ACCESS_KEY

    if not ak or not sk:
        raise ValueError("VOLCENGINE_ACCESS_KEY_ID / VOLCENGINE_SECRET_ACCESS_KEY 未配置")

    body_bytes = json.dumps(body).encode("utf-8")
    headers = _sign_request(ak, sk, "POST", action, body_bytes)

    url = f"https://{VOLCENGINE_HOST}/?Action={action}&Version={API_VERSION}"

    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(url, content=body_bytes, headers=headers)
        resp.raise_for_status()
        return resp.json()


def _prepare_image_base64(image_path: str, max_size_mb: float = 4.5) -> str:
    """读取本地图片，压缩到合理大小，返回 base64 字符串。"""
    local_path = image_path
    if local_path.startswith("file://"):
        local_path = local_path[7:]

    if not os.path.exists(local_path):
        raise FileNotFoundError(f"图片不存在: {local_path}")

    with Image.open(local_path) as img:
        if img.mode in ("RGBA", "P", "LA"):
            img = img.convert("RGB")

        # 限制最大边 4096
        w, h = img.size
        max_dim = max(w, h)
        if max_dim > 4096:
            scale = 4096 / max_dim
            img = img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)

        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=92)
        img_bytes = buf.getvalue()

    # 检查大小
    max_bytes = int(max_size_mb * 1024 * 1024)
    if len(img_bytes) > max_bytes:
        buf = io.BytesIO()
        with Image.open(io.BytesIO(img_bytes)) as img2:
            img2.save(buf, format="JPEG", quality=70)
        img_bytes = buf.getvalue()

    return base64.b64encode(img_bytes).decode("utf-8")


async def submit_image_task(
    image_path: str,
    prompt: str,
    seed: int = -1,
    scale: float = 0.5,
    width: int = 1024,
    height: int = 1024,
) -> str:
    """
    提交图生图任务。

    Args:
        image_path: 本地图片路径
        prompt: 场景描述 prompt
        seed: 随机种子，-1 为随机
        scale: prompt 权重 (0-1)，越大越偏向 prompt 描述
        width: 输出图片宽度
        height: 输出图片高度

    Returns:
        task_id: 火山引擎任务 ID
    """
    img_b64 = _prepare_image_base64(image_path)

    logger.info(
        f"[JIMENG-IMG] Submitting i2i task: prompt={prompt[:80]}..., "
        f"size={width}x{height}, scale={scale}"
    )

    body = {
        "req_key": REQ_KEY,
        "binary_data_base64": [img_b64],
        "prompt": prompt,
        "seed": seed,
        "scale": scale,
        "width": width,
        "height": height,
        "return_url": True,
        "logo_info": {
            "add_logo": False,
            "position": 0,
            "language": 0,
            "opacity": 0,
        },
    }

    result = await _call_volcengine_api("CVSync2AsyncSubmitTask", body)

    code = result.get("code", -1)
    if code != 10000:
        msg = result.get("message", "Unknown error")
        raise RuntimeError(f"即梦提交图生图任务失败: code={code}, message={msg}")

    task_id = result["data"]["task_id"]
    logger.info(f"[JIMENG-IMG] Task submitted: {task_id}")
    return task_id


async def query_image_task(task_id: str) -> dict:
    """
    查询图生图任务状态。

    Returns:
        {
            "status": "done" | "generating" | "not_found" | ...,
            "image_urls": list[str] (仅 done 时有效),
            "binary_data_base64": list[str] (回退: 若无 URL 则返回 base64),
            "code": int,
            "message": str,
        }
    """
    body = {
        "req_key": REQ_KEY,
        "task_id": task_id,
    }

    result = await _call_volcengine_api("CVSync2AsyncGetResult", body)
    logger.info(f"[JIMENG-IMG] Query {task_id} raw response code={result.get('code')}, "
                f"status={result.get('data', {}).get('status')}")

    code = result.get("code", -1)
    data = result.get("data") or {}

    # status 可能是数字: 1=处理中, 2=完成; 也可能是字符串
    raw_status = data.get("status", "unknown")
    STATUS_MAP = {
        1: "generating",
        2: "done",
        "done": "done",
        "in_queue": "in_queue",
        "generating": "generating",
        "not_found": "not_found",
        "expired": "expired",
    }
    status = STATUS_MAP.get(raw_status, str(raw_status))

    # 从 resp_data 中提取图片 URL
    image_urls = []
    binary_data = []
    resp_data = data.get("resp_data", {})
    if isinstance(resp_data, str):
        try:
            resp_data = json.loads(resp_data)
        except (json.JSONDecodeError, TypeError):
            resp_data = {}

    # 优先取 image_urls
    if resp_data.get("image_urls"):
        image_urls = resp_data["image_urls"]
    elif data.get("image_urls"):
        image_urls = data["image_urls"]

    # 回退: binary_data_base64
    if not image_urls:
        if resp_data.get("binary_data_base64"):
            binary_data = resp_data["binary_data_base64"]
        elif data.get("binary_data_base64"):
            binary_data = data["binary_data_base64"]

    logger.info(f"[JIMENG-IMG] Query {task_id}: status={status}, "
                f"urls={len(image_urls)}, b64={len(binary_data)}")

    return {
        "status": status,
        "image_urls": image_urls,
        "binary_data_base64": binary_data,
        "code": code,
        "message": result.get("message", ""),
    }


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
    完整的图生图流程：提交 → 轮询 → 下载 → 保存。

    Args:
        image_path: 本地产品图路径（原图，不需要抠图）
        prompt: 场景描述
        save_path: 保存路径
        scale: prompt 权重
        width/height: 输出尺寸
        max_wait: 最大等待秒数
        poll_interval: 轮询间隔秒数

    Returns:
        保存的图片路径，失败返回空字符串
    """
    try:
        # Step 1: 提交任务
        task_id = await submit_image_task(
            image_path=image_path,
            prompt=prompt,
            seed=seed,
            scale=scale,
            width=width,
            height=height,
        )

        # Step 2: 轮询等待
        elapsed = 0
        while elapsed < max_wait:
            await asyncio.sleep(poll_interval)
            elapsed += poll_interval

            result = await query_image_task(task_id)
            status = result["status"]

            if status == "done":
                if result["code"] != 10000:
                    logger.error(f"[JIMENG-IMG] Task {task_id} done but code={result['code']}: {result['message']}")
                    return ""

                os.makedirs(os.path.dirname(save_path), exist_ok=True)

                # 优先用 URL 下载
                image_urls = result.get("image_urls", [])
                if image_urls:
                    image_url = image_urls[0]
                    logger.info(f"[JIMENG-IMG] Task {task_id} done ({elapsed}s), downloading from URL...")
                    async with httpx.AsyncClient(timeout=60) as client:
                        dl_resp = await client.get(image_url)
                        if dl_resp.status_code == 200:
                            with open(save_path, "wb") as f:
                                f.write(dl_resp.content)
                            file_size = os.path.getsize(save_path)
                            logger.info(f"[JIMENG-IMG] ✅ Image saved: {save_path} ({file_size // 1024}KB)")
                            return save_path
                        else:
                            logger.error(f"[JIMENG-IMG] Download failed: HTTP {dl_resp.status_code}")

                # 回退: 用 base64 数据保存
                b64_list = result.get("binary_data_base64", [])
                if b64_list:
                    logger.info(f"[JIMENG-IMG] Task {task_id} done ({elapsed}s), saving from base64...")
                    img_bytes = base64.b64decode(b64_list[0])
                    with open(save_path, "wb") as f:
                        f.write(img_bytes)
                    file_size = os.path.getsize(save_path)
                    logger.info(f"[JIMENG-IMG] ✅ Image saved (b64): {save_path} ({file_size // 1024}KB)")
                    return save_path

                logger.error(f"[JIMENG-IMG] Task {task_id} done but no image data")
                return ""

            elif status in ("in_queue", "generating"):
                logger.info(f"[JIMENG-IMG] Task {task_id}: {status} ({elapsed}s)")
                continue

            elif status == "not_found":
                logger.error(f"[JIMENG-IMG] Task {task_id}: not_found")
                return ""

            elif status == "expired":
                logger.error(f"[JIMENG-IMG] Task {task_id}: expired")
                return ""

            else:
                logger.warning(f"[JIMENG-IMG] Task {task_id}: unknown status={status}")
                continue

        logger.error(f"[JIMENG-IMG] Task {task_id} timed out after {max_wait}s")
        return ""

    except Exception as e:
        logger.error(f"[JIMENG-IMG] Image generation error: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return ""
