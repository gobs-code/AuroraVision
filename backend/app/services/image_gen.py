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
from app.services.compositor import remove_background, composite_with_product, add_text_overlay
from app.config import get_settings

logger = logging.getLogger("image_gen")
settings = get_settings()

MAX_MAIN_IMAGES = 5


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
) -> tuple[list[dict], dict]:
    """
    Generate main product images using wanx-background-generation-v2.
    Pipeline:
      1. Analyze product with VL model
      2. Remove background ONCE → save as RGBA PNG
      3. Call wanx-background-generation-v2 x3 IN PARALLEL
         (API handles lighting, shadows, compositing natively)
      4. Download results + add text overlays
    """
    results = []
    save_dir = os.path.join("./generated", task_id, "main_images")
    os.makedirs(save_dir, exist_ok=True)

    # ── Step 1: Analyze product ──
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

    # Generate foreground edge image for better edge quality
    edge_filename = f"_fg_edge_{uuid.uuid4()}.png"
    edge_path = os.path.join(save_dir, edge_filename)
    fg_edge_path = await asyncio.to_thread(_generate_foreground_edge, product_rgba, edge_path)
    fg_edge_url = f"file://{os.path.abspath(fg_edge_path)}" if fg_edge_path else ""

    if progress_callback:
        await progress_callback(25, "抠图完成，正在 AI 生成背景...")

    # ── Step 3: Generate product scenes ──
    schemes = product_info.get("schemes", [])[:MAX_MAIN_IMAGES]
    num_schemes = len(schemes)

    # Decide which engine to use: Gemini Flash (primary) or Wanx (fallback)
    use_gemini = bool(settings.GEMINI_IMAGE_GEN_API_KEY)
    engine_name = "Gemini Flash" if use_gemini else "wanx-background-generation-v2"
    logger.info(f"[IMAGE_GEN] Generating {num_schemes} images with {engine_name}")

    # Per-style tuning for wanx fallback
    STYLE_PARAMS = {
        "简约": {"noise_level": 100, "ref_prompt_weight": 0.8},
        "场景": {"noise_level": 150, "ref_prompt_weight": 0.7},
        "轻奢": {"noise_level": 120, "ref_prompt_weight": 0.75},
        "渐变": {"noise_level": 80, "ref_prompt_weight": 0.85},
        "自然": {"noise_level": 150, "ref_prompt_weight": 0.7},
    }

    async def gen_one_gemini(idx: int, scheme: dict):
        """Generate a product scene using Gemini Flash Image Preview."""
        try:
            bg_prompt = scheme.get("bg_prompt", "") or scheme.get("prompt", "")
            if not bg_prompt:
                bg_prompt = "Clean pure white studio background with professional photography lighting, soft shadow"

            out_filename = f"{uuid.uuid4()}.png"
            out_path = os.path.join(save_dir, out_filename)

            logger.info(f"[IMAGE_GEN] Scheme {idx+1} → Gemini: {bg_prompt[:100]}...")

            saved = await provider.generate_product_scene(
                product_image_path=rgba_path,
                bg_prompt=bg_prompt,
                save_path=out_path,
            )

            if saved and os.path.exists(saved):
                text_overlay = scheme.get("text_overlay", "")
                if text_overlay:
                    img = Image.open(saved)
                    img = add_text_overlay(img, text_overlay)
                    img.save(saved, "PNG", quality=95)

                logger.info(f"[IMAGE_GEN] Scheme {idx+1} Gemini done: {out_filename}")
                return {
                    "scheme_name": scheme.get("name", f"方案{idx+1}"),
                    "style": scheme.get("style", ""),
                    "description": scheme.get("description", ""),
                    "text_overlay": text_overlay,
                    "url": f"/api/generated/{task_id}/main_images/{out_filename}",
                    "original_url": "",
                }

            logger.warning(f"[IMAGE_GEN] Scheme {idx+1} Gemini returned no image")
            return None
        except Exception as e:
            logger.error(f"[IMAGE_GEN] Scheme {idx+1} Gemini failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return None

    async def gen_one_wanx(idx: int, scheme: dict):
        """Generate a product scene using wanx-background-generation-v2 (fallback)."""
        try:
            bg_prompt = scheme.get("bg_prompt", "") or scheme.get("prompt", "")
            if not bg_prompt:
                bg_prompt = "Clean pure white studio background with professional photography lighting, soft shadow"

            scheme_style = scheme.get("style", "")
            style_params = STYLE_PARAMS.get(scheme_style, {"noise_level": 200, "ref_prompt_weight": 0.6})

            logger.info(f"[IMAGE_GEN] Scheme {idx+1} → wanx: {bg_prompt[:100]}... params={style_params}")

            urls = await provider.generate_background(
                base_image_url=rgba_file_url,
                ref_prompt=bg_prompt,
                n=1,
                foreground_edge_url=fg_edge_url,
                **style_params,
            )

            if urls and len(urls) > 0:
                result_url = urls[0]
                local_file = await download_image(result_url, save_dir)
                if local_file:
                    text_overlay = scheme.get("text_overlay", "")
                    if text_overlay:
                        filepath = os.path.join(save_dir, local_file)
                        img = Image.open(filepath)
                        img = add_text_overlay(img, text_overlay)
                        img.save(filepath, "PNG", quality=95)

                    logger.info(f"[IMAGE_GEN] Scheme {idx+1} wanx done: {local_file}")
                    return {
                        "scheme_name": scheme.get("name", f"方案{idx+1}"),
                        "style": scheme.get("style", ""),
                        "description": scheme.get("description", ""),
                        "text_overlay": text_overlay,
                        "url": f"/api/generated/{task_id}/main_images/{local_file}",
                        "original_url": result_url,
                    }

            logger.warning(f"[IMAGE_GEN] Scheme {idx+1} wanx returned no results")
            return None
        except Exception as e:
            logger.error(f"[IMAGE_GEN] Scheme {idx+1} wanx failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return None

    # Run all schemes in parallel with chosen engine
    if use_gemini:
        # Gemini: run 2 at a time to avoid rate limits (semaphore)
        sem = asyncio.Semaphore(2)
        async def gen_with_sem(idx, scheme):
            async with sem:
                result = await gen_one_gemini(idx, scheme)
                # If Gemini fails for this scheme, try wanx as per-scheme fallback
                if result is None:
                    logger.info(f"[IMAGE_GEN] Scheme {idx+1} falling back to wanx")
                    result = await gen_one_wanx(idx, scheme)
                return result
        bg_tasks = [gen_with_sem(i, s) for i, s in enumerate(schemes)]
    else:
        bg_tasks = [gen_one_wanx(i, s) for i, s in enumerate(schemes)]

    gen_results = await asyncio.gather(*bg_tasks, return_exceptions=True)

    for r in gen_results:
        if r and not isinstance(r, Exception):
            results.append(r)

    if progress_callback:
        await progress_callback(75, f"主图 {len(results)}/{num_schemes} 生成完成")

    logger.warning(f"[IMAGE_GEN] Generated {len(results)}/{num_schemes} images via {engine_name}")

    # ── Fallback: if all failed, try old composite approach ──
    if len(results) == 0:
        logger.warning("[IMAGE_GEN] All generation failed, falling back to composite approach...")
        return await _fallback_composite(
            provider, task_id, product_rgba, product_info,
            selling_points, style, platform, progress_callback, save_dir
        )

    # Clean up temp files
    for tmp in [rgba_path, edge_path]:
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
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

    async def gen_one(idx: int, scheme: dict):
        bg_prompt = scheme.get("bg_prompt", "") or scheme.get("prompt", "")
        if not bg_prompt:
            bg_prompt = "Clean pure white studio background with soft professional lighting"

        # Enhance prompt for better standalone background quality
        enhanced_prompt = f"{bg_prompt}, empty scene with no objects, no products, background only, ultra high resolution, 8K, professional commercial photography"

        bg_url = await provider.generate_image(enhanced_prompt, size=wanx_size)
        bg_image = None
        if bg_url:
            bg_image = await download_image_as_pil(bg_url)
        if bg_image is None:
            # Create a more sophisticated default background than plain white
            bg_image = Image.new("RGB", target_size, (248, 248, 250))

        text_overlay = scheme.get("text_overlay", "")

        composite = composite_with_product(
            product_rgba=product_rgba,
            background_image=bg_image,
            text_overlay=text_overlay,
            target_size=target_size,
            position="center",
        )

        filename = f"{uuid.uuid4()}.png"
        filepath = os.path.join(save_dir, filename)
        composite.save(filepath, "PNG", quality=95)

        return {
            "scheme_name": scheme.get("name", f"方案{idx+1}"),
            "style": scheme.get("style", ""),
            "description": scheme.get("description", ""),
            "text_overlay": text_overlay,
            "url": f"/api/generated/{task_id}/main_images/{filename}",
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
                return {
                    "scheme_name": scheme.get("name", f"方案{idx+1}"),
                    "style": scheme.get("style", ""),
                    "description": scheme.get("description", ""),
                    "text_overlay": scheme.get("text_overlay", ""),
                    "url": f"/api/generated/{task_id}/main_images/{local_file}",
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
) -> list[dict]:
    """Generate detail page modules with parallel image generation."""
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

    if image_modules:
        async def gen_detail_image(idx: int, mod: dict, mod_result: dict):
            url = await provider.generate_image(mod["prompt"], size="720*1280")
            if url:
                local_file = await download_image(url, save_dir)
                if local_file:
                    mod_result["image_url"] = f"/api/generated/{task_id}/detail_pages/{local_file}"
            return mod_result

        img_tasks = [gen_detail_image(idx, mod, mr) for idx, mod, mr in image_modules]
        await asyncio.gather(*img_tasks, return_exceptions=True)

    if progress_callback:
        await progress_callback(95, f"详情页 {len(modules)} 个模块生成完成")

    for r in results:
        r.pop("_idx", None)

    logger.info(f"[IMAGE_GEN] Generated {len(results)} detail page modules")
    return results
