"""
视频下载 & 标准化服务。
支持：直链下载（电商平台CDN）、yt-dlp（抖音/快手等短视频平台）。
"""
import os
import uuid
import json
import asyncio
import logging
import subprocess
from typing import Optional

import httpx

from app.config import get_settings

logger = logging.getLogger("video_downloader")
settings = get_settings()

# 支持的视频文件扩展名
VIDEO_EXTS = {".mp4", ".mov", ".avi", ".mkv", ".webm", ".flv", ".m4v", ".ts"}

# 最大视频大小 100MB
MAX_VIDEO_SIZE = 100 * 1024 * 1024
# 最大时长 120秒
MAX_DURATION = 120


def _is_direct_video_url(url: str) -> bool:
    """判断是否是可直接下载的视频CDN链接。"""
    from urllib.parse import urlparse, parse_qs
    parsed = urlparse(url)
    path_lower = parsed.path.lower()
    # 电商平台CDN视频一般是 .mp4 直链
    return any(path_lower.endswith(ext) for ext in VIDEO_EXTS)


def _is_platform_url(url: str) -> bool:
    """判断是否是需要 yt-dlp 解析的平台链接。"""
    platforms = [
        "douyin.com", "iesdouyin.com",
        "kuaishou.com", "gifshow.com",
        "xiaohongshu.com", "xhslink.com",
        "tiktok.com",
        "bilibili.com", "b23.tv",
    ]
    url_lower = url.lower()
    return any(p in url_lower for p in platforms)


def get_video_metadata(video_path: str) -> dict:
    """用 ffprobe 获取视频元信息。"""
    try:
        cmd = [
            "ffprobe", "-v", "quiet",
            "-print_format", "json",
            "-show_format", "-show_streams",
            video_path,
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.returncode != 0:
            logger.error(f"[DOWNLOADER] ffprobe failed: {result.stderr[:200]}")
            return {}

        info = json.loads(result.stdout)
        fmt = info.get("format", {})
        duration = float(fmt.get("duration", 0))

        # 找视频流
        width, height, fps = 0, 0, 24
        for stream in info.get("streams", []):
            if stream.get("codec_type") == "video":
                width = int(stream.get("width", 0))
                height = int(stream.get("height", 0))
                # 解析帧率 (e.g. "30/1" or "29.97")
                r_frame = stream.get("r_frame_rate", "24/1")
                if "/" in str(r_frame):
                    parts = str(r_frame).split("/")
                    fps = round(int(parts[0]) / max(int(parts[1]), 1), 2)
                else:
                    fps = float(r_frame)
                break

        return {
            "duration": round(duration, 2),
            "width": width,
            "height": height,
            "fps": fps,
            "size": int(fmt.get("size", 0)),
        }
    except Exception as e:
        logger.error(f"[DOWNLOADER] get_video_metadata error: {e}")
        return {}


def normalize_video(input_path: str, output_path: str) -> bool:
    """FFmpeg 转码为 H.264 MP4, max 1080p, 24fps。"""
    try:
        cmd = [
            "ffmpeg", "-y", "-i", input_path,
            "-c:v", "libx264", "-preset", "fast", "-crf", "23",
            "-vf", "scale='min(1080,iw)':'min(1920,ih)':force_original_aspect_ratio=decrease",
            "-r", "24",
            "-c:a", "aac", "-b:a", "128k",
            "-movflags", "+faststart",
            output_path,
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        if result.returncode == 0 and os.path.exists(output_path):
            logger.info(f"[DOWNLOADER] Normalized: {output_path}")
            return True
        logger.error(f"[DOWNLOADER] normalize failed: {result.stderr[:300]}")
        return False
    except Exception as e:
        logger.error(f"[DOWNLOADER] normalize error: {e}")
        return False


async def validate_video_url(url: str) -> dict:
    """
    快速验证URL可用性，返回元信息（不下载完整视频）。
    返回: {valid, platform, error?}
    """
    if not url or not url.startswith("http"):
        return {"valid": False, "error": "无效的URL"}

    if _is_platform_url(url):
        return {"valid": True, "platform": "short_video", "message": "短视频平台链接，将通过解析器下载"}

    if _is_direct_video_url(url):
        # HEAD 请求验证
        try:
            async with httpx.AsyncClient(timeout=10, follow_redirects=True) as client:
                resp = await client.head(url)
                if resp.status_code < 400:
                    size = int(resp.headers.get("content-length", 0))
                    if size > MAX_VIDEO_SIZE:
                        return {"valid": False, "error": f"视频文件太大（{size // 1024 // 1024}MB），最大支持100MB"}
                    return {"valid": True, "platform": "direct", "size": size}
                return {"valid": False, "error": f"URL不可访问（{resp.status_code}）"}
        except Exception as e:
            return {"valid": False, "error": f"URL验证失败: {str(e)[:100]}"}

    # 可能是电商平台页面链接，尝试 yt-dlp 探测
    return {"valid": True, "platform": "unknown", "message": "将尝试解析视频地址"}


async def download_video(url: str, save_dir: str) -> tuple[Optional[str], dict]:
    """
    下载视频并标准化为 H.264 MP4。
    返回: (本地路径, metadata) 或 (None, {error: ...})
    """
    os.makedirs(save_dir, exist_ok=True)
    raw_path = os.path.join(save_dir, f"raw_{uuid.uuid4().hex[:8]}.mp4")
    final_path = os.path.join(save_dir, "video.mp4")

    try:
        if _is_direct_video_url(url):
            # 直接 HTTP 下载
            logger.info(f"[DOWNLOADER] Direct download: {url[:100]}")
            await _download_http(url, raw_path)

        elif _is_platform_url(url):
            # yt-dlp 下载
            logger.info(f"[DOWNLOADER] yt-dlp download: {url[:100]}")
            success = await _download_ytdlp(url, raw_path)
            if not success:
                return None, {"error": "短视频平台链接解析失败，请尝试复制视频直链"}

        else:
            # 先尝试直接下载，失败再尝试 yt-dlp
            logger.info(f"[DOWNLOADER] Trying direct download first: {url[:100]}")
            try:
                await _download_http(url, raw_path)
            except Exception:
                logger.info(f"[DOWNLOADER] Direct download failed, trying yt-dlp")
                success = await _download_ytdlp(url, raw_path)
                if not success:
                    return None, {"error": "视频下载失败，请检查链接或尝试上传本地文件"}

        if not os.path.exists(raw_path) or os.path.getsize(raw_path) < 1024:
            return None, {"error": "下载的文件无效"}

        if os.path.getsize(raw_path) > MAX_VIDEO_SIZE:
            os.remove(raw_path)
            return None, {"error": "视频文件太大，最大支持100MB"}

        # 获取元信息
        meta = get_video_metadata(raw_path)
        if meta.get("duration", 0) > MAX_DURATION:
            os.remove(raw_path)
            return None, {"error": f"视频时长{meta['duration']:.0f}秒，最大支持{MAX_DURATION}秒"}

        # 标准化转码
        if normalize_video(raw_path, final_path):
            # 清理原始文件
            if raw_path != final_path and os.path.exists(raw_path):
                os.remove(raw_path)
            meta = get_video_metadata(final_path)
            logger.info(f"[DOWNLOADER] Done: {final_path}, duration={meta.get('duration')}s")
            return final_path, meta
        else:
            # 转码失败，直接用原始文件
            os.rename(raw_path, final_path)
            return final_path, meta

    except Exception as e:
        logger.error(f"[DOWNLOADER] download_video error: {e}")
        # 清理
        for p in [raw_path, final_path]:
            if os.path.exists(p):
                os.remove(p)
        return None, {"error": f"视频下载失败: {str(e)[:100]}"}


async def _download_http(url: str, save_path: str):
    """HTTP 直接下载视频文件。"""
    async with httpx.AsyncClient(timeout=60, follow_redirects=True) as client:
        async with client.stream("GET", url) as resp:
            resp.raise_for_status()
            total = 0
            with open(save_path, "wb") as f:
                async for chunk in resp.aiter_bytes(chunk_size=65536):
                    f.write(chunk)
                    total += len(chunk)
                    if total > MAX_VIDEO_SIZE:
                        raise ValueError("视频文件超过100MB限制")
    logger.info(f"[DOWNLOADER] HTTP download complete: {total} bytes")


async def _download_ytdlp(url: str, save_path: str) -> bool:
    """用 yt-dlp 下载短视频平台的视频。"""
    try:
        cmd = [
            "yt-dlp",
            "--no-playlist",
            "-f", "best[ext=mp4]/best",
            "--max-filesize", "100M",
            "-o", save_path,
            "--no-check-certificates",
            "--socket-timeout", "30",
            url,
        ]
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=120)
        if proc.returncode == 0 and os.path.exists(save_path):
            logger.info(f"[DOWNLOADER] yt-dlp success: {save_path}")
            return True
        logger.error(f"[DOWNLOADER] yt-dlp failed: {stderr.decode()[:300]}")
        return False
    except asyncio.TimeoutError:
        logger.error("[DOWNLOADER] yt-dlp timeout")
        return False
    except FileNotFoundError:
        logger.error("[DOWNLOADER] yt-dlp not installed")
        return False
    except Exception as e:
        logger.error(f"[DOWNLOADER] yt-dlp error: {e}")
        return False


async def save_uploaded_video(file_data: bytes, filename: str, save_dir: str) -> tuple[Optional[str], dict]:
    """
    保存用户上传的视频文件并标准化。
    返回: (本地路径, metadata) 或 (None, {error: ...})
    """
    os.makedirs(save_dir, exist_ok=True)
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "mp4"
    raw_path = os.path.join(save_dir, f"raw_upload.{ext}")
    final_path = os.path.join(save_dir, "video.mp4")

    with open(raw_path, "wb") as f:
        f.write(file_data)

    if len(file_data) > MAX_VIDEO_SIZE:
        os.remove(raw_path)
        return None, {"error": "视频文件太大，最大支持100MB"}

    meta = get_video_metadata(raw_path)
    if meta.get("duration", 0) > MAX_DURATION:
        os.remove(raw_path)
        return None, {"error": f"视频时长{meta['duration']:.0f}秒，最大支持{MAX_DURATION}秒"}

    if normalize_video(raw_path, final_path):
        if raw_path != final_path and os.path.exists(raw_path):
            os.remove(raw_path)
        meta = get_video_metadata(final_path)
        return final_path, meta
    else:
        os.rename(raw_path, final_path)
        return final_path, meta
