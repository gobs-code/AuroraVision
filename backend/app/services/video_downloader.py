"""
视频下载 & 标准化服务（鲁棒版）。
支持全平台：抖音/快手/小红书/微信视频号/微博/西瓜/火山/TikTok/B站
+ 电商平台商品页视频提取：淘宝/天猫/京东/拼多多/抖音商城/1688/唯品会
"""
import os
import uuid
import json
import asyncio
import logging
import subprocess
from typing import Optional
from urllib.parse import urlparse, parse_qs, unquote

import re
import httpx

from app.config import get_settings

logger = logging.getLogger("video_downloader")
settings = get_settings()

# ═══════════════════════════════════════════════════════════════════
# 常量 & 配置
# ═══════════════════════════════════════════════════════════════════

VIDEO_EXTS = {".mp4", ".mov", ".avi", ".mkv", ".webm", ".flv", ".m4v", ".ts"}
MAX_VIDEO_SIZE = 100 * 1024 * 1024  # 100MB
MAX_DURATION = 120  # 120秒

# 通用移动端 UA
UA_MOBILE = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
    "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
)
UA_ANDROID = (
    "Mozilla/5.0 (Linux; Android 14; Pixel 8) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Mobile Safari/537.36"
)
UA_DESKTOP = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36"
)

# ─── 短视频平台域名 ───
PLATFORM_DOMAINS = {
    # 抖音系
    "douyin": [
        "douyin.com", "iesdouyin.com", "v.douyin",
        "snssdk.com/a/", "amemv.com",
    ],
    # 快手系
    "kuaishou": [
        "kuaishou.com", "gifshow.com", "v.kuaishou",
        "chenzhongtech.com",
    ],
    # 小红书
    "xiaohongshu": [
        "xiaohongshu.com", "xhslink.com", "xhs.cn",
    ],
    # 微信视频号
    "wechat_channels": [
        "channels.weixin.qq.com", "finder.video.qq.com",
        "weixin.qq.com/sph",
    ],
    # 微博
    "weibo": [
        "weibo.com", "weibo.cn", "m.weibo.cn",
        "video.weibo.com", "t.cn",
    ],
    # 西瓜视频 / 头条
    "xigua": [
        "ixigua.com", "toutiao.com",
    ],
    # 火山小视频（已并入抖音）
    "huoshan": [
        "huoshan.com", "huoshanzhibo.com",
    ],
    # TikTok
    "tiktok": [
        "tiktok.com", "vm.tiktok.com",
    ],
    # B站
    "bilibili": [
        "bilibili.com", "b23.tv",
    ],
}

# ─── 电商平台域名（商品页） ───
ECOMMERCE_DOMAINS = [
    # 抖音电商
    "haohuo.jinritemai.com",
    "jinritemai.com",
    "mall.jinritemai.com",
    "buyin.jinritemai.com",
    "ec.snssdk.com",
    # 淘宝 / 天猫（含短链）
    "item.taobao.com",
    "detail.tmall.com",
    "market.m.taobao.com",
    "h5.m.taobao.com",
    "a.m.taobao.com",
    "s.click.taobao.com",
    "uland.taobao.com",
    "e.tb.cn",             # 淘宝新版短链
    "m.tb.cn",             # 淘宝移动端短链
    # 京东（含短链）
    "item.jd.com",
    "item.m.jd.com",
    "u.jd.com",
    "3.cn",                # 京东短链
    # 拼多多
    "mobile.yangkeduo.com",
    "yangkeduo.com",
    "p.pinduoduo.com",
    # 1688
    "detail.1688.com",
    "m.1688.com",
    # 唯品会
    "detail.vip.com",
    "m.vip.com",
    # 得物
    "m.dewu.com",
    "du.hupu.com",
    # 苏宁
    "product.suning.com",
    "m.suning.com",
]

# ─── 短链域名（需要先 resolve 再判断平台） ───
SHORT_URL_DOMAINS = [
    "v.douyin.com", "v.kuaishou.com", "xhslink.com", "xhs.cn",
    "b23.tv", "t.cn", "vm.tiktok.com",
    "s.click.taobao.com", "e.tb.cn", "m.tb.cn",  # 淘宝短链
    "u.jd.com", "3.cn",                            # 京东短链
    "p.pinduoduo.com",
]

# ═══════════════════════════════════════════════════════════════════
# URL 解析 & 平台识别
# ═══════════════════════════════════════════════════════════════════

def extract_url_from_share_text(text: str) -> str:
    """
    从短视频/电商平台分享文本中提取真实 URL。
    支持各种平台的分享文本格式，自动清洗。
    """
    if not text:
        return ""

    text = text.strip()

    # 如果本身就是一个干净的URL，直接返回
    if text.startswith("http://") or text.startswith("https://"):
        match = re.match(r'(https?://\S+)', text)
        return match.group(1).rstrip('/').rstrip('?') if match else text

    # 从分享文本中提取URL（排除中文字符）
    url_pattern = r'(https?://[^\s\u4e00-\u9fff\u3000-\u303f\uff00-\uffef\u200b-\u200f]+)'
    urls = re.findall(url_pattern, text)

    if not urls:
        # 更宽松的匹配
        url_pattern_loose = r'(https?://\S+)'
        urls = re.findall(url_pattern_loose, text)

    if not urls:
        logger.warning(f"[DOWNLOADER] No URL found in text: {text[:100]}")
        return ""

    # 所有已知平台域名（包括电商）
    all_keywords = []
    for domains in PLATFORM_DOMAINS.values():
        all_keywords.extend(domains)
    all_keywords.extend(ECOMMERCE_DOMAINS)
    all_keywords.extend(SHORT_URL_DOMAINS)

    # 优先返回已知平台链接
    for url in urls:
        url_clean = url.rstrip('/').rstrip('?')
        if any(kw in url_clean.lower() for kw in all_keywords):
            logger.info(f"[DOWNLOADER] Extracted platform URL: {url_clean}")
            return url_clean

    # 返回第一个URL
    url_clean = urls[0].rstrip('/').rstrip('?')
    logger.info(f"[DOWNLOADER] Extracted URL: {url_clean}")
    return url_clean


def _is_direct_video_url(url: str) -> bool:
    """判断是否是可直接下载的视频CDN链接。"""
    parsed = urlparse(url)
    path_lower = parsed.path.lower()
    return any(path_lower.endswith(ext) for ext in VIDEO_EXTS)


def _is_platform_url(url: str) -> bool:
    """判断是否是需要解析的短视频/电商平台链接。"""
    url_lower = url.lower()
    # 检查短视频平台
    for domains in PLATFORM_DOMAINS.values():
        if any(d in url_lower for d in domains):
            return True
    # 检查电商平台（也尝试提取视频）
    if any(d in url_lower for d in ECOMMERCE_DOMAINS):
        return True
    # 检查短链
    if any(d in url_lower for d in SHORT_URL_DOMAINS):
        return True
    return False


def _detect_platform(url: str) -> str:
    """检测URL属于哪个平台，返回平台名称。"""
    url_lower = url.lower()
    # 先检查电商平台 → 映射到对应系
    if any(d in url_lower for d in ["jinritemai.com", "ec.snssdk.com"]):
        return "douyin"  # 抖音电商归入抖音系
    if any(d in url_lower for d in ["taobao.com", "tmall.com", "e.tb.cn", "m.tb.cn", "tb.cn"]):
        return "taobao"
    if any(d in url_lower for d in ["jd.com", "u.jd.com", "3.cn"]):
        return "jd"
    if any(d in url_lower for d in ["yangkeduo.com", "pinduoduo.com"]):
        return "pinduoduo"
    if any(d in url_lower for d in ["1688.com"]):
        return "alibaba_1688"
    if any(d in url_lower for d in ["vip.com"]):
        return "vip"
    if any(d in url_lower for d in ["dewu.com", "du.hupu.com"]):
        return "dewu"
    if any(d in url_lower for d in ["suning.com"]):
        return "suning"

    # 短视频平台
    for platform, domains in PLATFORM_DOMAINS.items():
        if any(d in url_lower for d in domains):
            return platform

    return "unknown"


def _is_ecommerce_product_url(url: str) -> bool:
    """检测URL是否是电商平台的商品页面链接。"""
    url_lower = url.lower()
    return any(domain in url_lower for domain in ECOMMERCE_DOMAINS)


def _get_platform_display_name(platform: str) -> str:
    """获取平台中文名。"""
    names = {
        "douyin": "抖音", "kuaishou": "快手", "xiaohongshu": "小红书",
        "wechat_channels": "视频号", "weibo": "微博", "xigua": "西瓜视频",
        "huoshan": "火山", "tiktok": "TikTok", "bilibili": "B站",
        "taobao": "淘宝", "jd": "京东", "pinduoduo": "拼多多",
        "alibaba_1688": "1688", "vip": "唯品会", "dewu": "得物",
        "suning": "苏宁",
    }
    return names.get(platform, "短视频")


# ═══════════════════════════════════════════════════════════════════
# 视频元信息 & 转码
# ═══════════════════════════════════════════════════════════════════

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

        width, height, fps = 0, 0, 24
        for stream in info.get("streams", []):
            if stream.get("codec_type") == "video":
                width = int(stream.get("width", 0))
                height = int(stream.get("height", 0))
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


# ═══════════════════════════════════════════════════════════════════
# URL 验证
# ═══════════════════════════════════════════════════════════════════

async def validate_video_url(url: str) -> dict:
    """
    快速验证URL可用性，返回元信息（不下载完整视频）。
    支持分享文本，会自动提取URL。
    返回: {valid, platform, error?}
    """
    extracted = extract_url_from_share_text(url)
    if extracted:
        url = extracted
    if not url or not url.startswith("http"):
        return {"valid": False, "error": "无效的URL"}

    if _is_platform_url(url):
        platform = _detect_platform(url)
        pname = _get_platform_display_name(platform)
        return {"valid": True, "platform": platform, "message": f"{pname}链接，将通过解析器下载"}

    if _is_direct_video_url(url):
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

    return {"valid": True, "platform": "unknown", "message": "将尝试解析视频地址"}


# ═══════════════════════════════════════════════════════════════════
# 主入口：下载视频
# ═══════════════════════════════════════════════════════════════════

async def download_video(url: str, save_dir: str) -> tuple[Optional[str], dict]:
    """
    下载视频并标准化为 H.264 MP4。
    支持直接URL、分享文本、短视频平台、电商平台。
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
            platform = _detect_platform(url)
            pname = _get_platform_display_name(platform)
            logger.info(f"[DOWNLOADER] Platform download ({pname}): {url[:100]}")
            try:
                success = await _download_platform(url, raw_path, platform)
            except ValueError as ve:
                return None, {"error": str(ve)}
            if not success:
                return None, {"error": f"{pname}视频解析失败，请尝试在APP内复制视频直链或直接上传本地视频"}

        else:
            # 未知URL：先尝试直接下载，失败再尝试 yt-dlp
            logger.info(f"[DOWNLOADER] Trying direct download first: {url[:100]}")
            try:
                await _download_http(url, raw_path)
            except Exception:
                logger.info(f"[DOWNLOADER] Direct download failed, trying yt-dlp")
                try:
                    success = await _download_ytdlp(url, raw_path, "unknown")
                except ValueError as ve:
                    return None, {"error": str(ve)}
                if not success:
                    return None, {"error": "视频下载失败，请检查链接或尝试上传本地文件"}

        if not os.path.exists(raw_path) or os.path.getsize(raw_path) < 1024:
            return None, {"error": "下载的文件无效"}

        if os.path.getsize(raw_path) > MAX_VIDEO_SIZE:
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
            logger.info(f"[DOWNLOADER] Done: {final_path}, duration={meta.get('duration')}s")
            return final_path, meta
        else:
            os.rename(raw_path, final_path)
            return final_path, meta

    except Exception as e:
        logger.error(f"[DOWNLOADER] download_video error: {e}")
        for p in [raw_path, final_path]:
            if os.path.exists(p):
                os.remove(p)
        return None, {"error": f"视频下载失败: {str(e)[:100]}"}


# ═══════════════════════════════════════════════════════════════════
# 平台统一调度
# ═══════════════════════════════════════════════════════════════════

async def _download_platform(url: str, save_path: str, platform: str) -> bool:
    """
    根据平台类型，选择最优下载策略。
    可能抛出 ValueError 传递用户提示信息。
    """
    # ── 电商平台：先尝试提取商品页面视频 ──
    if platform in ("taobao", "jd", "pinduoduo", "alibaba_1688", "vip", "dewu", "suning"):
        logger.info(f"[DOWNLOADER] E-commerce platform ({platform}), trying page video extraction")
        resolved = await _resolve_short_url(url)
        success = await _extract_video_from_ecommerce_page(resolved, save_path)
        if success:
            return True
        raise ValueError(_build_ecommerce_error_message(resolved, platform))

    # ── 抖音系：专用 API → yt-dlp → 页面提取 ──
    if platform in ("douyin", "huoshan"):
        logger.info("[DOWNLOADER] Trying Douyin API download first...")
        try:
            success = await _download_douyin_api(url, save_path)
            if success:
                return True
        except ValueError:
            raise
        logger.info("[DOWNLOADER] Douyin API failed, falling back to yt-dlp...")
        return await _download_ytdlp(url, save_path, platform)

    # ── 微信视频号：页面提取 → yt-dlp ──
    if platform == "wechat_channels":
        logger.info("[DOWNLOADER] WeChat Channels: trying page extraction first")
        resolved = await _resolve_short_url(url)
        success = await _try_extract_video_from_page(resolved, save_path)
        if success:
            return True
        logger.info("[DOWNLOADER] Page extract failed, trying yt-dlp")
        return await _download_ytdlp(url, save_path, platform)

    # ── 微博：短链解析 → yt-dlp → 页面提取 ──
    if platform == "weibo":
        resolved = await _resolve_short_url(url)
        logger.info(f"[DOWNLOADER] Weibo resolved: {resolved[:100]}")
        success = await _download_ytdlp(resolved, save_path, platform)
        if success:
            return True
        return await _try_extract_video_from_page(resolved, save_path)

    # ── 西瓜视频：yt-dlp → 页面提取 ──
    if platform == "xigua":
        success = await _download_ytdlp(url, save_path, platform)
        if success:
            return True
        resolved = await _resolve_short_url(url)
        return await _try_extract_video_from_page(resolved, save_path)

    # ── 其他平台：通用流程 yt-dlp → 页面提取 ──
    return await _download_ytdlp(url, save_path, platform)


# ═══════════════════════════════════════════════════════════════════
# HTTP 下载
# ═══════════════════════════════════════════════════════════════════

async def _download_http(url: str, save_path: str):
    """HTTP 直接下载视频文件，支持重试。"""
    last_err = None
    for attempt in range(3):
        try:
            headers = {"User-Agent": UA_MOBILE}
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(connect=15, read=60, write=30, pool=15),
                follow_redirects=True,
                headers=headers,
            ) as client:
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
            return
        except (httpx.TimeoutException, httpx.ConnectError) as e:
            last_err = e
            logger.warning(f"[DOWNLOADER] HTTP download attempt {attempt+1} failed: {e}")
            if attempt < 2:
                await asyncio.sleep(1)
        except Exception as e:
            raise

    raise last_err or Exception("HTTP下载失败")


# ═══════════════════════════════════════════════════════════════════
# 短链接解析（支持重试）
# ═══════════════════════════════════════════════════════════════════

async def _resolve_short_url(url: str) -> str:
    """
    通过 HTTP 重定向解析短链接，支持重试。
    例如 v.douyin.com/xxx → www.douyin.com/video/123
    """
    for attempt in range(2):
        try:
            headers = {"User-Agent": UA_MOBILE}
            async with httpx.AsyncClient(
                timeout=15, follow_redirects=True, headers=headers
            ) as client:
                resp = await client.get(url)
                final_url = str(resp.url)
                if final_url != url:
                    logger.info(f"[DOWNLOADER] Short URL resolved: {url} → {final_url}")
                return final_url
        except Exception as e:
            logger.warning(f"[DOWNLOADER] Short URL resolve attempt {attempt+1} failed: {e}")
            if attempt < 1:
                await asyncio.sleep(0.5)

    # 尝试用桌面UA重新解析
    try:
        headers = {"User-Agent": UA_DESKTOP}
        async with httpx.AsyncClient(
            timeout=15, follow_redirects=True, headers=headers
        ) as client:
            resp = await client.get(url)
            final_url = str(resp.url)
            if final_url != url:
                logger.info(f"[DOWNLOADER] Short URL resolved (desktop UA): {url} → {final_url}")
            return final_url
    except Exception as e:
        logger.warning(f"[DOWNLOADER] Short URL resolve all attempts failed: {e}")
        return url


# ═══════════════════════════════════════════════════════════════════
# 电商商品页视频提取
# ═══════════════════════════════════════════════════════════════════

def _extract_product_info_from_url(url: str) -> dict:
    """
    从电商商品页URL参数中提取商品信息。
    抖音商城分享链接的URL参数中包含 goods_detail JSON。
    返回: {title, images, price_min, price_max, product_id} 或空dict
    """
    try:
        parsed = urlparse(url)
        params = parse_qs(parsed.query)

        info = {}

        # 提取 product_id
        for key in ['id', 'product_id', 'goods_id', 'item_id']:
            if key in params:
                info['product_id'] = params[key][0]
                break

        # 提取 goods_detail（抖音商城分享链接特有）
        if 'goods_detail' in params:
            try:
                gd_raw = params['goods_detail'][0]
                gd_json = unquote(gd_raw)
                gd = json.loads(gd_json)
                if gd.get('title'):
                    info['title'] = gd['title']
                if gd.get('sales'):
                    info['sales'] = gd['sales']
                if gd.get('min_price'):
                    info['price_min'] = gd['min_price'] / 100
                if gd.get('max_price'):
                    info['price_max'] = gd['max_price'] / 100
                img = gd.get('img', {})
                url_list = img.get('url_list', [])
                if url_list:
                    info['images'] = url_list
            except Exception as e:
                logger.warning(f"[ECOMMERCE] Failed to parse goods_detail: {e}")

        # 从 detail_schema 中提取嵌套的 product_id
        if not info.get('product_id') and 'detail_schema' in params:
            try:
                schema = unquote(unquote(params['detail_schema'][0]))
                m = re.search(r'product_id[=%]3D(\d+)', schema)
                if m:
                    info['product_id'] = m.group(1)
            except:
                pass

        if info:
            logger.info(f"[ECOMMERCE] Extracted product info: title={info.get('title', 'N/A')[:30]}, "
                        f"id={info.get('product_id', 'N/A')}")
        return info
    except Exception as e:
        logger.warning(f"[ECOMMERCE] URL info extraction failed: {e}")
        return {}


async def _extract_video_from_ecommerce_page(url: str, save_path: str) -> bool:
    """
    从电商商品页面中提取商品展示视频。
    策略：先用 HTTP 提取（适用于淘宝/京东等SSR页面），
    失败则用 Playwright 无头浏览器渲染 SPA（适用于抖音商城等）。
    """
    # ── 策略1: HTTP 直接提取（适用于非SPA页面）──
    try:
        ua_list = [UA_MOBILE, UA_DESKTOP]
        for ua in ua_list:
            headers = {
                "User-Agent": ua,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            }
            try:
                async with httpx.AsyncClient(
                    timeout=20, follow_redirects=True, headers=headers
                ) as client:
                    resp = await client.get(url)
                    if resp.status_code != 200:
                        continue
                    html = resp.text
                    logger.info(f"[ECOMMERCE] HTTP page fetched ({ua[:20]}), length={len(html)}")
                    video_url = _find_video_url_in_html(html)
                    if video_url:
                        logger.info(f"[ECOMMERCE] Found video URL via HTTP: {video_url[:120]}")
                        try:
                            await _download_http(video_url, save_path)
                            if os.path.exists(save_path) and os.path.getsize(save_path) > 1024:
                                logger.info("[ECOMMERCE] Video download success (HTTP)")
                                return True
                        except Exception as de:
                            logger.warning(f"[ECOMMERCE] Video download failed: {de}")
            except Exception as e:
                logger.warning(f"[ECOMMERCE] HTTP fetch failed ({ua[:20]}): {e}")
    except Exception as e:
        logger.warning(f"[ECOMMERCE] HTTP extraction error: {e}")

    # ── 策略2: Playwright 无头浏览器（适用于 SPA 页面）──
    logger.info("[ECOMMERCE] HTTP extraction failed, trying Playwright headless browser...")
    try:
        success = await _extract_video_with_playwright(url, save_path)
        if success:
            return True
    except Exception as e:
        logger.warning(f"[ECOMMERCE] Playwright extraction error: {e}")

    logger.warning("[ECOMMERCE] No video found in product page (all methods exhausted)")
    return False


async def _extract_video_with_playwright(url: str, save_path: str) -> bool:
    """
    用 Playwright 无头浏览器渲染 SPA 页面，拦截网络请求中的视频 URL 并下载。
    适用于抖音商城 (haohuo.jinritemai.com) 等纯 SPA 页面。
    """
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        logger.warning("[PLAYWRIGHT] playwright not installed, skipping")
        return False

    video_urls_found = []

    async with async_playwright() as p:
        try:
            browser = await p.chromium.launch(
                headless=True,
                args=[
                    "--no-sandbox",
                    "--disable-setuid-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-gpu",
                    "--single-process",
                ]
            )
        except Exception as e:
            logger.error(f"[PLAYWRIGHT] Failed to launch browser: {e}")
            return False

        try:
            context = await browser.new_context(
                user_agent=UA_MOBILE,
                viewport={"width": 375, "height": 812},
                locale="zh-CN",
            )

            page = await context.new_page()

            # 拦截网络请求，捕获视频 URL
            async def on_response(response):
                req_url = response.url
                content_type = response.headers.get("content-type", "")
                # 检查视频类型的响应
                if any(vt in content_type for vt in ["video/", "application/octet-stream"]):
                    if any(kw in req_url.lower() for kw in [".mp4", "video", "vod", "play", "media"]):
                        logger.info(f"[PLAYWRIGHT] Captured video response: {req_url[:200]}")
                        video_urls_found.append(req_url)
                # 也检查 URL 中的视频特征（有些 CDN 不返回正确的 content-type）
                elif any(kw in req_url.lower() for kw in [".mp4", "/video/tos/", "douyinvod", "bytevcloudcdn"]):
                    if not any(x in req_url.lower() for x in [".jpg", ".png", ".gif", ".webp", "poster", "cover", "thumb"]):
                        logger.info(f"[PLAYWRIGHT] Captured potential video URL: {req_url[:200]}")
                        video_urls_found.append(req_url)

            page.on("response", on_response)

            logger.info(f"[PLAYWRIGHT] Navigating to: {url[:150]}")
            try:
                await page.goto(url, wait_until="networkidle", timeout=30000)
            except Exception:
                # networkidle 可能超时，但页面可能已经加载了足够内容
                logger.warning("[PLAYWRIGHT] Navigation timeout, but continuing...")

            # 等待页面动态内容加载
            await asyncio.sleep(3)

            # 尝试点击视频播放按钮（如果有的话）
            play_selectors = [
                'video',
                '[class*="video"]',
                '[class*="play"]',
                '[class*="player"]',
                '.product-video',
                '.main-video',
            ]
            for selector in play_selectors:
                try:
                    el = await page.query_selector(selector)
                    if el:
                        await el.click()
                        logger.info(f"[PLAYWRIGHT] Clicked element: {selector}")
                        await asyncio.sleep(2)
                        break
                except Exception:
                    pass

            # 从页面 DOM 中提取 video src
            try:
                video_srcs = await page.evaluate("""
                    () => {
                        const videos = document.querySelectorAll('video, video source');
                        const srcs = [];
                        videos.forEach(v => {
                            if (v.src) srcs.push(v.src);
                            if (v.currentSrc) srcs.push(v.currentSrc);
                            const source = v.querySelector && v.querySelector('source');
                            if (source && source.src) srcs.push(source.src);
                        });
                        return [...new Set(srcs)].filter(s => s && s.startsWith('http'));
                    }
                """)
                if video_srcs:
                    logger.info(f"[PLAYWRIGHT] Found video srcs in DOM: {video_srcs}")
                    video_urls_found.extend(video_srcs)
            except Exception as e:
                logger.warning(f"[PLAYWRIGHT] DOM extraction error: {e}")

            # 也从页面内所有网络请求的 URL 中提取（通过 performance API）
            try:
                perf_urls = await page.evaluate("""
                    () => {
                        const entries = performance.getEntriesByType('resource');
                        return entries
                            .filter(e => e.name.includes('.mp4') || e.name.includes('video') || e.name.includes('vod'))
                            .map(e => e.name);
                    }
                """)
                if perf_urls:
                    logger.info(f"[PLAYWRIGHT] Found video URLs via Performance API: {len(perf_urls)}")
                    video_urls_found.extend(perf_urls)
            except Exception:
                pass

        finally:
            await browser.close()

    # 去重并下载
    seen = set()
    unique_urls = []
    for vu in video_urls_found:
        # 清理 URL（去掉 blob: 前缀）
        if vu.startswith("blob:"):
            continue
        base = vu.split("?")[0]
        if base not in seen:
            seen.add(base)
            unique_urls.append(vu)

    logger.info(f"[PLAYWRIGHT] Total unique video URLs found: {len(unique_urls)}")

    for video_url in unique_urls:
        try:
            logger.info(f"[PLAYWRIGHT] Downloading: {video_url[:150]}")
            await _download_http(video_url, save_path)
            if os.path.exists(save_path) and os.path.getsize(save_path) > 10240:
                logger.info(f"[PLAYWRIGHT] Video download success: {os.path.getsize(save_path)} bytes")
                return True
            else:
                if os.path.exists(save_path):
                    os.remove(save_path)
                logger.warning("[PLAYWRIGHT] Downloaded file too small, trying next URL")
        except Exception as e:
            logger.warning(f"[PLAYWRIGHT] Download failed: {e}")

    return False


def _build_ecommerce_error_message(url: str, platform: str) -> str:
    """
    构建电商商品链接的友好错误信息。
    尝试从URL中提取商品名称，使错误提示更具体。
    """
    pname = _get_platform_display_name(platform)
    info = _extract_product_info_from_url(url)

    if info.get('title'):
        title = info['title']
        if len(title) > 30:
            title = title[:30] + "..."
        msg = (
            f"检测到这是{pname}商品「{title}」的链接，"
            f"但商品详情页中没有可提取的视频。\n"
            f"爆款复刻需要视频链接，您可以：\n"
            f"1. 在{pname}APP中找到该商品的带货短视频，分享视频链接\n"
            f"2. 直接上传本地视频文件"
        )
    else:
        msg = (
            f"这是{pname}的商品链接，页面中未找到可用视频。\n"
            f"爆款复刻需要视频链接，您可以：\n"
            f"1. 在{pname}APP中找到商品的带货短视频，点击分享复制链接\n"
            f"2. 直接上传本地视频文件"
        )
    return msg


def _find_video_url_in_html(html: str) -> Optional[str]:
    """
    从HTML页面中搜索视频URL，覆盖各类电商和短视频平台的数据结构。
    返回第一个可用的视频URL。
    """
    # 按优先级排列的视频URL模式
    video_patterns = [
        # ─── 结构化JSON字段（最可靠） ───
        r'"video_url":\s*"([^"]+)"',
        r'"videoUrl":\s*"([^"]+)"',
        r'"video_src":\s*"([^"]+)"',
        r'"videoSrc":\s*"([^"]+)"',
        r'"mainVideoUrl":\s*"([^"]+)"',
        r'"play_url":\s*"([^"]+)"',
        r'"playUrl":\s*"([^"]+)"',
        r'"playApi":\s*"([^"]+)"',
        r'"mp4Url":\s*"([^"]+)"',
        r'"mp4_url":\s*"([^"]+)"',
        r'"url":\s*"(https?://[^"]*(?:\.mp4|video|vod|play)[^"]*)"',

        # ─── 抖音系数据结构 ───
        r'"playAddr":\s*\[\{"src":\s*"([^"]+)"',
        r'"play_addr".*?"url_list":\s*\["([^"]+)"',
        r'"download_addr".*?"url_list":\s*\["([^"]+)"',
        r'"bit_rate".*?"play_addr".*?"url_list":\s*\["([^"]+)"',
        r'"video_play_addr":\s*\{"url_list":\s*\["([^"]+)"',

        # ─── 快手数据结构 ───
        r'"photoUrl":\s*"([^"]+\.mp4[^"]*)"',
        r'"main_mv_urls":\s*\[\{"url":"([^"]+)"',

        # ─── HTML5 video 标签 ───
        r'<video[^>]+src="(https?://[^"]+)"',
        r'<source[^>]+src="(https?://[^"]+\.mp4[^"]*)"',
        r"<video[^>]+src='(https?://[^']+)'",

        # ─── og:video meta ───
        r'<meta[^>]+property="og:video"[^>]+content="([^"]+)"',
        r'<meta[^>]+content="([^"]+)"[^>]+property="og:video"',
        r'<meta[^>]+property="og:video:url"[^>]+content="([^"]+)"',

        # ─── JSON-LD ───
        r'"contentUrl":\s*"([^"]+\.mp4[^"]*)"',
        r'"embedUrl":\s*"([^"]+\.mp4[^"]*)"',

        # ─── 通用视频CDN链接（兜底） ───
        r'"(https?://[^"]*(?:vod|douyinvod|tos-cn|cdn-tos)[^"]*\.mp4[^"]*)"',
        r'"(https?://v[^"]*douyinvod[^"]*)"',
        r'"(https?://[^"]*tosv[^"]*\.com/[^"]*)"',
        r'"(https?://cloud\.video\.[^"]*)"',
        r'"(https?://[^"]*\.mp4\?[^"]*)"',
    ]

    for pattern in video_patterns:
        match = re.search(pattern, html)
        if match:
            candidate = match.group(1)
            candidate = candidate.replace("\\u002F", "/").replace("\\/", "/")
            candidate = candidate.replace("\\u0026", "&").replace("\\&", "&")
            if candidate.startswith("//"):
                candidate = "https:" + candidate

            # 基本校验：确保看起来像视频URL
            c_lower = candidate.lower()
            if not candidate.startswith("http"):
                continue
            # 排除明显的非视频链接
            if any(x in c_lower for x in ["thumbnail", "poster", "cover", ".jpg", ".png", ".gif", ".webp"]):
                continue
            # 至少包含一个视频相关特征
            if any(kw in c_lower for kw in [".mp4", "video", "vod", "play", "stream", "media"]):
                return candidate

    return None


# ═══════════════════════════════════════════════════════════════════
# 抖音专用 API 下载
# ═══════════════════════════════════════════════════════════════════

async def _download_douyin_api(url: str, save_path: str) -> bool:
    """
    抖音专用下载：短链 → 解析video_id → API/SSR提取 → 下载。
    可能抛出 ValueError。
    """
    try:
        # Step 1: 解析短链
        resolved_url = await _resolve_short_url(url)
        logger.info(f"[DOUYIN] Resolved URL: {resolved_url}")

        # Step 1.5: 检测电商商品页面
        if _is_ecommerce_product_url(resolved_url):
            logger.info(f"[DOUYIN] Detected e-commerce product page: {resolved_url}")
            success = await _extract_video_from_ecommerce_page(resolved_url, save_path)
            if success:
                return True
            raise ValueError(_build_ecommerce_error_message(resolved_url, "douyin"))

        # Step 2: 提取 video_id
        video_id = None
        id_patterns = [
            r'/video/(\d+)',
            r'/note/(\d+)',
            r'aweme_id=(\d+)',
            r'modal_id=(\d+)',
            r'/(\d{15,})',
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

        video_url = None

        # 方法A: iesdouyin API
        api_headers = {
            "User-Agent": UA_DESKTOP,
            "Referer": "https://www.douyin.com/",
            "Accept": "application/json, text/plain, */*",
        }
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
                            logger.info("[DOUYIN] API-A got video URL")
            except Exception as e:
                logger.warning(f"[DOUYIN] API-A failed: {e}")

        # 方法B: 从页面SSR数据中提取
        if not video_url:
            try:
                mobile_headers = {
                    "User-Agent": UA_MOBILE,
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                    "Accept-Language": "zh-CN,zh;q=0.9",
                    "Cookie": "msToken=abcdefg",
                }
                async with httpx.AsyncClient(timeout=20, follow_redirects=True, headers=mobile_headers) as client:
                    resp = await client.get(resolved_url)
                    html = resp.text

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
                                logger.info("[DOUYIN] SSR extract got video URL")
                                break
            except Exception as e:
                logger.warning(f"[DOUYIN] SSR extract failed: {e}")

        if not video_url:
            logger.warning("[DOUYIN] All API methods failed")
            return False

        # Step 3: 下载视频
        logger.info(f"[DOUYIN] Downloading video: {video_url[:100]}")
        dl_headers = {
            "User-Agent": UA_MOBILE,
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
        raise
    except Exception as e:
        logger.error(f"[DOUYIN] Download error: {e}")
        return False


# ═══════════════════════════════════════════════════════════════════
# yt-dlp 通用下载
# ═══════════════════════════════════════════════════════════════════

async def _download_ytdlp(url: str, save_path: str, platform: str) -> bool:
    """
    用 yt-dlp 下载视频。支持各平台特殊参数。
    失败后尝试页面视频提取。
    """
    # 先尝试解析短链（提高yt-dlp成功率）
    if any(k in url for k in SHORT_URL_DOMAINS):
        resolved = await _resolve_short_url(url)
        if resolved != url:
            # 解析后如果变成电商页面，走电商流程
            if _is_ecommerce_product_url(resolved):
                logger.info(f"[DOWNLOADER] Short URL resolved to e-commerce: {resolved}")
                success = await _extract_video_from_ecommerce_page(resolved, save_path)
                if success:
                    return True
                raise ValueError(_build_ecommerce_error_message(resolved, platform))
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

        # 平台特殊参数
        if platform == "douyin":
            cmd.extend([
                "--user-agent", UA_MOBILE,
                "--add-header", "Referer:https://www.douyin.com/",
            ])
        elif platform == "kuaishou":
            cmd.extend([
                "--user-agent", UA_ANDROID,
            ])
        elif platform == "xiaohongshu":
            cmd.extend([
                "--user-agent", UA_MOBILE,
            ])
        elif platform == "weibo":
            cmd.extend([
                "--user-agent", UA_DESKTOP,
                "--add-header", "Referer:https://weibo.com/",
            ])
        elif platform == "xigua":
            cmd.extend([
                "--user-agent", UA_DESKTOP,
                "--add-header", "Referer:https://www.ixigua.com/",
            ])
        elif platform == "bilibili":
            cmd.extend([
                "--user-agent", UA_DESKTOP,
                "--add-header", "Referer:https://www.bilibili.com/",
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
        return await _try_extract_video_from_page(url, save_path)
    except FileNotFoundError:
        logger.error("[DOWNLOADER] yt-dlp not installed!")
        return await _try_extract_video_from_page(url, save_path)
    except Exception as e:
        logger.error(f"[DOWNLOADER] yt-dlp error: {e}")
        return False


# ═══════════════════════════════════════════════════════════════════
# 页面视频提取（通用兜底）
# ═══════════════════════════════════════════════════════════════════

async def _try_extract_video_from_page(url: str, save_path: str) -> bool:
    """
    通过访问页面源码，提取视频直链下载。
    多种 UA 尝试，最大化提取成功率。
    """
    ua_list = [UA_MOBILE, UA_DESKTOP, UA_ANDROID]
    for ua in ua_list:
        try:
            headers = {
                "User-Agent": ua,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            }
            async with httpx.AsyncClient(
                timeout=20, follow_redirects=True, headers=headers
            ) as client:
                resp = await client.get(url)
                if resp.status_code != 200:
                    continue

                html = resp.text
                video_url = _find_video_url_in_html(html)
                if video_url:
                    logger.info(f"[DOWNLOADER] Page extract found video ({ua[:20]}): {video_url[:100]}")
                    try:
                        await _download_http(video_url, save_path)
                        if os.path.exists(save_path) and os.path.getsize(save_path) > 1024:
                            logger.info("[DOWNLOADER] Page extract download success")
                            return True
                    except Exception as de:
                        logger.warning(f"[DOWNLOADER] Page extract download failed: {de}")
                        continue
        except Exception as e:
            logger.warning(f"[DOWNLOADER] Page extract error ({ua[:20]}): {e}")
            continue

    return False


# ═══════════════════════════════════════════════════════════════════
# 用户上传视频处理
# ═══════════════════════════════════════════════════════════════════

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
