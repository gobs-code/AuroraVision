"""
火山引擎即梦 (Jimeng) 视频生成服务。
API: CVSync2AsyncSubmitTask / CVSync2AsyncGetResult
Model: jimeng_ti2v_v30_pro (图生视频 v3.0 Pro)

替换所有旧的视频生成提供商（DashScope Wan I2V、Google Veo 等）。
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

logger = logging.getLogger("volcengine_video")

# ── 火山引擎 V4 签名常量 ──
VOLCENGINE_HOST = "visual.volcengineapi.com"
VOLCENGINE_REGION = "cn-north-1"
VOLCENGINE_SERVICE = "cv"
API_VERSION = "2022-08-31"
REQ_KEY = "jimeng_ti2v_v30_pro"


# ═══════════════════════════════════════════
# 火山引擎 V4 签名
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
    """
    生成火山引擎 V4 签名 Headers。
    参考: https://www.volcengine.com/docs/6348/69828
    """
    now = datetime.now(timezone.utc)
    date_stamp = now.strftime("%Y%m%d")
    amz_date = now.strftime("%Y%m%dT%H%M%SZ")

    # Canonical URI
    canonical_uri = "/"

    # Canonical Query String
    query_params = {
        "Action": action,
        "Version": API_VERSION,
    }
    canonical_querystring = "&".join(
        f"{quote(k, safe='')}={quote(v, safe='')}"
        for k, v in sorted(query_params.items())
    )

    # Canonical Headers
    payload_hash = _sha256_hex(body)
    canonical_headers = (
        f"content-type:{content_type}\n"
        f"host:{VOLCENGINE_HOST}\n"
        f"x-content-sha256:{payload_hash}\n"
        f"x-date:{amz_date}\n"
    )
    signed_headers = "content-type;host;x-content-sha256;x-date"

    # Canonical Request
    canonical_request = (
        f"{method}\n"
        f"{canonical_uri}\n"
        f"{canonical_querystring}\n"
        f"{canonical_headers}\n"
        f"{signed_headers}\n"
        f"{payload_hash}"
    )

    # String to Sign
    credential_scope = f"{date_stamp}/{VOLCENGINE_REGION}/{VOLCENGINE_SERVICE}/request"
    string_to_sign = (
        f"HMAC-SHA256\n"
        f"{amz_date}\n"
        f"{credential_scope}\n"
        f"{_sha256_hex(canonical_request.encode('utf-8'))}"
    )

    # Signature
    signing_key = _get_signing_key(secret_key, date_stamp, VOLCENGINE_REGION, VOLCENGINE_SERVICE)
    signature = hmac.new(signing_key, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()

    # Authorization Header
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


async def submit_video_task(
    image_path: str,
    prompt: str,
    frames: int = 121,
    aspect_ratio: str = "9:16",
    seed: int = -1,
) -> str:
    """
    提交图生视频任务。

    Args:
        image_path: 本地图片路径
        prompt: 视频生成提示词
        frames: 帧数 121(5s) 或 241(10s)
        aspect_ratio: 宽高比
        seed: 随机种子，-1 为随机

    Returns:
        task_id: 火山引擎任务 ID
    """
    # 读取并编码图片
    local_path = image_path
    if local_path.startswith("file://"):
        local_path = local_path[7:]

    if not os.path.exists(local_path):
        raise FileNotFoundError(f"图片不存在: {local_path}")

    # 压缩图片到合理大小（API 限制 4.7MB，最大 4096x4096，短边>=320）
    with Image.open(local_path) as img:
        if img.mode in ("RGBA", "P", "LA"):
            img = img.convert("RGB")

        # 确保短边 >= 320
        w, h = img.size
        min_dim = min(w, h)
        if min_dim < 320:
            scale = 320 / min_dim
            img = img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)

        # 限制最大边 4096
        w, h = img.size
        max_dim = max(w, h)
        if max_dim > 4096:
            scale = 4096 / max_dim
            img = img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)

        # 确保长短边比例 <= 3
        w, h = img.size
        ratio = max(w, h) / min(w, h)
        if ratio > 3:
            # 居中裁剪到比例 3:1
            if w > h:
                new_w = h * 3
                left = (w - new_w) // 2
                img = img.crop((left, 0, left + new_w, h))
            else:
                new_h = w * 3
                top = (h - new_h) // 2
                img = img.crop((0, top, w, top + new_h))

        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=90)
        img_bytes = buf.getvalue()

    # 检查大小（限制 4.7MB）
    if len(img_bytes) > 4.7 * 1024 * 1024:
        # 降低质量重试
        buf = io.BytesIO()
        with Image.open(io.BytesIO(img_bytes)) as img2:
            img2.save(buf, format="JPEG", quality=70)
        img_bytes = buf.getvalue()

    img_b64 = base64.b64encode(img_bytes).decode("utf-8")

    logger.info(
        f"[JIMENG] Submitting video task: image={len(img_bytes)//1024}KB, "
        f"frames={frames}, aspect_ratio={aspect_ratio}, prompt={prompt[:80]}..."
    )

    body = {
        "req_key": REQ_KEY,
        "binary_data_base64": [img_b64],
        "prompt": prompt,
        "seed": seed,
        "frames": frames,
        "aspect_ratio": aspect_ratio,
    }

    result = await _call_volcengine_api("CVSync2AsyncSubmitTask", body)

    code = result.get("code", -1)
    if code != 10000:
        msg = result.get("message", "Unknown error")
        raise RuntimeError(f"即梦提交任务失败: code={code}, message={msg}")

    task_id = result["data"]["task_id"]
    logger.info(f"[JIMENG] Task submitted: {task_id}")
    return task_id


async def query_video_task(task_id: str) -> dict:
    """
    查询视频生成任务状态。

    Returns:
        {
            "status": "in_queue" | "generating" | "done" | "not_found" | "expired",
            "video_url": str (仅 done 时有效，有效期 1 小时),
            "code": int,
            "message": str,
        }
    """
    body = {
        "req_key": REQ_KEY,
        "task_id": task_id,
    }

    result = await _call_volcengine_api("CVSync2AsyncGetResult", body)

    code = result.get("code", -1)
    data = result.get("data") or {}

    return {
        "status": data.get("status", "unknown"),
        "video_url": data.get("video_url", ""),
        "code": code,
        "message": result.get("message", ""),
    }


async def generate_video_jimeng(
    image_path: str,
    prompt: str,
    save_path: str,
    frames: int = 121,
    aspect_ratio: str = "9:16",
    seed: int = -1,
    max_wait: int = 300,
    poll_interval: int = 5,
) -> str:
    """
    完整的图生视频流程：提交 → 轮询 → 下载 → 保存。

    Args:
        image_path: 本地图片路径
        prompt: 视频提示词
        save_path: 视频保存路径
        frames: 121(5s) 或 241(10s)
        aspect_ratio: 宽高比
        seed: 随机种子
        max_wait: 最大等待时间（秒）
        poll_interval: 轮询间隔（秒）

    Returns:
        保存的视频文件路径，失败返回空字符串
    """
    try:
        # Step 1: 提交任务
        task_id = await submit_video_task(
            image_path=image_path,
            prompt=prompt,
            frames=frames,
            aspect_ratio=aspect_ratio,
            seed=seed,
        )

        # Step 2: 轮询等待
        elapsed = 0
        while elapsed < max_wait:
            await asyncio.sleep(poll_interval)
            elapsed += poll_interval

            result = await query_video_task(task_id)
            status = result["status"]

            if status == "done":
                if result["code"] != 10000:
                    logger.error(f"[JIMENG] Task {task_id} done but code={result['code']}: {result['message']}")
                    return ""

                video_url = result["video_url"]
                if not video_url:
                    logger.error(f"[JIMENG] Task {task_id} done but no video_url")
                    return ""

                # Step 3: 下载视频
                logger.info(f"[JIMENG] Task {task_id} done ({elapsed}s), downloading: {video_url[:100]}...")
                async with httpx.AsyncClient(timeout=120) as client:
                    dl_resp = await client.get(video_url)
                    if dl_resp.status_code == 200:
                        with open(save_path, "wb") as f:
                            f.write(dl_resp.content)
                        file_size = os.path.getsize(save_path)
                        logger.info(f"[JIMENG] ✅ Video saved: {save_path} ({file_size // 1024}KB)")
                        return save_path
                    else:
                        logger.error(f"[JIMENG] Download failed: HTTP {dl_resp.status_code}")
                        return ""

            elif status in ("in_queue", "generating"):
                logger.info(f"[JIMENG] Task {task_id}: {status} ({elapsed}s elapsed)")
                continue

            elif status == "not_found":
                logger.error(f"[JIMENG] Task {task_id}: not_found")
                return ""

            elif status == "expired":
                logger.error(f"[JIMENG] Task {task_id}: expired")
                return ""

            else:
                logger.warning(f"[JIMENG] Task {task_id}: unknown status={status}")
                continue

        logger.error(f"[JIMENG] Task {task_id} timed out after {max_wait}s")
        return ""

    except Exception as e:
        logger.error(f"[JIMENG] Video generation error: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return ""
