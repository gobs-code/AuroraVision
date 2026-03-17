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
from app.services.prompt_engine import prompt_engine
from app.services.quality_critic import quality_critic
from app.config import get_settings

logger = logging.getLogger("image_gen")
settings = get_settings()

# 质检重试配置
MAX_RETRY_PER_SCHEME = 2  # 每个方案最多重试次数
QUALITY_THRESHOLD = 0.65  # 默认质量阈值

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
    """增强版图片有效性检查：文件大小 + 颜色方差 + 边缘密度 + 前景面积。"""
    try:
        if not os.path.exists(img_path):
            return False
        if os.path.getsize(img_path) < min_size_kb * 1024:
            return False
        img = Image.open(img_path)
        gray = img.convert("L")
        arr = np.array(gray)

        # 1. 基础颜色方差
        if arr.std() < 5:
            logger.debug(f"[DEDUP] Invalid: std too low ({arr.std():.1f})")
            return False

        # 2. 边缘密度检查
        edge_img = gray.filter(ImageFilter.FIND_EDGES)
        edge_arr = np.array(edge_img)
        edge_density = (edge_arr > 25).mean()
        if edge_density < 0.01:
            logger.debug(f"[DEDUP] Invalid: edge density too low ({edge_density:.4f})")
            return False

        # 3. 颜色直方图检查 — 单色占比不能过高
        hist = np.array(gray.histogram(), dtype=np.float32)
        hist_norm = hist / hist.sum()
        if hist_norm.max() > 0.7:
            logger.debug(f"[DEDUP] Invalid: dominant color too high ({hist_norm.max():.2f})")
            return False

        return True
    except Exception:
        return False


def _color_histogram_distance(img1: Image.Image, img2: Image.Image) -> float:
    """计算两张图的颜色直方图距离 (0=相同, 1=完全不同)。"""
    try:
        h1 = np.array(img1.convert("RGB").resize((64, 64)).histogram(), dtype=np.float32)
        h2 = np.array(img2.convert("RGB").resize((64, 64)).histogram(), dtype=np.float32)
        h1 /= h1.sum() + 1e-10
        h2 /= h2.sum() + 1e-10
        # Bhattacharyya distance
        return 1.0 - float(np.sqrt(h1 * h2).sum())
    except Exception:
        return 1.0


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
    - Images 2-6: AI scene generation with Wanx background replacement (产品保真, 背景不同)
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

    logger.info(f"[IMAGE_GEN] Using Wanx background generation as primary")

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
    # 图2-6: 即梦图生图 — 原图+prompt 直接生成
    # ────────────────────────────────────────────────────
    from app.services.volcengine_image import generate_image_jimeng

    async def gen_ai_scene(idx: int, scheme: dict):
        """图2-6: 即梦图生图 + PromptEngine精修 + QualityCritic质检重试。"""
        try:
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

            # ── PromptEngine 精修: 按风格/平台/品类优化 prompt ──
            refined_prompt = prompt_engine.refine_prompt(
                raw_bg_prompt=bg_prompt,
                style=style,
                platform=platform,
                category=product_category,
                scheme_index=idx,
            )
            logger.info(
                f"[IMAGE_GEN] Scheme {idx+1} refined prompt ({len(refined_prompt)} chars): "
                f"{refined_prompt[:120]}..."
            )

            # ── 质检重试循环 ──
            threshold = prompt_engine.get_quality_threshold(
                category=product_category, style=style
            )
            best_result = None
            best_score = -1.0
            current_prompt = refined_prompt

            for attempt in range(1 + MAX_RETRY_PER_SCHEME):
                scene_path = os.path.join(save_dir, f"_scene_{uuid.uuid4()}.png")
                saved = await generate_image_jimeng(
                    image_path=product_local_path,
                    prompt=current_prompt,
                    save_path=scene_path,
                    scale=0.5,
                    width=target_size[0],
                    height=target_size[1],
                )

                if not saved:
                    logger.warning(f"[IMAGE_GEN] Scheme {idx+1} attempt {attempt+1} Jimeng failed")
                    break  # API 失败直接退出重试

                # 保存为最终图片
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

                # ── QualityCritic 评分 ──
                try:
                    critic_result = await quality_critic.score_image(
                        generated_path=out_path,
                        original_path=product_local_path,
                        scheme=scheme,
                        style=style,
                        category=product_category,
                    )
                    score = critic_result["score"]
                    logger.info(
                        f"[IMAGE_GEN] Scheme {idx+1} attempt {attempt+1}: "
                        f"score={score:.2f} (threshold={threshold:.2f})"
                    )

                    if score > best_score:
                        best_score = score
                        best_result = {
                            "out_filename": out_filename,
                            "clean_filename": clean_filename,
                        }

                    if score >= threshold:
                        # 质量合格，直接使用
                        break

                    # 质量不合格，用 retry_hint 改进 prompt
                    retry_hint = critic_result.get("retry_hint", "")
                    if retry_hint and attempt < MAX_RETRY_PER_SCHEME:
                        current_prompt = f"{refined_prompt}. IMPROVEMENT: {retry_hint}"
                        logger.info(
                            f"[IMAGE_GEN] Scheme {idx+1} retrying with hint: {retry_hint[:80]}"
                        )
                    else:
                        break  # 没有改进建议或已达最大重试

                except Exception as e:
                    logger.warning(f"[IMAGE_GEN] Critic failed (non-blocking): {e}")
                    best_result = {
                        "out_filename": out_filename,
                        "clean_filename": clean_filename,
                    }
                    break  # 质检失败不阻塞，使用当前结果

            # ── 使用最佳结果 ──
            if best_result:
                logger.info(
                    f"[IMAGE_GEN] Scheme {idx+1} Jimeng i2i SUCCESS "
                    f"(best_score={best_score:.2f})"
                )
                return {
                    "scheme_name": scheme.get("name", f"方案{idx+1}"),
                    "style": scheme.get("style", ""),
                    "description": scheme.get("description", ""),
                    "text_overlay": "",
                    "url": f"/api/generated/{task_id}/main_images/{best_result['out_filename']}",
                    "clean_url": f"/api/generated/{task_id}/main_images/{best_result['clean_filename']}",
                    "original_url": "",
                }

            # ── 回退: 渐变背景 + 合成 ──
            logger.warning(f"[IMAGE_GEN] Scheme {idx+1} Jimeng failed, using gradient fallback")
            bg_image = _generate_gradient_bg(idx + 1, target_size)

            composite = composite_with_product(
                product_rgba=product_rgba,
                background_image=bg_image,
                text_overlay="",
                target_size=target_size,
                position="center",
                scale_factor=0.75,
                rotation=0,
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
                for ei, existing_h in enumerate(hashes):
                    # 感知哈希距离
                    hamming = _hamming_distance(h, existing_h)
                    if hamming < 20:
                        logger.warning(
                            f"[IMAGE_GEN] Duplicate (hamming={hamming}): "
                            f"{r.get('scheme_name')}"
                        )
                        is_dup = True
                        break
                    # 颜色直方图距离（补充检查）
                    if hamming < 40:
                        existing_path = valid_results[ei].get("url", "").replace(
                            "/api/generated/", "./generated/"
                        )
                        if os.path.exists(existing_path):
                            try:
                                existing_img = Image.open(existing_path)
                                color_dist = _color_histogram_distance(img, existing_img)
                                if color_dist < 0.05:
                                    logger.warning(
                                        f"[IMAGE_GEN] Color-similar "
                                        f"(hamming={hamming}, color_dist={color_dist:.3f}): "
                                        f"{r.get('scheme_name')}"
                                    )
                                    is_dup = True
                                    break
                            except Exception:
                                pass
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
    """Generate detail page modules with Jimeng i2i."""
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

    from app.services.volcengine_image import generate_image_jimeng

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

                # 即梦图生图：原图 + prompt → 直接生成
                if product_local_path:
                    scene_path = os.path.join(save_dir, f"_scene_{uuid.uuid4()}.png")
                    try:
                        saved = await generate_image_jimeng(
                            image_path=product_local_path,
                            prompt=full_prompt,
                            save_path=scene_path,
                            scale=0.5,
                            width=1024,
                            height=1024,
                        )
                        if saved and os.path.exists(saved):
                            scene_img = Image.open(saved)
                            try:
                                os.remove(saved)
                            except Exception:
                                pass
                    except Exception as e:
                        logger.warning(f"[IMAGE_GEN] Detail {idx+1} Jimeng i2i failed: {e}")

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
