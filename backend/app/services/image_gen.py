import os
import asyncio
import logging
import httpx
import uuid
import io
import numpy as np
from PIL import Image, ImageFilter
from typing import Optional, Callable
from app.services.ai_provider import AIProvider
from app.services.compositor import remove_background, composite_with_product, add_text_overlay, compose_detail_banner, _clean_alpha_for_white_bg
from app.config import get_settings

logger = logging.getLogger("image_gen")
settings = get_settings()

MAX_MAIN_IMAGES = 6

# ── 违禁词过滤：清理 AI 返回的 bg_prompt 中的科幻/梦幻元素 ──
import re as _re

_FORBIDDEN_BG_WORDS = [
    # 天空/自然景观
    r'\bsky\b', r'\bclouds?\b', r'\bsunset\b', r'\bsunrise\b', r'\bhorizon\b',
    r'\bcosmic\b', r'\bspace\b', r'\bnebula\b', r'\bgalaxy\b', r'\bstars?\b',
    r'\bocean\b', r'\bmountain\b', r'\bforest\b', r'\baurora\b', r'\brainbow\b',
    # 粒子/光效
    r'\bparticles?\b', r'\bsparkles?\b', r'\bglitter\b', r'\bgolden\s+dust\b',
    r'\bbokeh\b', r'\blens\s+flares?\b', r'\blight\s+rays?\b', r'\blight\s+beams?\b',
    r'\bglow(?:ing)?\b', r'\bhalo\b', r'\bshimmer(?:ing)?\b', r'\bglint(?:ing)?\b',
    r'\btwinkl(?:e|ing)\b', r'\bfloa?ting\s+(?:light|orb|particle)\b',
    # 雾气/烟雾
    r'\bfog\b', r'\bmist\b', r'\bsmoke\b', r'\bhaze\b', r'\bvolumetric\b',
    # 科幻/梦幻
    r'\bfantasy\b', r'\bsci[\-\s]?fi\b', r'\bsurreal\b', r'\bdreamlike\b',
    r'\bdreamy\b', r'\bmagical\b', r'\bethereal\b', r'\bmystical\b',
    r'\bcyberpunk\b', r'\bfuturistic\b', r'\bneon\b', r'\bholographic\b',
    # 戏剧性灯光
    r'\bdramatic\s+(?:light|cinema)\w*\b', r'\bcinematic\s+light\w*\b',
    r'\bvolumetric\s+light\w*\b', r'\bgod\s*rays?\b',
]
_FORBIDDEN_PATTERN = _re.compile('|'.join(_FORBIDDEN_BG_WORDS), _re.IGNORECASE)

# 需要整句替换的短语（移除后不影响语义）
_FORBIDDEN_PHRASES = [
    'golden particles', 'floating particles', 'light particles',
    'magical glow', 'ethereal glow', 'dreamy atmosphere',
    'fantasy atmosphere', 'cosmic background', 'nebula background',
    'dramatic cinematic lighting', 'volumetric lighting', 'god rays',
    'lens flare', 'bokeh orbs', 'sparkle effects', 'glitter effects',
    'mist effect', 'fog effect', 'smoke effect', 'haze effect',
    'surreal atmosphere', 'dreamlike quality', 'sci-fi',
]


def _sanitize_bg_prompt(bg_prompt: str) -> str:
    """清理 bg_prompt 中的违禁元素，确保只保留真实商业摄影描述。"""
    if not bg_prompt:
        return bg_prompt

    cleaned = bg_prompt
    # 先移除整个违禁短语
    for phrase in _FORBIDDEN_PHRASES:
        cleaned = _re.sub(_re.escape(phrase), '', cleaned, flags=_re.IGNORECASE)

    # 再移除单个违禁词
    cleaned = _FORBIDDEN_PATTERN.sub('', cleaned)

    # 清理多余逗号和空格
    cleaned = _re.sub(r',\s*,', ',', cleaned)
    cleaned = _re.sub(r'\s{2,}', ' ', cleaned)
    cleaned = cleaned.strip(' ,')

    # 如果清理后太短（说明原 prompt 全是违禁内容），用安全默认值
    if len(cleaned) < 20:
        cleaned = "Clean studio background, product placed on a simple white or light gray surface, soft even professional studio lighting, commercial product photography"

    # 追加安全后缀
    cleaned += ", realistic commercial product photography, NO fantasy NO particles NO glow NO fog"

    logger.debug(f"[SANITIZE] Original: {bg_prompt[:80]}... → Cleaned: {cleaned[:80]}...")
    return cleaned


def _generate_gradient_bg(idx: int, size: tuple[int, int]) -> Image.Image:
    """Generate visually distinct gradient backgrounds using numpy (fast)."""
    w, h = size
    _GRADIENT_SCHEMES = [
        ((255, 255, 255), (235, 235, 240)),   # 0: 纯白渐变
        ((245, 235, 220), (200, 175, 145)),   # 1: 暖木桌感
        ((80, 80, 85), (30, 30, 35)),         # 2: 深色高端
        ((240, 220, 225), (215, 195, 205)),   # 3: 莫兰迪粉
        ((200, 220, 245), (235, 245, 255)),   # 4: 清新蓝
        ((240, 230, 215), (225, 210, 190)),   # 5: 暖米色
        ((215, 240, 225), (235, 250, 240)),   # 6: 薄荷绿
        ((220, 215, 230), (200, 195, 215)),   # 7: 高级灰紫
    ]
    top, bottom = _GRADIENT_SCHEMES[idx % len(_GRADIENT_SCHEMES)]
    gradient = np.linspace(0, 1, h).reshape(h, 1, 1)
    top_arr = np.array(top, dtype=np.float64).reshape(1, 1, 3)
    bot_arr = np.array(bottom, dtype=np.float64).reshape(1, 1, 3)
    arr = (top_arr + (bot_arr - top_arr) * gradient)
    arr = np.broadcast_to(arr, (h, w, 3)).astype(np.uint8)
    return Image.fromarray(arr, "RGB")


def _perceptual_hash(img: Image.Image, hash_size: int = 16) -> int:
    """计算感知哈希（pHash）用于检测相似图片。"""
    gray = img.convert("L").resize((hash_size, hash_size), Image.LANCZOS)
    pixels = list(gray.getdata())
    avg = sum(pixels) / len(pixels)
    return sum(1 << i for i, p in enumerate(pixels) if p > avg)


def _hamming_distance(h1: int, h2: int) -> int:
    """两个哈希值的汉明距离（越小越相似）。"""
    return bin(h1 ^ h2).count("1")


def _check_image_valid(img_path: str, min_size_kb: int = 20) -> bool:
    """检查生成的图片是否有效（非空、非纯色）。"""
    try:
        if not os.path.exists(img_path):
            return False
        if os.path.getsize(img_path) < min_size_kb * 1024:
            return False
        img = Image.open(img_path)
        gray = img.convert("L")
        arr = np.array(gray)
        if arr.std() < 5:
            return False
        return True
    except Exception:
        return False


def _parse_target_size(platform: str) -> tuple[int, int]:
    """Parse target image dimensions from platform string."""
    size_map = {
        "淘宝800×800": (800, 800),
        "天猫800×800": (800, 800),
        "京东800×800": (800, 800),
        "拼多多750×1000": (750, 1000),
        "抖音800×800": (800, 800),
        "小红书1242×1660": (1242, 1660),
        "快手800×800": (800, 800),
        "1688 750×1000": (750, 1000),
        "亚马逊1600×1600": (1600, 1600),
    }
    if platform in size_map:
        return size_map[platform]
    import re
    m = re.search(r"(\d+)[×xX](\d+)", platform)
    if m:
        return (int(m.group(1)), int(m.group(2)))
    return (800, 800)


def _resize_to_target(image: Image.Image, target_size: tuple[int, int]) -> Image.Image:
    """Resize and center-crop image to exact target dimensions."""
    tw, th = target_size
    img = image.copy()
    iw, ih = img.size
    scale = max(tw / iw, th / ih)
    new_w = int(iw * scale)
    new_h = int(ih * scale)
    img = img.resize((new_w, new_h), Image.LANCZOS)
    left = (new_w - tw) // 2
    top = (new_h - th) // 2
    img = img.crop((left, top, left + tw, top + th))
    return img


def _resolve_local_path(url_or_path: str) -> Optional[str]:
    """Convert a file:// URL or /api/files/ path to a local filesystem path."""
    if url_or_path.startswith("file://"):
        return url_or_path[7:]
    if url_or_path.startswith("/api/files/"):
        upload_dir = os.path.abspath(settings.UPLOAD_DIR)
        relative = url_or_path[len("/api/files/"):]
        return os.path.join(upload_dir, relative)
    return None


def _build_product_description(product_info: dict) -> str:
    """从产品分析结果构建详细的产品描述文本，用于文生图 prompt。"""
    parts = []

    name = product_info.get("product_name", "")
    category = product_info.get("category", "product")
    appearance = product_info.get("appearance", "")
    colors = product_info.get("colors", [])
    features = product_info.get("features", [])

    # 优先使用名称+品类
    if name and category:
        parts.append(f"{name} ({category})")
    elif name:
        parts.append(name)
    elif category:
        parts.append(category)

    # 颜色
    if colors:
        parts.append(f"in {' and '.join(colors[:3])} color")

    # 外观描述
    if appearance:
        parts.append(appearance)

    # 核心特征
    if features:
        parts.append(", ".join(features[:3]))

    desc = ", ".join(parts) if parts else "commercial product"
    return desc


async def download_image(url: str, save_dir: str) -> str:
    """Download image from URL (or copy from file://) and save locally."""
    import shutil
    os.makedirs(save_dir, exist_ok=True)
    filename = f"{uuid.uuid4()}.png"
    filepath = os.path.join(save_dir, filename)
    try:
        if url.startswith("file://"):
            local_path = url[7:]
            if os.path.exists(local_path):
                shutil.copy2(local_path, filepath)
                return filename
            else:
                logger.error(f"Local file not found: {local_path}")
                return ""

        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.get(url)
            if resp.status_code == 200:
                with open(filepath, "wb") as f:
                    f.write(resp.content)
                return filename
    except Exception as e:
        logger.error(f"Download image error: {e}")
    return ""


async def download_image_as_pil(url: str) -> Optional[Image.Image]:
    """Download image from URL (or load from file://) and return as PIL Image."""
    try:
        if url.startswith("file://"):
            local_path = url[7:]
            if os.path.exists(local_path):
                return Image.open(local_path)
            return None

        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.get(url)
            if resp.status_code == 200:
                return Image.open(io.BytesIO(resp.content))
    except Exception as e:
        logger.error(f"Download image as PIL error: {e}")
    return None


async def generate_main_images(
    provider: AIProvider,
    task_id: str,
    image_urls: list[str],
    selling_points: str,
    style: str,
    platform: str,
    progress_callback: Optional[Callable] = None,
    save_partial_fn: Optional[Callable] = None,
    product_info: dict = None,
) -> tuple[list[dict], dict]:
    """
    Generate main product images:
    - Image 1: White bg composite (product cutout on pure white, guaranteed fidelity)
    - Images 2-6: AI text-to-image with detailed product description + scene prompt
      (each image is a COMPLETE AI-generated photo, NOT cutout+background)
    """
    results = []
    save_dir = os.path.join("./generated", task_id, "main_images")
    os.makedirs(save_dir, exist_ok=True)

    # ── Step 1: Analyze product ──
    if product_info is None:
        if progress_callback:
            await progress_callback(5, "正在分析商品...")
        product_info = await provider.understand_product(image_urls, selling_points)
        if progress_callback:
            await progress_callback(15, "商品分析完成")

    # ── Step 2: Find local image & remove background (ONLY for white bg image 1) ──
    product_local_path = None
    for url in image_urls:
        local = _resolve_local_path(url)
        if local and os.path.exists(local):
            product_local_path = local
            break

    product_rgba = None
    if product_local_path:
        if progress_callback:
            await progress_callback(18, "正在抠图去背景（仅白底图需要）...")
        product_rgba = await remove_background(product_local_path)
        logger.info(f"[IMAGE_GEN] RGBA product ready, size={product_rgba.size}")
    else:
        logger.warning(f"[IMAGE_GEN] No local product image found! urls={image_urls}")

    if progress_callback:
        await progress_callback(22, "开始 AI 生成主图...")

    # ── Step 3: Generate images ──
    target_size = _parse_target_size(platform)
    logger.info(f"[IMAGE_GEN] Target size: {target_size} (platform={platform})")

    schemes = product_info.get("schemes", [])[:MAX_MAIN_IMAGES]
    num_schemes = len(schemes)
    logger.info(f"[IMAGE_GEN] Generating {num_schemes} images")

    # 构建产品文本描述 — 用于文生图 prompt
    product_desc = _build_product_description(product_info)
    logger.info(f"[IMAGE_GEN] Product description: {product_desc[:200]}")

    # ── Wanx 文生图尺寸映射 ──
    _WANX_SIZES = {"1024*1024", "720*1280", "1280*720"}
    tw, th = target_size
    if tw > th:
        wanx_size = "1280*720"
    elif th > tw:
        wanx_size = "720*1280"
    else:
        wanx_size = "1024*1024"

    # ────────────────────────────────────────────────────
    # 图1: 白底合成 — 产品100%保真，纯净白底
    # ────────────────────────────────────────────────────
    async def gen_white_bg_composite(scheme: dict):
        """图1: 白底合成 — 产品100%保真，居中大图，纯净白底无阴影。"""
        if product_rgba is None:
            logger.error("[IMAGE_GEN] No product RGBA for white bg composite")
            return None
        try:
            bg_image = Image.new("RGB", target_size, (255, 255, 255))
            clean_product = _clean_alpha_for_white_bg(product_rgba)
            composite = composite_with_product(
                product_rgba=clean_product,
                background_image=bg_image,
                text_overlay="",
                target_size=target_size,
                position="center",
                scale_factor=0.88,
                rotation=0,
                no_shadow=True,
            )
            out_filename = f"{uuid.uuid4()}.png"
            clean_filename = f"_clean_{out_filename}"
            out_path = os.path.join(save_dir, out_filename)
            clean_path = os.path.join(save_dir, clean_filename)
            composite.save(out_path, "PNG", quality=95)
            composite.save(clean_path, "PNG", quality=95)

            logger.info(f"[IMAGE_GEN] Scheme 1 (white bg composite) done: {out_filename}")
            return {
                "scheme_name": scheme.get("name", "白底图"),
                "style": "白底",
                "description": scheme.get("description", "纯白底产品主图"),
                "text_overlay": "",
                "url": f"/api/generated/{task_id}/main_images/{out_filename}",
                "clean_url": f"/api/generated/{task_id}/main_images/{clean_filename}",
                "original_url": "",
            }
        except Exception as e:
            logger.error(f"[IMAGE_GEN] White bg composite failed: {e}")
            return None

    # ────────────────────────────────────────────────────
    # 图2-6: Wanx 文生图 — 直接生成完整产品场景照
    # 不抠图、不合成，让 AI 从文本描述生成全新的产品照片
    # ────────────────────────────────────────────────────
    async def gen_text2img_scene(idx: int, scheme: dict):
        """图2-6: 用 Wanx 文生图直接生成完整产品场景照。"""
        try:
            # 获取 scheme 的 bg_prompt（Qwen-VL 分析时已生成，包含角度、场景、构图）
            bg_prompt = scheme.get("bg_prompt", "")
            if not bg_prompt:
                # 如果没有 bg_prompt，用默认场景
                _DEFAULT_SCENES = [
                    "Eye-level front-facing shot, product centered occupying 65 percent of frame, "
                    "clean solid light background, soft even studio lighting, commercial product photography",
                    "45-degree elevated angle, product placed on left side occupying 40 percent of frame, "
                    "realistic wooden desk with coffee cup and notebook, warm natural window light, lifestyle photography",
                    "Close-up three-quarter angle shot, product occupying 55 percent of frame, "
                    "shallow depth of field highlighting texture and details, neutral background, studio lighting",
                    "Three-quarter side view, product occupying 60 percent of frame showing side details, "
                    "clean white background, soft studio lighting from multiple directions",
                    "Front-facing shot, product centered occupying 65 percent of frame, "
                    "bold contrasting color background, professional studio lighting, eye-catching commercial photography",
                ]
                bg_prompt = _DEFAULT_SCENES[(idx - 1) % len(_DEFAULT_SCENES)]

            # 清理违禁词
            bg_prompt = _sanitize_bg_prompt(bg_prompt)

            # 组合：产品描述 + 场景描述 = 完整的文生图 prompt
            full_prompt = (
                f"{product_desc}, {bg_prompt}, "
                f"professional e-commerce product photography, ultra realistic, "
                f"product clearly visible and sharp, no text no watermark"
            )

            logger.info(f"[IMAGE_GEN] Scheme {idx+1} → text-to-image: {full_prompt[:150]}...")

            # 尝试 2 次（Wanx 偶尔也会超时）
            img_url = None
            for attempt in range(2):
                try:
                    img_url = await provider.generate_image(full_prompt, size=wanx_size)
                    if img_url:
                        break
                except Exception as e:
                    logger.warning(f"[IMAGE_GEN] Scheme {idx+1} attempt {attempt+1} error: {e}")
                if attempt == 0:
                    await asyncio.sleep(2)

            if img_url:
                img = await download_image_as_pil(img_url)
                if img:
                    # 调整到目标尺寸
                    if img.mode == "RGBA":
                        rgb_bg = Image.new("RGB", img.size, (255, 255, 255))
                        rgb_bg.paste(img, mask=img.split()[3])
                        img = rgb_bg
                    elif img.mode != "RGB":
                        img = img.convert("RGB")

                    img = _resize_to_target(img, target_size)

                    out_filename = f"{uuid.uuid4()}.png"
                    clean_filename = f"_clean_{out_filename}"
                    out_path = os.path.join(save_dir, out_filename)
                    clean_path = os.path.join(save_dir, clean_filename)
                    img.save(out_path, "PNG", quality=95)
                    img.save(clean_path, "PNG", quality=95)

                    logger.info(f"[IMAGE_GEN] Scheme {idx+1} text-to-image SUCCESS: {out_filename}")
                    return {
                        "scheme_name": scheme.get("name", f"方案{idx+1}"),
                        "style": scheme.get("style", ""),
                        "description": scheme.get("description", ""),
                        "text_overlay": "",
                        "url": f"/api/generated/{task_id}/main_images/{out_filename}",
                        "clean_url": f"/api/generated/{task_id}/main_images/{clean_filename}",
                        "original_url": img_url,
                    }

            # ── 最终回退：渐变背景 + 合成 ──
            logger.warning(f"[IMAGE_GEN] Scheme {idx+1} text-to-image failed, using gradient fallback")
            if product_rgba is not None:
                bg_image = _generate_gradient_bg(idx + 1, target_size)
                _FALLBACK_POSITIONS = ["left", "right", "center-bottom", "lower-center", "bottom-left"]
                _FALLBACK_SCALES = [0.72, 0.75, 0.58, 0.80, 0.65]
                _FALLBACK_ROTATIONS = [-12, 10, 20, -5, -15]
                fi = (idx - 1) % len(_FALLBACK_POSITIONS)

                composite = composite_with_product(
                    product_rgba=product_rgba,
                    background_image=bg_image,
                    text_overlay="",
                    target_size=target_size,
                    position=_FALLBACK_POSITIONS[fi],
                    scale_factor=_FALLBACK_SCALES[fi],
                    rotation=_FALLBACK_ROTATIONS[fi],
                )
                out_filename = f"{uuid.uuid4()}.png"
                clean_filename = f"_clean_{out_filename}"
                out_path = os.path.join(save_dir, out_filename)
                clean_path = os.path.join(save_dir, clean_filename)
                composite.save(out_path, "PNG", quality=95)
                composite.save(clean_path, "PNG", quality=95)
                return {
                    "scheme_name": scheme.get("name", f"方案{idx+1}"),
                    "style": scheme.get("style", ""),
                    "description": scheme.get("description", ""),
                    "text_overlay": "",
                    "url": f"/api/generated/{task_id}/main_images/{out_filename}",
                    "clean_url": f"/api/generated/{task_id}/main_images/{clean_filename}",
                    "original_url": "",
                }
            return None
        except Exception as e:
            logger.error(f"[IMAGE_GEN] Scheme {idx+1} error: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return None

    # ── 顺序生成所有图片 ──
    completed_count = [0]

    async def gen_with_progress(idx, scheme):
        if idx == 0:
            # 图1: 白底合成
            result = await gen_white_bg_composite(scheme)
        else:
            # 图2-6: 文生图场景
            if idx > 1:
                # 每张图之间等 2 秒，防 API 限流
                logger.info(f"[IMAGE_GEN] Waiting 2s before scheme {idx+1}...")
                await asyncio.sleep(2)
            result = await gen_text2img_scene(idx, scheme)

        if result:
            if save_partial_fn:
                await save_partial_fn(task_id, "main_images", result)
            completed_count[0] += 1
            if progress_callback:
                p = 20 + int(completed_count[0] / num_schemes * 40)
                await progress_callback(min(p, 60), f"主图 {completed_count[0]}/{num_schemes} 完成")
        return result

    gen_results = []
    for i, s in enumerate(schemes):
        r = await gen_with_progress(i, s)
        gen_results.append(r)

    for r in gen_results:
        if r and not isinstance(r, Exception):
            results.append(r)

    # ── 去重 — 移除感知哈希过于相似的图片（白底图豁免）──
    if len(results) > 1:
        try:
            hashes = []
            valid_results = []
            for r in results:
                is_white_bg = r.get("style", "") == "白底" or r.get("scheme_name", "") == "白底图"

                url = r.get("url", "")
                local_path = url.replace(f"/api/generated/", "./generated/")
                if not os.path.exists(local_path):
                    valid_results.append(r)
                    continue

                if not _check_image_valid(local_path):
                    logger.warning(f"[IMAGE_GEN] Skipping invalid/blank image: {url}")
                    continue

                img = Image.open(local_path)
                h = _perceptual_hash(img)

                if is_white_bg:
                    hashes.append(h)
                    valid_results.append(r)
                    continue

                is_dup = False
                for existing_h in hashes:
                    dist = _hamming_distance(h, existing_h)
                    if dist < 20:
                        logger.warning(f"[IMAGE_GEN] Duplicate detected (hamming={dist}): {r.get('scheme_name')}")
                        is_dup = True
                        break

                if not is_dup:
                    hashes.append(h)
                    valid_results.append(r)

            removed = len(results) - len(valid_results)
            if removed > 0:
                logger.warning(f"[IMAGE_GEN] Dedup: removed {removed} similar/invalid images, kept {len(valid_results)}")
            results = valid_results
        except Exception as e:
            logger.error(f"[IMAGE_GEN] Dedup check failed (non-fatal): {e}")

    if progress_callback:
        await progress_callback(65, f"主图 {len(results)}/{num_schemes} 生成完成")

    logger.warning(f"[IMAGE_GEN] Generated {len(results)}/{num_schemes} main images (after dedup)")

    if len(results) == 0:
        logger.warning("[IMAGE_GEN] All generation failed!")

    return results, product_info


async def generate_detail_pages(
    provider: AIProvider,
    task_id: str,
    product_info: dict,
    selling_points: str,
    progress_callback: Optional[Callable] = None,
    detail_modules: list[str] = None,
    detail_style: str = "modern",
    image_urls: list[str] = None,
    save_partial_fn: Optional[Callable] = None,
) -> list[dict]:
    """Generate detail page modules.

    Uses Wanx text-to-image for scene images (no Gemini dependency).
    """
    save_dir = os.path.join("./generated", task_id, "detail_pages")
    os.makedirs(save_dir, exist_ok=True)

    if detail_modules is None:
        detail_modules = ["hero", "selling_point", "params", "scene"]

    if progress_callback:
        await progress_callback(78, "正在规划详情页结构...")

    plan = await provider.plan_detail_page(
        product_info, selling_points,
        modules=detail_modules, style=detail_style,
    )
    modules = plan.get("modules", [])

    if progress_callback:
        await progress_callback(82, "详情页结构规划完成，开始生成图片...")

    # 构建产品文本描述
    product_desc = _build_product_description(product_info)

    image_modules = []
    results = []
    for idx, module in enumerate(modules):
        module_result = {
            "type": module.get("type", "selling_point"),
            "title": module.get("title", ""),
            "text_content": module.get("text_content", ""),
            "_idx": idx,
        }
        if module.get("type") == "params":
            module_result["params"] = module.get("params", [])
        elif module.get("prompt"):
            image_modules.append((idx, module, module_result))
        results.append(module_result)

    # ── 构图多样性：每个模块不同拍摄方式 ──
    _COMPOSITION_DIRECTIVES = [
        "COMPOSITION: Front-facing eye-level hero shot, product centered occupying 70% of frame, clean background, studio lighting, ",
        "COMPOSITION: Extreme close-up macro shot at 30-degree angle, focusing on product surface texture and material details, shallow depth of field, ",
        "COMPOSITION: 45-degree overhead angled shot, product on LEFT side occupying 40% of frame, lifestyle scene on wooden desk, warm natural lighting, ",
        "COMPOSITION: Side profile view showing product silhouette and thickness, product on RIGHT side, dramatic side lighting, clean background, ",
        "COMPOSITION: Top-down flat lay overhead bird's-eye view looking straight down, product in lower-right with accessories arranged around it, even soft lighting, ",
        "COMPOSITION: Low angle shot looking slightly upward at the product, product appears grand and prominent, elegant surface reflection, premium studio lighting, ",
        "COMPOSITION: Wide establishing shot, product small (30% of frame) in a beautiful real-world environment, natural ambient lighting, lifestyle context, ",
        "COMPOSITION: In-use lifestyle shot showing the product in its natural context, close-medium shot, warm natural lighting, ",
    ]

    if image_modules:
        # ── Wanx 尺寸 ──
        wanx_size = "1024*1024"

        async def gen_detail_image(idx: int, mod: dict, mod_result: dict, module_index: int):
            """生成单个详情页模块图片 — 用 Wanx 文生图。"""
            try:
                bg_prompt = _sanitize_bg_prompt(mod["prompt"])
                composition = _COMPOSITION_DIRECTIVES[module_index % len(_COMPOSITION_DIRECTIVES)]
                full_prompt = (
                    f"{product_desc}, {composition}{bg_prompt}, "
                    f"professional e-commerce product photography, ultra realistic, "
                    f"product clearly visible, no text no watermark"
                )

                logger.info(f"[IMAGE_GEN] Detail module {idx+1} (comp #{module_index}) → text-to-image: {full_prompt[:120]}...")

                # 尝试 2 次
                img_url = None
                for attempt in range(2):
                    try:
                        img_url = await provider.generate_image(full_prompt, size=wanx_size)
                        if img_url:
                            break
                    except Exception as e:
                        logger.warning(f"[IMAGE_GEN] Detail {idx+1} attempt {attempt+1} failed: {e}")
                    if attempt == 0:
                        await asyncio.sleep(2)

                if img_url:
                    scene_img = await download_image_as_pil(img_url)
                    if scene_img:
                        if scene_img.mode == "RGBA":
                            rgb_bg = Image.new("RGB", scene_img.size, (255, 255, 255))
                            rgb_bg.paste(scene_img, mask=scene_img.split()[3])
                            scene_img = rgb_bg
                        elif scene_img.mode != "RGB":
                            scene_img = scene_img.convert("RGB")

                        banner = compose_detail_banner(
                            product_image=scene_img,
                            title=mod.get("title", ""),
                            subtitle=mod.get("subtitle", ""),
                            text_content=mod.get("text_content", ""),
                            module_type=mod.get("type", "selling_point"),
                            banner_width=1024,
                        )
                        banner_filename = f"{uuid.uuid4()}.png"
                        banner_path = os.path.join(save_dir, banner_filename)
                        banner.save(banner_path, "PNG", quality=95)

                        mod_result["image_url"] = f"/api/generated/{task_id}/detail_pages/{banner_filename}"
                        mod_result["title"] = ""
                        mod_result["text_content"] = ""
                        logger.info(f"[IMAGE_GEN] Detail module {idx+1} banner done: {banner_filename}")
                        if save_partial_fn:
                            clean_result = {k: v for k, v in mod_result.items() if k != "_idx"}
                            await save_partial_fn(task_id, "detail_pages", clean_result)
                else:
                    logger.warning(f"[IMAGE_GEN] Detail module {idx+1} text-to-image failed")

            except Exception as e:
                logger.error(f"[IMAGE_GEN] Detail module {idx+1} error: {e}")
                import traceback
                logger.error(traceback.format_exc())
            return mod_result

        # 顺序执行 + 延迟，防限流
        for mi, (idx, mod, mr) in enumerate(image_modules):
            if mi > 0:
                logger.info(f"[IMAGE_GEN] Detail: waiting 2s before module {idx+1}...")
                await asyncio.sleep(2)
            await gen_detail_image(idx, mod, mr, mi)

    if progress_callback:
        await progress_callback(95, f"详情页 {len(modules)} 个模块生成完成")

    for r in results:
        r.pop("_idx", None)

    logger.info(f"[IMAGE_GEN] Generated {len(results)} detail page modules")
    return results
