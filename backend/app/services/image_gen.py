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
    """Generate visually distinct gradient backgrounds using numpy (fast).

    Each index produces a completely different color scheme.
    """
    w, h = size

    # 8 种完全不同的渐变方案：(上部颜色, 下部颜色)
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

    # 用 numpy 一次性生成渐变（比 putpixel 快 1000 倍）
    gradient = np.linspace(0, 1, h).reshape(h, 1, 1)  # (h, 1, 1)
    top_arr = np.array(top, dtype=np.float64).reshape(1, 1, 3)
    bot_arr = np.array(bottom, dtype=np.float64).reshape(1, 1, 3)
    arr = (top_arr + (bot_arr - top_arr) * gradient)  # (h, 1, 3)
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
        # 检查是否几乎纯色（标准差极低）
        gray = img.convert("L")
        arr = np.array(gray)
        if arr.std() < 5:  # 几乎纯白/纯黑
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
    # Custom format: "自定义800×800"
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

    # Scale to cover target area
    scale = max(tw / iw, th / ih)
    new_w = int(iw * scale)
    new_h = int(ih * scale)
    img = img.resize((new_w, new_h), Image.LANCZOS)

    # Center crop
    left = (new_w - tw) // 2
    top = (new_h - th) // 2
    img = img.crop((left, top, left + tw, top + th))
    return img


def _generate_foreground_edge(rgba_image: Image.Image, save_path: str) -> str:
    """Generate a foreground edge image from RGBA product image.

    Creates a white silhouette on black background that helps the
    wanx-background-generation-v2 API preserve product edges better.
    Returns the file path of the saved edge image.
    """
    try:
        # Extract alpha channel as the foreground mask
        alpha = rgba_image.split()[3]

        # Create edge detection using alpha channel
        # Dilate slightly then find the boundary
        arr = np.array(alpha)

        # Create a binary mask (foreground = white)
        mask = (arr > 128).astype(np.uint8) * 255

        # Convert to PIL for edge detection
        mask_img = Image.fromarray(mask, mode="L")

        # Apply edge detection: difference between dilated and original
        dilated = mask_img.filter(ImageFilter.MaxFilter(5))
        eroded = mask_img.filter(ImageFilter.MinFilter(3))

        # Edge = dilated - eroded (boundary pixels)
        dilated_arr = np.array(dilated).astype(np.int16)
        eroded_arr = np.array(eroded).astype(np.int16)
        edge_arr = np.clip(dilated_arr - eroded_arr, 0, 255).astype(np.uint8)

        # Create RGB edge image (white edges on black background)
        edge_img = Image.fromarray(edge_arr, mode="L").convert("RGB")
        edge_img.save(save_path, "PNG")
        logger.info(f"[IMAGE_GEN] Foreground edge saved: {save_path}")
        return save_path
    except Exception as e:
        logger.warning(f"[IMAGE_GEN] Edge generation failed: {e}, skipping foreground_edge")
        return ""


def _resolve_local_path(url_or_path: str) -> Optional[str]:
    """Convert a file:// URL or /api/files/ path to a local filesystem path."""
    if url_or_path.startswith("file://"):
        return url_or_path[7:]
    if url_or_path.startswith("/api/files/"):
        upload_dir = os.path.abspath(settings.UPLOAD_DIR)
        relative = url_or_path[len("/api/files/"):]
        return os.path.join(upload_dir, relative)
    return None


async def download_image(url: str, save_dir: str) -> str:
    """Download image from URL (or copy from file://) and save locally."""
    import shutil
    os.makedirs(save_dir, exist_ok=True)
    filename = f"{uuid.uuid4()}.png"
    filepath = os.path.join(save_dir, filename)
    try:
        # Handle file:// URLs (local files from Gemini provider)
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
    Generate main product images with incremental delivery.
    Each image is saved to DB immediately via save_partial_fn.
    """
    results = []
    save_dir = os.path.join("./generated", task_id, "main_images")
    os.makedirs(save_dir, exist_ok=True)

    # ── Step 1: Analyze product (skip if already provided by caller) ──
    if product_info is None:
        if progress_callback:
            await progress_callback(5, "正在分析商品...")
        product_info = await provider.understand_product(image_urls, selling_points)
        if progress_callback:
            await progress_callback(15, "商品分析完成")

    # ── Step 2: Find local image & remove background ──
    product_local_path = None
    for url in image_urls:
        local = _resolve_local_path(url)
        if local and os.path.exists(local):
            product_local_path = local
            break

    if not product_local_path:
        logger.error(f"[IMAGE_GEN] No local product image found! urls={image_urls}")
        return await _fallback_text_to_image(
            provider, task_id, image_urls, product_info,
            selling_points, style, platform, progress_callback, save_dir
        )

    if progress_callback:
        await progress_callback(18, "正在抠图去背景...")

    # Remove background once, save as RGBA PNG for the API
    product_rgba = await remove_background(product_local_path)
    rgba_filename = f"_product_rgba_{uuid.uuid4()}.png"
    rgba_path = os.path.join(save_dir, rgba_filename)
    product_rgba.save(rgba_path, "PNG")
    rgba_file_url = f"file://{os.path.abspath(rgba_path)}"
    logger.info(f"[IMAGE_GEN] RGBA product saved: {rgba_path}, size={product_rgba.size}")

    if progress_callback:
        await progress_callback(25, "抠图完成，正在 AI 生成场景图...")

    # ── Step 3: Generate product scenes with Gemini Flash ──
    target_size = _parse_target_size(platform)
    logger.info(f"[IMAGE_GEN] Target size: {target_size} (platform={platform})")

    schemes = product_info.get("schemes", [])[:MAX_MAIN_IMAGES]
    num_schemes = len(schemes)
    logger.info(f"[IMAGE_GEN] Generating {num_schemes} images with Gemini Flash")

    # 构建产品身份描述，传给 Gemini 让它知道产品是什么
    product_category = product_info.get("category", "商品")
    product_name = product_info.get("product_name", "")
    product_appearance = product_info.get("appearance", "")
    product_identity = f"{product_category}"
    if product_name:
        product_identity += f" ({product_name})"
    if product_appearance:
        product_identity += f" — {product_appearance}"

    # ── 6 种完全不同的主图方案 ──
    # 图1: 白底合成（产品保真，电商标配）
    # 图2-6: AI 完整场景生成（generate_product_scene，产品角度/构图/场景完全不同）
    _SCENE_PROMPTS = [
        # idx=1: 45度木桌生活场景
        "ANGLE: 45-degree overhead view. SCENE: Product placed naturally on a warm oak wood desk surface near a window, "
        "soft natural daylight from the left, a coffee cup and notebook partially visible in the background, "
        "cozy indoor lifestyle photography, shallow depth of field",
        # idx=2: 正面特写大理石台面
        "ANGLE: Straight-on eye-level close-up. SCENE: Product prominently displayed on a dark black marble countertop, "
        "dramatic single spotlight from the upper right creating elegant shadows, luxury premium feel, "
        "the product fills 60% of the frame, high-end commercial photography",
        # idx=3: 俯视平铺
        "ANGLE: Top-down bird's-eye flat-lay looking straight down. SCENE: Product arranged artistically on a clean light gray linen fabric, "
        "surrounded by small decorative props (a leaf, a ribbon, a small card), even soft diffused daylight, "
        "minimal editorial flat-lay photography, the product is in the center-left area",
        # idx=4: 低角度仰拍
        "ANGLE: Low angle shot looking slightly upward. SCENE: Product standing upright on a smooth concrete surface, "
        "appears grand and prominent against a clean minimal background, cool neutral gray tones, "
        "subtle surface reflection below the product, architectural interior lighting from above",
        # idx=5: 生活使用场景
        "ANGLE: Natural candid perspective. SCENE: Product in a real-life usage context — on a bedside table, kitchen counter, "
        "or work desk depending on the product type. Warm ambient lighting, other everyday objects around it, "
        "lifestyle photography showing the product in its natural environment, storytelling composition",
    ]

    async def gen_white_bg_composite(scheme: dict):
        """图1: 白底合成 — 产品100%保真，居中大图，纯净白底无阴影无残影。"""
        try:
            # 纯白画布
            bg_image = Image.new("RGB", target_size, (255, 255, 255))

            # 清理抠图残留的半透明阴影/倒影像素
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

    async def _try_ai_scene(idx: int, prompt: str) -> Optional[str]:
        """尝试 AI 场景生成，带重试和延迟。返回保存路径或 None。"""
        MAX_RETRIES = 2
        for attempt in range(MAX_RETRIES):
            try:
                scene_path = os.path.join(save_dir, f"_scene_{uuid.uuid4()}.png")
                saved = await provider.generate_product_scene_creative(
                    product_image_path=rgba_path,
                    bg_prompt=prompt,
                    save_path=scene_path,
                    product_identity=product_identity,
                )
                if saved and os.path.exists(saved):
                    return saved
                logger.warning(f"[IMAGE_GEN] Scheme {idx+1} attempt {attempt+1} returned empty")
            except Exception as e:
                logger.warning(f"[IMAGE_GEN] Scheme {idx+1} attempt {attempt+1} error: {e}")

            if attempt < MAX_RETRIES - 1:
                wait = 8 * (attempt + 1)  # 8s, 16s
                logger.info(f"[IMAGE_GEN] Waiting {wait}s before retry...")
                await asyncio.sleep(wait)
        return None

    def _save_scene_result(scene_img: Image.Image, idx: int, scheme: dict) -> dict:
        """保存AI场景图并返回结果 dict。"""
        if scene_img.mode == "RGBA":
            rgb_bg = Image.new("RGB", scene_img.size, (255, 255, 255))
            rgb_bg.paste(scene_img, mask=scene_img.split()[3])
            scene_img = rgb_bg
        elif scene_img.mode != "RGB":
            scene_img = scene_img.convert("RGB")

        scene_img = _resize_to_target(scene_img, target_size)

        out_filename = f"{uuid.uuid4()}.png"
        clean_filename = f"_clean_{out_filename}"
        out_path = os.path.join(save_dir, out_filename)
        clean_path = os.path.join(save_dir, clean_filename)
        scene_img.save(out_path, "PNG", quality=95)
        scene_img.save(clean_path, "PNG", quality=95)

        return {
            "scheme_name": scheme.get("name", f"方案{idx+1}"),
            "style": scheme.get("style", ""),
            "description": scheme.get("description", ""),
            "text_overlay": "",
            "url": f"/api/generated/{task_id}/main_images/{out_filename}",
            "clean_url": f"/api/generated/{task_id}/main_images/{clean_filename}",
            "original_url": "",
        }

    async def gen_ai_scene(idx: int, scheme: dict):
        """图2-6: AI 完整场景生成 — 带重试 + 延迟防限流。"""
        try:
            scene_prompt_base = _SCENE_PROMPTS[(idx - 1) % len(_SCENE_PROMPTS)]
            scheme_desc = scheme.get("description", "")
            scheme_bg = scheme.get("bg_prompt", "")

            full_prompt = (
                f"{scene_prompt_base}. "
                f"Product context: {product_identity}. "
                f"Style direction: {scheme_desc}. "
                f"Background reference: {scheme_bg}. "
                f"CRITICAL: This is a {product_category} — show it naturally in the scene, "
                f"realistic commercial product photography, NO fantasy, NO particles, NO glow, NO sci-fi"
            )

            logger.info(f"[IMAGE_GEN] Scheme {idx+1} → AI scene: {full_prompt[:100]}...")

            saved = await _try_ai_scene(idx, full_prompt)

            if saved:
                scene_img = Image.open(saved)
                result = _save_scene_result(scene_img, idx, scheme)
                try:
                    os.remove(saved)
                except Exception:
                    pass
                logger.info(f"[IMAGE_GEN] Scheme {idx+1} AI scene SUCCESS")
                return result

            # ── 回退：用 Wanx 生成背景图 + 合成（比纯渐变好看很多）──
            logger.warning(f"[IMAGE_GEN] Scheme {idx+1} AI scene failed after retries, trying Wanx bg...")
            _FALLBACK_BG_PROMPTS = [
                "Warm oak wood desk surface, natural daylight, lifestyle photography, no objects",
                "Dark marble countertop, dramatic spotlight, luxury commercial photography, empty surface",
                "Light gray linen fabric, soft diffused daylight, flat-lay editorial, empty background",
                "Smooth concrete surface, industrial minimal, cool gray tones, empty scene",
                "Dusty rose pink wall and surface, Morandi palette, warm lighting, empty background",
            ]
            _FALLBACK_POSITIONS = ["left", "right", "center-bottom", "lower-center", "bottom-left"]
            _FALLBACK_SCALES = [0.72, 0.75, 0.58, 0.80, 0.65]
            _FALLBACK_ROTATIONS = [-12, 10, 20, -5, -15]
            fi = (idx - 1) % len(_FALLBACK_POSITIONS)

            bg_prompt = _FALLBACK_BG_PROMPTS[fi]
            bg_url = await provider.generate_image(
                f"{bg_prompt}, background only, real photo",
                size=f"{target_size[0]}*{target_size[1]}"
            )
            bg_image = None
            if bg_url:
                bg_image = await download_image_as_pil(bg_url)
            if bg_image is None:
                bg_image = _generate_gradient_bg(idx + 1, target_size)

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

        except Exception as e:
            logger.error(f"[IMAGE_GEN] Scheme {idx+1} AI scene error: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return None

    # ── 图1: 白底合成（快速，产品保真） ──
    # ── 图2-6: AI完整场景生成（顺序+延迟防限流）──
    completed_count = [0]

    async def gen_with_progress(idx, scheme):
        if idx == 0:
            result = await gen_white_bg_composite(scheme)
        else:
            # 每张图之间等 5 秒，防止 API 限流
            if idx > 1:
                logger.info(f"[IMAGE_GEN] Waiting 5s before scheme {idx+1} (rate limit prevention)...")
                await asyncio.sleep(5)
            result = await gen_ai_scene(idx, scheme)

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

    # ── Step 4: 去重 — 移除感知哈希过于相似的图片（白底图豁免）──
    if len(results) > 1:
        try:
            hashes = []
            valid_results = []
            for r in results:
                # 白底图是平台硬性要求，不参与去重
                is_white_bg = r.get("style", "") == "白底" or r.get("scheme_name", "") == "白底图"

                # 从 URL 解析本地路径
                url = r.get("url", "")
                local_path = url.replace(f"/api/generated/", "./generated/")
                if not os.path.exists(local_path):
                    valid_results.append(r)
                    continue

                # 检查图片有效性（白底图也需要有效性检查）
                if not _check_image_valid(local_path):
                    logger.warning(f"[IMAGE_GEN] Skipping invalid/blank image: {url}")
                    continue

                img = Image.open(local_path)
                h = _perceptual_hash(img)

                # 白底图跳过相似度检查，直接保留
                if is_white_bg:
                    hashes.append(h)
                    valid_results.append(r)
                    logger.info(f"[IMAGE_GEN] White background image kept (skip dedup): {r.get('scheme_name')}")
                    continue

                # 检查与已保留图片的相似度
                is_dup = False
                for existing_h in hashes:
                    dist = _hamming_distance(h, existing_h)
                    if dist < 20:  # 汉明距离 < 20 才认为几乎一模一样（放宽阈值，避免误删）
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

    logger.warning(f"[IMAGE_GEN] Generated {len(results)}/{num_schemes} images via Gemini Flash (after dedup)")

    # ── Fallback: if all failed, try old composite approach ──
    if len(results) == 0:
        logger.warning("[IMAGE_GEN] All generation failed, falling back to composite approach...")
        return await _fallback_composite(
            provider, task_id, product_rgba, product_info,
            selling_points, style, platform, progress_callback, save_dir
        )

    # Clean up temp files
    try:
        if os.path.exists(rgba_path):
            os.remove(rgba_path)
    except Exception:
        pass

    return results, product_info


async def _fallback_composite(
    provider, task_id, product_rgba, product_info,
    selling_points, style, platform, progress_callback, save_dir
):
    """Fallback: generate backgrounds with Wanx text-to-image, then composite.

    Improved version with:
    - Higher resolution background generation (1024x1024)
    - Better prompts that explicitly describe "background only, no product"
    - Gaussian blur on background edges for more natural blending
    - Improved shadow and reflection effects
    """
    logger.warning("[IMAGE_GEN] Using fallback composite approach (improved)")
    results = []

    target_size = (1024, 1024)
    wanx_size = "1024*1024"
    schemes = product_info.get("schemes", [])[:MAX_MAIN_IMAGES]

    # Reuse layout configs from main generation
    _FALLBACK_LAYOUTS = [
        {"bg": "Pure white studio background, clean white surface, soft studio lighting",
         "position": "center", "scale": 0.92, "rotation": 0},
        {"bg": "Warm oak wood desk surface, natural daylight from window, lifestyle",
         "position": "left", "scale": 0.75, "rotation": -15},
        {"bg": "Dark marble countertop with white veins, moody spotlight, luxury",
         "position": "right", "scale": 0.78, "rotation": 8},
        {"bg": "Light gray linen fabric surface, soft diffused daylight, flat-lay",
         "position": "bottom-right", "scale": 0.60, "rotation": 25},
        {"bg": "Concrete cement surface, industrial minimal, cool gray, overhead light",
         "position": "lower-center", "scale": 0.95, "rotation": 0},
        {"bg": "Dusty rose pink wall and surface, Morandi palette, soft warm lighting",
         "position": "bottom-left", "scale": 0.65, "rotation": -10},
    ]

    async def gen_one(idx: int, scheme: dict):
        layout = _FALLBACK_LAYOUTS[idx % len(_FALLBACK_LAYOUTS)]
        enhanced_prompt = (
            f"{layout['bg']}, empty scene with no objects, no products, background only, "
            f"ultra high resolution, professional commercial photography, real photo"
        )

        bg_url = await provider.generate_image(enhanced_prompt, size=wanx_size)
        bg_image = None
        if bg_url:
            bg_image = await download_image_as_pil(bg_url)
        if bg_image is None:
            bg_image = _generate_gradient_bg(idx, target_size)

        text_overlay = scheme.get("text_overlay", "")

        # Varied composite — different position, scale, rotation per image
        composite = composite_with_product(
            product_rgba=product_rgba,
            background_image=bg_image,
            text_overlay="",
            target_size=target_size,
            position=layout["position"],
            scale_factor=layout["scale"],
            rotation=layout["rotation"],
        )

        filename = f"{uuid.uuid4()}.png"
        clean_filename = f"_clean_{filename}"
        filepath = os.path.join(save_dir, filename)
        clean_filepath = os.path.join(save_dir, clean_filename)
        composite.save(filepath, "PNG", quality=95)
        composite.save(clean_filepath, "PNG", quality=95)

        return {
            "scheme_name": scheme.get("name", f"方案{idx+1}"),
            "style": scheme.get("style", ""),
            "description": scheme.get("description", ""),
            "text_overlay": text_overlay,
            "url": f"/api/generated/{task_id}/main_images/{filename}",
            "clean_url": f"/api/generated/{task_id}/main_images/{clean_filename}",
            "original_url": bg_url or "",
        }

    tasks = [gen_one(i, s) for i, s in enumerate(schemes)]
    gen_results = await asyncio.gather(*tasks, return_exceptions=True)

    for r in gen_results:
        if r and not isinstance(r, Exception):
            results.append(r)

    if progress_callback:
        await progress_callback(75, f"主图 {len(results)}/{len(schemes)} 合成完成")

    return results, product_info


async def _fallback_text_to_image(
    provider, task_id, image_urls, product_info,
    selling_points, style, platform, progress_callback, save_dir
):
    """Fallback: pure text-to-image when no local image is available."""
    logger.warning("[IMAGE_GEN] Using fallback text-to-image (no local product image)")
    results = []

    size_map = {
        "淘宝800×800": "1024*1024",
        "拼多多750×1000": "720*1280",
        "自定义": "1024*1024",
    }
    size = size_map.get(platform, "1024*1024")
    schemes = product_info.get("schemes", [])[:MAX_MAIN_IMAGES]

    async def gen_one(idx: int, scheme: dict):
        prompt = scheme.get("bg_prompt", "") or scheme.get("prompt", "")
        if style:
            prompt += f", {style} style"
        url = await provider.generate_image(prompt, size=size)
        if url:
            local_file = await download_image(url, save_dir)
            if local_file:
                img_url = f"/api/generated/{task_id}/main_images/{local_file}"
                return {
                    "scheme_name": scheme.get("name", f"方案{idx+1}"),
                    "style": scheme.get("style", ""),
                    "description": scheme.get("description", ""),
                    "text_overlay": scheme.get("text_overlay", ""),
                    "url": img_url,
                    "clean_url": img_url,
                    "original_url": url,
                }
        return None

    tasks = [gen_one(i, s) for i, s in enumerate(schemes)]
    gen_results = await asyncio.gather(*tasks, return_exceptions=True)

    for idx, r in enumerate(gen_results):
        if r and not isinstance(r, Exception):
            results.append(r)
            if progress_callback:
                progress = 25 + int((idx + 1) / len(schemes) * 50)
                await progress_callback(min(progress, 75), f"主图 {idx+1}/{len(schemes)} 生成完成")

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
    """Generate detail page modules with Gemini Flash image generation."""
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
        await progress_callback(82, "详情页结构规划完成，开始并行生成图片...")

    # Prepare product RGBA image for Gemini
    rgba_path = None
    if image_urls:
        for url in image_urls:
            local = _resolve_local_path(url)
            if local and os.path.exists(local):
                product_rgba = await remove_background(local)
                rgba_filename = f"_detail_rgba_{uuid.uuid4()}.png"
                rgba_path = os.path.join(save_dir, rgba_filename)
                product_rgba.save(rgba_path, "PNG")
                logger.info(f"[IMAGE_GEN] Detail RGBA product saved: {rgba_path}")
                break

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

    # 产品身份描述
    detail_product_identity = ""
    if product_info:
        cat = product_info.get("category", "")
        pname = product_info.get("product_name", "")
        detail_product_identity = f"{cat} ({pname})" if pname else cat

    # ── 构图多样性：每个模块强制使用不同的拍摄方式 ──
    _COMPOSITION_DIRECTIVES = [
        # idx=0: hero — 正面全景大图
        "COMPOSITION: Front-facing eye-level hero shot, product centered occupying 70% of frame, clean background with generous negative space, studio lighting, ",
        # idx=1: 近景特写质感
        "COMPOSITION: Extreme close-up macro shot at 30-degree angle, focusing on product surface texture and material details, shallow depth of field f/2.0, only a portion of the product visible filling the frame, ",
        # idx=2: 45度俯拍生活场景
        "COMPOSITION: 45-degree overhead angled shot, product placed on the LEFT side occupying 40% of frame, lifestyle scene with props on a wooden desk surface, warm natural window lighting from the left, ",
        # idx=3: 侧面轮廓
        "COMPOSITION: Side profile view showing product silhouette and thickness, product on the RIGHT side of frame, dramatic side lighting creating depth and shadow, clean minimal background, ",
        # idx=4: 俯视平铺
        "COMPOSITION: Top-down flat lay overhead bird's-eye view looking straight down, product in lower-right area with accessories/props arranged artistically around it, even soft lighting eliminating shadows, ",
        # idx=5: 低角度仰拍
        "COMPOSITION: Low angle shot looking slightly upward at the product, product appears grand and prominent, placed slightly left of center, elegant surface reflection below, premium studio lighting from above, ",
        # idx=6: 环境大景
        "COMPOSITION: Wide establishing shot, product small (30% of frame) placed in a beautiful real-world environment, environmental storytelling, natural ambient lighting, lifestyle context, ",
        # idx=7: 手持/使用中
        "COMPOSITION: In-use lifestyle shot with a human hand interacting with the product, close-medium shot, warm natural lighting, real-world context showing product being actively used, ",
    ]

    if image_modules and rgba_path:
        async def gen_detail_image(idx: int, mod: dict, mod_result: dict, module_index: int):
            """生成单个详情页模块图片 — 用 creative 方法，带重试。"""
            try:
                bg_prompt = _sanitize_bg_prompt(mod["prompt"])
                composition = _COMPOSITION_DIRECTIVES[module_index % len(_COMPOSITION_DIRECTIVES)]
                bg_prompt = f"{composition}{bg_prompt}"

                logger.info(f"[IMAGE_GEN] Detail module {idx+1} (comp #{module_index}) → creative scene: {bg_prompt[:100]}...")

                # 尝试 creative 方法（2次重试）
                saved = None
                for attempt in range(2):
                    try:
                        scene_path = os.path.join(save_dir, f"_scene_{uuid.uuid4()}.png")
                        saved = await provider.generate_product_scene_creative(
                            product_image_path=rgba_path,
                            bg_prompt=bg_prompt,
                            save_path=scene_path,
                            product_identity=detail_product_identity,
                        )
                        if saved and os.path.exists(saved):
                            break
                        saved = None
                    except Exception as e:
                        logger.warning(f"[IMAGE_GEN] Detail {idx+1} attempt {attempt+1} failed: {e}")
                        saved = None
                    if attempt == 0:
                        await asyncio.sleep(8)

                if saved and os.path.exists(saved):
                    scene_img = Image.open(saved)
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

                    try:
                        os.remove(saved)
                    except Exception:
                        pass

                    mod_result["image_url"] = f"/api/generated/{task_id}/detail_pages/{banner_filename}"
                    mod_result["title"] = ""
                    mod_result["text_content"] = ""
                    logger.info(f"[IMAGE_GEN] Detail module {idx+1} banner done: {banner_filename}")
                    if save_partial_fn:
                        clean_result = {k: v for k, v in mod_result.items() if k != "_idx"}
                        await save_partial_fn(task_id, "detail_pages", clean_result)
                else:
                    logger.warning(f"[IMAGE_GEN] Detail module {idx+1} all attempts failed")

            except Exception as e:
                logger.error(f"[IMAGE_GEN] Detail module {idx+1} error: {e}")
                import traceback
                logger.error(traceback.format_exc())
            return mod_result

        # 顺序执行 + 延迟，防止 API 限流
        for mi, (idx, mod, mr) in enumerate(image_modules):
            if mi > 0:
                logger.info(f"[IMAGE_GEN] Detail: waiting 5s before module {idx+1}...")
                await asyncio.sleep(5)
            await gen_detail_image(idx, mod, mr, mi)

    elif image_modules:
        logger.warning("[IMAGE_GEN] No product image available for detail page Gemini generation")

    # Clean up temp RGBA
    if rgba_path:
        try:
            if os.path.exists(rgba_path):
                os.remove(rgba_path)
        except Exception:
            pass

    if progress_callback:
        await progress_callback(95, f"详情页 {len(modules)} 个模块生成完成")

    for r in results:
        r.pop("_idx", None)

    logger.info(f"[IMAGE_GEN] Generated {len(results)} detail page modules via Gemini Flash")
    return results
