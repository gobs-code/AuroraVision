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

import re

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


def extract_url_from_share_text(text: str) -> str:
    """
    从短视频平台分享文本中提取真实 URL。

    常见分享文本格式：
    - 抖音: "4.89 N@W.ZZ nqr:/ 08/05 【抖音商城】https://v.douyin.com/xxxx/"
    - 快手: "5.32 复制此链接... https://v.kuaishou.com/xxxx"
    - 小红书: "67 发布了一条... http://xhslink.com/xxxx"
    - 直接URL: "https://www.douyin.com/video/1234567"
    """
    if not text:
        return ""

    text = text.strip()

    # 如果本身就是一个干净的URL，直接返回
    if text.startswith("http://") or text.startswith("https://"):
        # 可能URL后面有空格+其他文字，取第一个URL
        match = re.match(r'(https?://\S+)', text)
        return match.group(1).rstrip('/') if match else text

    # 从分享文本中提取URL（支持各种平台的分享格式）
    url_pattern = r'(https?://[^\s\u4e00-\u9fff\u3000-\u303f\uff00-\uffef]+)'
    urls = re.findall(url_pattern, text)

    if not urls:
        # 尝试更宽松的匹配
        url_pattern_loose = r'(https?://\S+)'
        urls = re.findall(url_pattern_loose, text)

    if urls:
        # 优先返回短视频平台的链接
        platform_keywords = [
            "douyin.com", "iesdouyin.com", "v.douyin",
            "kuaishou.com", "gifshow.com", "v.kuaishou",
            "xiaohongshu.com", "xhslink.com",
            "channels.weixin.qq.com", "finder.video", "weixin.qq.com",
            "tiktok.com",
            "bilibili.com", "b23.tv",
        ]
        for url in urls:
            url_clean = url.rstrip('/')
            if any(kw in url_clean.lower() for kw in platform_keywords):
                logger.info(f"[DOWNLOADER] Extracted platform URL from share text: {url_clean}")
                return url_clean

        # 没找到平台链接，返回第一个URL
        url_clean = urls[0].rstrip('/')
        logger.info(f"[DOWNLOADER] Extracted URL from share text: {url_clean}")
        return url_clean

    # 没有找到URL
    logger.warning(f"[DOWNLOADER] No URL found in text: {text[:100]}")
    return ""


def _is_direct_video_url(url: str) -> bool:
    """判断是否是可直接下载的视频CDN链接。"""
    from urllib.parse import urlparse, parse_qs
    parsed = urlparse(url)
    path_lower = parsed.path.lower()
    # 电商平台CDN视频一般是 .mp4 直链
    return any(path_lower.endswith(ext) for ext in VIDEO_EXTS)


def _is_platform_url(url: str) -> bool:
    """判断是否是需要解析的短视频平台链接。"""
    platforms = [
        # 抖音 & 抖音电商
        "douyin.com", "iesdouyin.com", "v.douyin", "jinritemai.com",
        # 快手
        "kuaishou.com", "gifshow.com", "v.kuaishou",
        # 小红书
        "xiaohongshu.com", "xhslink.com",
        # 微信视频号
        "channels.weixin.qq.com", "finder.video.qq.com",
        "weixin.qq.com/sph",
        # TikTok
        "tiktok.com",
        # B站
        "bilibili.com", "b23.tv",
    ]
    url_lower = url.lower()
    return any(p in url_lower for p in platforms)


def _detect_platform(url: str) -> str:
    """检测URL属于哪个平台，返回平台名称。"""
    url_lower = url.lower()
    if any(k in url_lower for k in ["douyin.com", "iesdouyin.com", "jinritemai.com"]):
        return "douyin"
    if any(k in url_lower for k in ["kuaishou.com", "gifshow.com"]):
        return "kuaishou"
    if any(k in url_lower for k in ["xiaohongshu.com", "xhslink.com"]):
        return "xiaohongshu"
    if any(k in url_lower for k in ["channels.weixin.qq.com", "finder.video", "weixin.qq.com/sph"]):
        return "wechat_channels"
    if "tiktok.com" in url_lower:
        return "tiktok"
    if any(k in url_lower for k in ["bilibili.com", "b23.tv"]):
        return "bilibili"
    return "unknown"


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
    支持分享文本，会自动提取URL。
    返回: {valid, platform, error?}
    """
    # 从分享文本中提取URL
    extracted = extract_url_from_share_text(url)
    if extracted:
        url = extracted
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
    支持直接URL和分享文本（会自动提取URL）。
    返回: (本地路径, metadata) 或 (None, {error: ...})
    """
    os.makedirs(save_dir, exist_ok=True)
    raw_path = os.path.join(save_dir, f"raw_{uuid.uuid4().hex[:8]}.mp4")
    final_path = os.path.join(save_dir, "video.mp4")

    # 从分享文本中提取真实URL
    extracted = extract_url_from_share_text(url)
    if extracted:
        logger.info(f"[DOWNLOADER] Using extracted URL: {extracted}")
        url = extracted
    else:
        return None, {"error": "无法从输入中提取视频链接，请粘贴完整的分享链接或视频直链"}

    try:
        if _is_direct_video_url(url):
            # 直接 HTTP 下载
            logger.info(f"[DOWNLOADER] Direct download: {url[:100]}")
            await _download_http(url, raw_path)

        elif _is_platform_url(url):
            # 短视频平台下载
            platform = _detect_platform(url)
            platform_names = {
                "douyin": "抖音", "kuaishou": "快手",
                "xiaohongshu": "小红书", "wechat_channels": "视频号",
                "tiktok": "TikTok", "bilibili": "B站",
            }
            pname = platform_names.get(platform, "短视频")
            logger.info(f"[DOWNLOADER] Platform download ({pname}): {url[:100]}")
            try:
                success = await _download_ytdlp(url, raw_path)
            except ValueError as ve:
                # 明确的用户提示错误（如电商商品链接）
                return None, {"error": str(ve)}
            if not success:
                return None, {"error": f"{pname}视频解析失败，请尝试在APP内复制视频直链或直接上传本地视频"}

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


async def _resolve_short_url(url: str) -> str:
    """
    通过 HTTP 重定向解析短链接，获取最终URL。
    例如 v.douyin.com/xxx → www.douyin.com/video/123
    """
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) "
                          "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1",
        }
        async with httpx.AsyncClient(
            timeout=15, follow_redirects=True, headers=headers
        ) as client:
            resp = await client.get(url)
            final_url = str(resp.url)
            if final_url != url:
                logger.info(f"[DOWNLOADER] Short URL resolved: {url} → {final_url}")
            return final_url
    except Exception as e:
        logger.warning(f"[DOWNLOADER] Short URL resolve failed: {e}")
        return url


def _is_ecommerce_product_url(url: str) -> bool:
    """
    检测URL是否是电商平台的商品页面链接（而非视频链接）。
    """
    ecommerce_domains = [
        "haohuo.jinritemai.com",   # 抖音商城（好货）
        "jinritemai.com",           # 抖音电商（今日特卖）
        "mall.jinritemai.com",      # 抖音商城
        "buyin.jinritemai.com",     # 抖音电商
        "ec.snssdk.com",            # 抖音电商旧域名
        "market.m.taobao.com",      # 淘宝商品
        "item.taobao.com",          # 淘宝商品
        "detail.tmall.com",         # 天猫商品
        "item.jd.com",              # 京东商品
        "mobile.yangkeduo.com",     # 拼多多商品
        "yangkeduo.com",            # 拼多多商品
    ]
    url_lower = url.lower()
    return any(domain in url_lower for domain in ecommerce_domains)


async def _extract_video_from_ecommerce_page(url: str, save_path: str) -> bool:
    """
    尝试从电商商品页面中提取商品展示视频并下载。
    电商商品页通常嵌有商品主图视频，可以直接提取。
    """
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
                          "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9",
        }
        async with httpx.AsyncClient(timeout=20, follow_redirects=True, headers=headers) as client:
            resp = await client.get(url)
            if resp.status_code != 200:
                logger.warning(f"[ECOMMERCE] Page fetch failed: HTTP {resp.status_code}")
                return False

            html = resp.text
            logger.info(f"[ECOMMERCE] Page fetched, length={len(html)}")

            # 电商商品页面中常见的视频URL模式
            video_patterns = [
                # 抖音商城 / 今日特卖商品视频
                r'"video_url":\s*"([^"]+)"',
                r'"videoUrl":\s*"([^"]+)"',
                r'"video_src":\s*"([^"]+)"',
                r'"videoSrc":\s*"([^"]+)"',
                r'"mainVideoUrl":\s*"([^"]+)"',
                r'"playUrl":\s*"([^"]+)"',
                r'"play_url":\s*"([^"]+)"',
                # HTML5 video 标签
                r'<video[^>]+src="(https?://[^"]+\.mp4[^"]*)"',
                r'<source[^>]+src="(https?://[^"]+\.mp4[^"]*)"',
                # og:video meta
                r'<meta[^>]+property="og:video"[^>]+content="([^"]+)"',
                r'<meta[^>]+content="([^"]+)"[^>]+property="og:video"',
                # 通用视频CDN链接
                r'"(https?://[^"]*(?:vod|video|cdn)[^"]*\.mp4[^"]*)"',
                # 抖音电商视频CDN
                r'"(https?://v[^"]*douyinvod[^"]*)"',
                r'"(https?://[^"]*tosv[^"]*\.com/[^"]*)"',
            ]

            for pattern in video_patterns:
                match = re.search(pattern, html)
                if match:
                    video_url = match.group(1)
                    video_url = video_url.replace("\\u002F", "/").replace("\\/", "/")
                    if video_url.startswith("//"):
                        video_url = "https:" + video_url

                    # 确保是视频URL
                    if not any(kw in video_url.lower() for kw in [".mp4", "video", "vod", "play"]):
                        continue

                    logger.info(f"[ECOMMERCE] Found video URL: {video_url[:120]}")
                    try:
                        await _download_http(video_url, save_path)
                        if os.path.exists(save_path) and os.path.getsize(save_path) > 1024:
                            logger.info(f"[ECOMMERCE] Video download success from product page")
                            return True
                    except Exception as de:
                        logger.warning(f"[ECOMMERCE] Video download failed: {de}")
                        continue

        logger.warning("[ECOMMERCE] No video found in product page")
        return False
    except Exception as e:
        logger.error(f"[ECOMMERCE] Extract error: {e}")
        return False


async def _download_douyin_api(url: str, save_path: str) -> bool:
    """
    抖音专用下载：通过 API 接口获取无水印视频。
    流程: 短链 → 解析video_id → 调用API → 下载视频
    """
    try:
        # Step 1: 解析短链获取完整URL
        resolved_url = await _resolve_short_url(url)
        logger.info(f"[DOUYIN] Resolved URL: {resolved_url}")

        # Step 1.5: 检测是否跳转到了电商商品页面
        if _is_ecommerce_product_url(resolved_url):
            logger.info(f"[DOUYIN] Detected e-commerce product page, trying to extract video: {resolved_url}")
            # 尝试从商品页面提取视频
            success = await _extract_video_from_ecommerce_page(resolved_url, save_path)
            if success:
                return True
            # 提取失败，抛出明确的错误提示
            logger.warning(f"[DOUYIN] No video found in product page: {resolved_url}")
            raise ValueError(
                "这是一个商品链接，页面中未找到可用视频。"
                "请在抖音APP中找到商品的短视频，点击分享按钮复制视频链接后重试"
            )

        # Step 2: 提取 video_id
        video_id = None
        # 匹配 /video/7xxxx 或 /note/7xxxx 或 aweme_id=xxx
        id_patterns = [
            r'/video/(\d+)',
            r'/note/(\d+)',
            r'aweme_id=(\d+)',
            r'/(\d{15,})',  # 15位以上数字
        ]
        for pat in id_patterns:
            m = re.search(pat, resolved_url)
            if m:
                video_id = m.group(1)
                break

        if not video_id:
            logger.warning(f"[DOUYIN] Cannot extract video_id from: {resolved_url}")
            return False

        logger.info(f"[DOUYIN] video_id: {video_id}")

        # Step 3: 调用抖音 API 获取视频信息
        api_headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                          "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Referer": "https://www.douyin.com/",
            "Accept": "application/json, text/plain, */*",
        }

        video_url = None

        # 方法A: iesdouyin API（旧接口，部分仍可用）
        api_url = f"https://www.iesdouyin.com/web/api/v2/aweme/iteminfo/?item_ids={video_id}"
        async with httpx.AsyncClient(timeout=15, follow_redirects=True, headers=api_headers) as client:
            try:
                resp = await client.get(api_url)
                if resp.status_code == 200:
                    data = resp.json()
                    items = data.get("item_list", [])
                    if items:
                        video_info = items[0].get("video", {})
                        play_addr = video_info.get("play_addr", {})
                        url_list = play_addr.get("url_list", [])
                        if url_list:
                            video_url = url_list[0].replace("playwm", "play")
                            logger.info(f"[DOUYIN] API-A got video URL")
            except Exception as e:
                logger.warning(f"[DOUYIN] API-A failed: {e}")

        # 方法B: 从页面SSR数据中提取
        if not video_url:
            try:
                mobile_headers = {
                    "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
                                  "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                    "Accept-Language": "zh-CN,zh;q=0.9",
                    "Cookie": "msToken=abcdefg",
                }
                async with httpx.AsyncClient(timeout=20, follow_redirects=True, headers=mobile_headers) as client:
                    resp = await client.get(resolved_url)
                    html = resp.text

                    # 从 SSR 数据中提取
                    ssr_patterns = [
                        r'"playApi":\s*"([^"]+)"',
                        r'"playAddr":\s*\[\{"src":\s*"([^"]+)"',
                        r'"play_addr".*?"url_list":\s*\["([^"]+)"',
                        r'"download_addr".*?"url_list":\s*\["([^"]+)"',
                        r'"bit_rate".*?"play_addr".*?"url_list":\s*\["([^"]+)"',
                        r'src="(https://v[^"]*douyinvod[^"]*)"',
                        r'src="(https://[^"]*\.mp4[^"]*)"',
                    ]
                    for pat in ssr_patterns:
                        m = re.search(pat, html)
                        if m:
                            candidate = m.group(1)
                            candidate = candidate.replace("\\u002F", "/").replace("\\/", "/")
                            if candidate.startswith("//"):
                                candidate = "https:" + candidate
                            if "mp4" in candidate or "video" in candidate or "douyinvod" in candidate:
                                video_url = candidate
                                logger.info(f"[DOUYIN] SSR extract got video URL")
                                break
            except Exception as e:
                logger.warning(f"[DOUYIN] SSR extract failed: {e}")

        if not video_url:
            logger.warning("[DOUYIN] All API methods failed, no video URL found")
            return False

        # Step 4: 下载视频
        logger.info(f"[DOUYIN] Downloading video: {video_url[:100]}")
        dl_headers = {
            "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
                          "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
            "Referer": "https://www.douyin.com/",
        }
        async with httpx.AsyncClient(timeout=60, follow_redirects=True, headers=dl_headers) as client:
            async with client.stream("GET", video_url) as resp:
                if resp.status_code >= 400:
                    logger.error(f"[DOUYIN] Download HTTP {resp.status_code}")
                    return False
                total = 0
                with open(save_path, "wb") as f:
                    async for chunk in resp.aiter_bytes(chunk_size=65536):
                        f.write(chunk)
                        total += len(chunk)
                        if total > MAX_VIDEO_SIZE:
                            raise ValueError("视频文件超过100MB")

        if os.path.exists(save_path) and os.path.getsize(save_path) > 1024:
            logger.info(f"[DOUYIN] Download success: {total} bytes")
            return True

        return False

    except ValueError:
        # 明确的用户提示错误（如电商商品链接），向上传播
        raise
    except Exception as e:
        logger.error(f"[DOUYIN] Download error: {e}")
        return False


async def _download_ytdlp(url: str, save_path: str) -> bool:
    """用 yt-dlp 下载短视频平台的视频。支持多种平台特殊处理。"""
    platform = _detect_platform(url)

    # ── 抖音优先用专用 API 下载 ──
    if platform == "douyin":
        logger.info("[DOWNLOADER] Trying Douyin API download first...")
        try:
            success = await _download_douyin_api(url, save_path)
            if success:
                return True
            logger.info("[DOWNLOADER] Douyin API failed, falling back to yt-dlp...")
        except ValueError:
            # 明确的用户提示（如商品链接），向上传播
            raise

    # 微信视频号需要特殊处理 — yt-dlp 不直接支持
    if platform == "wechat_channels":
        logger.warning("[DOWNLOADER] WeChat Channels detected, trying redirect resolve first")
        resolved = await _resolve_short_url(url)
        success = await _try_extract_video_from_page(resolved, save_path)
        if success:
            return True
        logger.info("[DOWNLOADER] Page extract failed, trying yt-dlp as fallback")

    # 先尝试解析短链获取完整URL（提高yt-dlp成功率）
    if any(k in url for k in ["v.douyin", "v.kuaishou", "xhslink", "b23.tv"]):
        resolved = await _resolve_short_url(url)
        if resolved != url:
            url = resolved

    try:
        cmd = [
            "yt-dlp",
            "--no-playlist",
            "-f", "best[ext=mp4]/best",
            "--max-filesize", "100M",
            "-o", save_path,
            "--no-check-certificates",
            "--socket-timeout", "30",
            "--retries", "3",
            "--extractor-retries", "3",
        ]

        if platform == "douyin":
            cmd.extend([
                "--user-agent", "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) "
                                "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1",
                "--add-header", "Referer:https://www.douyin.com/",
            ])
        elif platform == "kuaishou":
            cmd.extend([
                "--user-agent", "Mozilla/5.0 (Linux; Android 13; Pixel 7) "
                                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/116.0.0.0 Mobile Safari/537.36",
            ])
        elif platform == "xiaohongshu":
            cmd.extend([
                "--user-agent", "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) "
                                "AppleWebKit/605.1.15 (KHTML, like Gecko)",
            ])

        cmd.append(url)

        logger.info(f"[DOWNLOADER] yt-dlp {platform}: {url[:80]}...")

        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=180)

        if proc.returncode == 0 and os.path.exists(save_path):
            size = os.path.getsize(save_path)
            logger.info(f"[DOWNLOADER] yt-dlp success: {save_path}, size={size}")
            return True

        stderr_text = stderr.decode()[:500]
        logger.error(f"[DOWNLOADER] yt-dlp failed ({platform}): {stderr_text}")

        # yt-dlp 失败后，尝试从页面直接提取视频
        logger.info("[DOWNLOADER] Trying page video extraction as fallback...")
        return await _try_extract_video_from_page(url, save_path)

    except asyncio.TimeoutError:
        logger.error("[DOWNLOADER] yt-dlp timeout")
        return False
    except FileNotFoundError:
        logger.error("[DOWNLOADER] yt-dlp not installed! Install with: pip install yt-dlp")
        return await _try_extract_video_from_page(url, save_path)
    except Exception as e:
        logger.error(f"[DOWNLOADER] yt-dlp error: {e}")
        return False


async def _try_extract_video_from_page(url: str, save_path: str) -> bool:
    """
    通过访问页面源码，提取视频直链下载。
    适用于 yt-dlp 不支持或失败的场景。
    """
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) "
                          "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        }
        async with httpx.AsyncClient(
            timeout=20, follow_redirects=True, headers=headers
        ) as client:
            resp = await client.get(url)
            if resp.status_code != 200:
                return False

            html = resp.text

            # 尝试从 HTML/JSON 中提取视频URL
            video_patterns = [
                # 抖音 playAddr
                r'"playAddr":\s*\[\{"src":"([^"]+)"',
                r'"play_addr":\s*\{"url_list":\s*\["([^"]+)"',
                r'"video_play_addr":\s*\{"url_list":\s*\["([^"]+)"',
                # 快手
                r'"photoUrl":\s*"([^"]+\.mp4[^"]*)"',
                r'"url":\s*"(https?://[^"]+\.mp4[^"]*)"',
                # 通用 video src
                r'<video[^>]+src="(https?://[^"]+)"',
                r'"videoUrl":\s*"([^"]+)"',
                r'"video_url":\s*"([^"]+)"',
                # og:video
                r'<meta[^>]+property="og:video"[^>]+content="([^"]+)"',
                r'<meta[^>]+content="([^"]+)"[^>]+property="og:video"',
                # JSON-LD
                r'"contentUrl":\s*"([^"]+\.mp4[^"]*)"',
            ]

            for pattern in video_patterns:
                match = re.search(pattern, html)
                if match:
                    video_url = match.group(1)
                    # 处理转义
                    video_url = video_url.replace("\\u002F", "/").replace("\\/", "/")
                    if video_url.startswith("//"):
                        video_url = "https:" + video_url

                    logger.info(f"[DOWNLOADER] Page extract found video: {video_url[:100]}")
                    try:
                        await _download_http(video_url, save_path)
                        if os.path.exists(save_path) and os.path.getsize(save_path) > 1024:
                            logger.info(f"[DOWNLOADER] Page extract download success: {save_path}")
                            return True
                    except Exception as de:
                        logger.warning(f"[DOWNLOADER] Page extract download failed: {de}")
                        continue

        return False
    except Exception as e:
        logger.error(f"[DOWNLOADER] Page extract error: {e}")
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
