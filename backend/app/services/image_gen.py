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
    r'\bsky\b', r'\bclouds?\b', r'\bsunset\b', r'\bsunrise\b', r'\bhorizon\b',
    r'\bcosmic\b', r'\bspace\b', r'\bnebula\b', r'\bgalaxy\b', r'\bstars?\b',
    r'\bocean\b', r'\bmountain\b', r'\bforest\b', r'\baurora\b', r'\brainbow\b',
    r'\bparticles?\b', r'\bsparkles?\b', r'\bglitter\b', r'\bgolden\s+dust\b',
    r'\bbokeh\b', r'\blens\s+flares?\b', r'\blight\s+rays?\b', r'\blight\s+beams?\b',
    r'\bglow(?:ing)?\b', r'\bhalo\b', r'\bshimmer(?:ing)?\b', r'\bglint(?:ing)?\b',
    r'\btwinkl(?:e|ing)\b', r'\bfloa?ting\s+(?:light|orb|particle)\b',
    r'\bfog\b', r'\bmist\b', r'\bsmoke\b', r'\bhaze\b', r'\bvolumetric\b',
    r'\bfantasy\b', r'\bsci[\-\s]?fi\b', r'\bsurreal\b', r'\bdreamlike\b',
    r'\bdreamy\b', r'\bmagical\b', r'\bethereal\b', r'\bmystical\b',
    r'\bcyberpunk\b', r'\bfuturistic\b', r'\bneon\b', r'\bholographic\b',
    r'\bdramatic\s+(?:light|cinema)\w*\b', r'\bcinematic\s+light\w*\b',
    r'\bvolumetric\s+light\w*\b', r'\bgod\s*rays?\b',
]
_FORBIDDEN_PATTERN = _re.compile('|'.join(_FORBIDDEN_BG_WORDS), _re.IGNORECASE)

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
    """清理 bg_prompt 中的违禁元素。"""
    if not bg_prompt:
        return bg_prompt
    cleaned = bg_prompt
    for phrase in _FORBIDDEN_PHRASES:
        cleaned = _re.sub(_re.escape(phrase), '', cleaned, flags=_re.IGNORECASE)
    cleaned = _FORBIDDEN_PATTERN.sub('', cleaned)
    cleaned = _re.sub(r',\s*,', ',', cleaned)
    cleaned = _re.sub(r'\s{2,}', ' ', cleaned)
    cleaned = cleaned.strip(' ,')
    if len(cleaned) < 20:
        cleaned = "Clean studio background, product on simple white or light gray surface, soft even professional studio lighting, commercial product photography"
    cleaned += ", realistic commercial product photography, NO fantasy NO particles NO glow NO fog"
    return cleaned


def _generate_gradient_bg(idx: int, size: tuple[int, int]) -> Image.Image:
    """Generate visually distinct gradient backgrounds."""
    w, h = size
    _GRADIENT_SCHEMES = [
        ((255, 255, 255), (235, 235, 240)),
        ((245, 235, 220), (200, 175, 145)),
        ((80, 80, 85), (30, 30, 35)),
        ((240, 220, 225), (215, 195, 205)),
        ((200, 220, 245), (235, 245, 255)),
        ((240, 230, 215), (225, 210, 190)),
        ((215, 240, 225), (235, 250, 240)),
        ((220, 215, 230), (200, 195, 215)),
    ]
    top, bottom = _GRADIENT_SCHEMES[idx % len(_GRADIENT_SCHEMES)]
    gradient = np.linspace(0, 1, h).reshape(h, 1, 1)
    top_arr = np.array(top, dtype=np.float64).reshape(1, 1, 3)
    bot_arr = np.array(bottom, dtype=np.float64).reshape(1, 1, 3)
    arr = (top_arr + (bot_arr - top_arr) * gradient)
    arr = np.broadcast_to(arr, (h, w, 3)).astype(np.uint8)
    return Image.fromarray(arr, "RGB")


def _perceptual_hash(img: Image.Image, hash_size: int = 16) -> int:
    gray = img.convert("L").resize((hash_size, hash_size), Image.LANCZOS)
    pixels = list(gray.getdata())
    avg = sum(pixels) / len(pixels)
    return sum(1 << i for i, p in enumerate(pixels) if p > avg)


def _hamming_distance(h1: int, h2: int) -> int:
    return bin(h1 ^ h2).count("1")


def _check_image_valid(img_path: str, min_size_kb: int = 20) -> bool:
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


def _generate_foreground_edge(rgba_image: Image.Image, save_path: str) -> str:
    """Generate a foreground edge image from RGBA product image."""
    try:
        alpha = rgba_image.split()[3]
        arr = np.array(alpha)
        mask = (arr > 128).astype(np.uint8) * 255
        mask_img = Image.fromarray(mask, mode="L")
        dilated = mask_img.filter(ImageFilter.MaxFilter(5))
        eroded = mask_img.filter(ImageFilter.MinFilter(3))
        dilated_arr = np.array(dilated).astype(np.int16)
        eroded_arr = np.array(eroded).astype(np.int16)
        edge_arr = np.clip(dilated_arr - eroded_arr, 0, 255).astype(np.uint8)
        edge_img = Image.fromarray(edge_arr, mode="L").convert("RGB")
        edge_img.save(save_path, "PNG")
        return save_path
    except Exception as e:
        logger.warning(f"[IMAGE_GEN] Edge generation failed: {e}")
        return ""


def _resolve_local_path(url_or_path: str) -> Optional[str]:
    if url_or_path.startswith("file://"):
        return url_or_path[7:]
    if url_or_path.startswith("/api/files/"):
        upload_dir = os.path.abspath(settings.UPLOAD_DIR)
        relative = url_or_path[len("/api/files/"):]
        return os.path.join(upload_dir, relative)
    return None


async def download_image(url: str, save_dir: str) -> str:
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
    - Images 2-6: AI scene generation with priority:
      1. Google Gemini official API (图生图, different angles)
      2. Gemini proxy (vectorengine.ai)
      3. Wanx background replacement (产品保真, 背景不同)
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

    # ── Step 2: Find local image & remove background ──
    product_local_path = None
    for url in image_urls:
        local = _resolve_local_path(url)
        if local and os.path.exists(local):
            product_local_path = local
            break

    if not product_local_path:
        logger.error(f"[IMAGE_GEN] No local product image found! urls={image_urls}")
        return [], product_info

    if progress_callback:
        await progress_callback(18, "正在抠图去背景...")

    product_rgba = await remove_background(product_local_path)
    rgba_filename = f"_product_rgba_{uuid.uuid4()}.png"
    rgba_path = os.path.join(save_dir, rgba_filename)
    product_rgba.save(rgba_path, "PNG")
    rgba_file_url = f"file://{os.path.abspath(rgba_path)}"
    logger.info(f"[IMAGE_GEN] RGBA product saved: {rgba_path}, size={product_rgba.size}")

    if progress_callback:
        await progress_callback(25, "抠图完成，正在 AI 生成场景图...")

    # ── Step 3: Generate images ──
    target_size = _parse_target_size(platform)
    schemes = product_info.get("schemes", [])[:MAX_MAIN_IMAGES]
    num_schemes = len(schemes)

    # 构建产品身份描述
    product_category = product_info.get("category", "商品")
    product_name = product_info.get("product_name", "")
    product_appearance = product_info.get("appearance", "")
    product_identity = f"{product_category}"
    if product_name:
        product_identity += f" ({product_name})"
    if product_appearance:
        product_identity += f" — {product_appearance}"

    # ── 检测可用的图片生成 API ──
    has_google_gemini = bool(settings.GOOGLE_GEMINI_API_KEY)
    has_gemini_proxy = bool(settings.GEMINI_IMAGE_GEN_API_KEY)
    logger.info(f"[IMAGE_GEN] Available APIs: Google Gemini={has_google_gemini}, "
                f"Gemini proxy={has_gemini_proxy}, Wanx background=True")

    # ────────────────────────────────────────────────────
    # 图1: 白底合成 — 产品100%保真
    # ────────────────────────────────────────────────────
    async def gen_white_bg_composite(scheme: dict):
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
            logger.info(f"[IMAGE_GEN] Scheme 1 (white bg composite) done")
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
    # 图2-6: AI 场景生成（优先 Gemini 图生图 → 备选 Wanx 换背景）
    # ────────────────────────────────────────────────────
    async def _try_gemini_scene(prompt: str) -> Optional[str]:
        """尝试用 Gemini 图生图生成场景（Google 官方 API 或 proxy）。"""
        scene_path = os.path.join(save_dir, f"_scene_{uuid.uuid4()}.png")

        # 方法 1: Google Gemini 官方 API（直连）
        if has_google_gemini:
            try:
                saved = await provider.generate_product_scene_google_gemini(
                    product_image_path=product_local_path,  # 原图，非抠图
                    bg_prompt=prompt,
                    save_path=scene_path,
                    product_identity=product_identity,
                )
                if saved and os.path.exists(saved):
                    logger.info(f"[IMAGE_GEN] Google Gemini scene SUCCESS")
                    return saved
            except Exception as e:
                logger.warning(f"[IMAGE_GEN] Google Gemini failed: {e}")

        # 方法 2: Gemini proxy (vectorengine.ai)
        if has_gemini_proxy:
            try:
                saved = await provider.generate_product_scene_creative(
                    product_image_path=rgba_path,
                    bg_prompt=prompt,
                    save_path=scene_path,
                    product_identity=product_identity,
                )
                if saved and os.path.exists(saved):
                    logger.info(f"[IMAGE_GEN] Gemini proxy scene SUCCESS")
                    return saved
            except Exception as e:
                logger.warning(f"[IMAGE_GEN] Gemini proxy failed: {e}")

        return None

    async def gen_ai_scene(idx: int, scheme: dict):
        """图2-6: AI 场景生成，带多级回退。"""
        try:
            # 使用 scheme 的 bg_prompt（Qwen-VL 分析生成，包含角度和场景）
            bg_prompt = scheme.get("bg_prompt", "")
            if not bg_prompt:
                _DEFAULT_SCENES = [
                    "45-degree overhead view, product on warm oak wood desk, natural daylight, coffee cup nearby, cozy lifestyle",
                    "Straight-on eye-level, product on white marble countertop, soft even studio lighting, clean luxury feel",
                    "Top-down flat-lay, product on light gray linen fabric, small decorative props, soft even daylight, editorial style",
                    "Slight side angle 30 degrees, product on light gray wood surface, soft window light, Scandinavian minimal",
                    "Natural perspective, product on clean white desk with laptop and plant, warm daylight, lifestyle storytelling",
                ]
                bg_prompt = _DEFAULT_SCENES[(idx - 1) % len(_DEFAULT_SCENES)]

            bg_prompt = _sanitize_bg_prompt(bg_prompt)
            logger.info(f"[IMAGE_GEN] Scheme {idx+1} → trying Gemini scene: {bg_prompt[:100]}...")

            # ── 尝试 Gemini 图生图（2 次重试）──
            for attempt in range(2):
                saved = await _try_gemini_scene(bg_prompt)
                if saved:
                    scene_img = Image.open(saved)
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

                    try:
                        os.remove(saved)
                    except Exception:
                        pass

                    logger.info(f"[IMAGE_GEN] Scheme {idx+1} Gemini scene SUCCESS")
                    return {
                        "scheme_name": scheme.get("name", f"方案{idx+1}"),
                        "style": scheme.get("style", ""),
                        "description": scheme.get("description", ""),
                        "text_overlay": "",
                        "url": f"/api/generated/{task_id}/main_images/{out_filename}",
                        "clean_url": f"/api/generated/{task_id}/main_images/{clean_filename}",
                        "original_url": "",
                    }

                if attempt == 0:
                    logger.info(f"[IMAGE_GEN] Scheme {idx+1} retrying in 3s...")
                    await asyncio.sleep(3)

            # ── 回退: Wanx 背景替换（产品保真但角度不变）──
            logger.warning(f"[IMAGE_GEN] Scheme {idx+1} Gemini failed, trying Wanx background replacement...")

            _FALLBACK_BG_PROMPTS = [
                "Warm oak wood desk surface, natural daylight, lifestyle photography, no objects",
                "White marble countertop with subtle gray veins, soft even studio lighting, empty surface",
                "Light gray linen fabric, soft diffused daylight, flat-lay editorial, empty background",
                "Light gray painted wood surface, soft window light, Scandinavian style, empty scene",
                "Clean white desk surface with subtle warm tones, natural daylight, empty background",
            ]
            _FALLBACK_POSITIONS = ["left", "right", "center-bottom", "lower-center", "bottom-left"]
            _FALLBACK_SCALES = [0.72, 0.75, 0.58, 0.80, 0.65]
            _FALLBACK_ROTATIONS = [-12, 10, 20, -5, -15]
            fi = (idx - 1) % len(_FALLBACK_POSITIONS)

            # 尝试 Wanx 生成背景图
            fb_prompt = _FALLBACK_BG_PROMPTS[fi]
            bg_url = await provider.generate_image(
                f"{fb_prompt}, background only, real photo",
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
                "original_url": bg_url or "",
            }

        except Exception as e:
            logger.error(f"[IMAGE_GEN] Scheme {idx+1} error: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return None

    # ── 顺序生成 ──
    completed_count = [0]

    async def gen_with_progress(idx, scheme):
        if idx == 0:
            result = await gen_white_bg_composite(scheme)
        else:
            if idx > 1:
                logger.info(f"[IMAGE_GEN] Waiting 2s before scheme {idx+1}...")
                await asyncio.sleep(2)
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

    # ── 去重 ──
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
                    logger.warning(f"[IMAGE_GEN] Skipping invalid image: {url}")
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
                        logger.warning(f"[IMAGE_GEN] Duplicate (hamming={dist}): {r.get('scheme_name')}")
                        is_dup = True
                        break
                if not is_dup:
                    hashes.append(h)
                    valid_results.append(r)
            removed = len(results) - len(valid_results)
            if removed > 0:
                logger.warning(f"[IMAGE_GEN] Dedup: removed {removed}, kept {len(valid_results)}")
            results = valid_results
        except Exception as e:
            logger.error(f"[IMAGE_GEN] Dedup failed (non-fatal): {e}")

    if progress_callback:
        await progress_callback(65, f"主图 {len(results)}/{num_schemes} 生成完成")

    logger.warning(f"[IMAGE_GEN] Generated {len(results)}/{num_schemes} main images")

    # Clean up temp
    try:
        if os.path.exists(rgba_path):
            os.remove(rgba_path)
    except Exception:
        pass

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
    """Generate detail page modules with Gemini or Wanx background generation."""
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

    # Prepare product images
    product_local_path = None
    rgba_path = None
    product_rgba = None
    if image_urls:
        for url in image_urls:
            local = _resolve_local_path(url)
            if local and os.path.exists(local):
                product_local_path = local
                product_rgba = await remove_background(local)
                rgba_filename = f"_detail_rgba_{uuid.uuid4()}.png"
                rgba_path = os.path.join(save_dir, rgba_filename)
                product_rgba.save(rgba_path, "PNG")
                break

    # 产品身份描述
    product_identity = ""
    if product_info:
        cat = product_info.get("category", "")
        pname = product_info.get("product_name", "")
        product_identity = f"{cat} ({pname})" if pname else cat

    has_google_gemini = bool(settings.GOOGLE_GEMINI_API_KEY)
    has_gemini_proxy = bool(settings.GEMINI_IMAGE_GEN_API_KEY)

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

    _COMPOSITION_DIRECTIVES = [
        "COMPOSITION: Front-facing eye-level hero shot, product centered occupying 70% of frame, clean background, ",
        "COMPOSITION: Extreme close-up macro shot at 30-degree angle, focusing on surface texture, shallow depth of field, ",
        "COMPOSITION: 45-degree overhead angled shot, product on LEFT side, lifestyle scene on desk, warm lighting, ",
        "COMPOSITION: Side profile view showing silhouette and thickness, product on RIGHT, dramatic side lighting, ",
        "COMPOSITION: Top-down flat lay, product in lower-right with accessories around it, even soft lighting, ",
        "COMPOSITION: Low angle shot looking slightly upward, product appears grand, elegant reflection, premium lighting, ",
        "COMPOSITION: Wide shot, product small (30%) in real-world environment, natural ambient lighting, ",
        "COMPOSITION: In-use lifestyle shot, close-medium, warm natural lighting, real-world context, ",
    ]

    if image_modules and (product_local_path or rgba_path):
        async def gen_detail_image(idx: int, mod: dict, mod_result: dict, module_index: int):
            try:
                bg_prompt = _sanitize_bg_prompt(mod["prompt"])
                composition = _COMPOSITION_DIRECTIVES[module_index % len(_COMPOSITION_DIRECTIVES)]
                full_prompt = f"{composition}{bg_prompt}"

                logger.info(f"[IMAGE_GEN] Detail {idx+1} → {full_prompt[:100]}...")

                scene_img = None

                # 尝试 Gemini 图生图
                scene_path = os.path.join(save_dir, f"_scene_{uuid.uuid4()}.png")

                if has_google_gemini and product_local_path:
                    try:
                        saved = await provider.generate_product_scene_google_gemini(
                            product_image_path=product_local_path,
                            bg_prompt=full_prompt,
                            save_path=scene_path,
                            product_identity=product_identity,
                        )
                        if saved and os.path.exists(saved):
                            scene_img = Image.open(saved)
                            try:
                                os.remove(saved)
                            except Exception:
                                pass
                    except Exception as e:
                        logger.warning(f"[IMAGE_GEN] Detail {idx+1} Google Gemini failed: {e}")

                if scene_img is None and has_gemini_proxy and rgba_path:
                    try:
                        saved = await provider.generate_product_scene_creative(
                            product_image_path=rgba_path,
                            bg_prompt=full_prompt,
                            save_path=scene_path,
                            product_identity=product_identity,
                        )
                        if saved and os.path.exists(saved):
                            scene_img = Image.open(saved)
                            try:
                                os.remove(saved)
                            except Exception:
                                pass
                    except Exception as e:
                        logger.warning(f"[IMAGE_GEN] Detail {idx+1} Gemini proxy failed: {e}")

                # Wanx 背景替换回退
                if scene_img is None and product_rgba is not None:
                    logger.info(f"[IMAGE_GEN] Detail {idx+1} using Wanx background fallback")
                    bg_url = await provider.generate_image(
                        f"{bg_prompt}, background only, empty surface, real photo",
                        size="1024*1024"
                    )
                    bg_image = None
                    if bg_url:
                        bg_image = await download_image_as_pil(bg_url)
                    if bg_image is None:
                        bg_image = _generate_gradient_bg(module_index + 1, (1024, 1024))

                    scene_img = composite_with_product(
                        product_rgba=product_rgba,
                        background_image=bg_image,
                        text_overlay="",
                        target_size=(1024, 1024),
                        position="center",
                        scale_factor=0.7,
                        rotation=0,
                    )

                if scene_img is not None:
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
                    logger.info(f"[IMAGE_GEN] Detail {idx+1} done: {banner_filename}")
                    if save_partial_fn:
                        clean_result = {k: v for k, v in mod_result.items() if k != "_idx"}
                        await save_partial_fn(task_id, "detail_pages", clean_result)
                else:
                    logger.warning(f"[IMAGE_GEN] Detail {idx+1} all methods failed")

            except Exception as e:
                logger.error(f"[IMAGE_GEN] Detail {idx+1} error: {e}")
                import traceback
                logger.error(traceback.format_exc())
            return mod_result

        for mi, (idx, mod, mr) in enumerate(image_modules):
            if mi > 0:
                await asyncio.sleep(2)
            await gen_detail_image(idx, mod, mr, mi)

    # Clean up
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

    logger.info(f"[IMAGE_GEN] Generated {len(results)} detail page modules")
    return results
