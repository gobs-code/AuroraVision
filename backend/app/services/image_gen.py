import os
import asyncio
import logging
import httpx
import uuid
import io
from PIL import Image
from typing import Optional, Callable
from app.services.ai_provider import AIProvider
from app.services.compositor import remove_background, composite_with_product
from app.config import get_settings

logger = logging.getLogger("image_gen")
settings = get_settings()

MAX_MAIN_IMAGES = 3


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
    """Download image from URL and save locally."""
    os.makedirs(save_dir, exist_ok=True)
    filename = f"{uuid.uuid4()}.png"
    filepath = os.path.join(save_dir, filename)
    try:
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
    """Download image from URL and return as PIL Image."""
    try:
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
    Generate main product images using composite approach.
    Optimized pipeline:
      1. Analyze product with VL model
      2. Remove background ONCE
      3. Generate 3 AI backgrounds IN PARALLEL
      4. Composite all 3 IN PARALLEL
    """
    results = []
    save_dir = os.path.join("./generated", task_id, "main_images")
    os.makedirs(save_dir, exist_ok=True)

    # ── Step 1: Analyze product (VL API call) ──
    if progress_callback:
        await progress_callback(5, "正在分析商品...")

    # Run VL analysis in parallel with finding local path
    product_info = await provider.understand_product(image_urls, selling_points)

    if progress_callback:
        await progress_callback(15, "商品分析完成")

    # ── Step 2: Find local product image ──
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

    # ── Step 3: Remove background ONCE (reuse for all 3) ──
    if progress_callback:
        await progress_callback(18, "正在抠图去背景...")

    product_rgba = await remove_background(product_local_path)
    logger.info(f"[IMAGE_GEN] Background removed once, size={product_rgba.size}")

    if progress_callback:
        await progress_callback(25, "抠图完成，正在生成背景...")

    # ── Step 4: Determine sizes ──
    size_map = {
        "淘宝800×800": (1024, 1024),
        "拼多多750×1000": (750, 1000),
        "自定义": (1024, 1024),
    }
    wanx_size_map = {
        "淘宝800×800": "1024*1024",
        "拼多多750×1000": "720*1280",
        "自定义": "1024*1024",
    }
    target_size = size_map.get(platform, (1024, 1024))
    wanx_size = wanx_size_map.get(platform, "1024*1024")

    schemes = product_info.get("schemes", [])[:MAX_MAIN_IMAGES]
    num_schemes = len(schemes)
    positions = ["center", "center", "center-bottom"]

    # ── Step 5: Generate ALL backgrounds IN PARALLEL ──
    async def gen_background(idx: int, scheme: dict):
        bg_prompt = scheme.get("bg_prompt", "") or scheme.get("prompt", "")
        if not bg_prompt:
            bg_prompt = "Clean white studio background with soft lighting"
        logger.info(f"[IMAGE_GEN] Scheme {idx+1} generating background: {bg_prompt[:100]}...")
        bg_url = await provider.generate_image(bg_prompt, size=wanx_size)
        if bg_url:
            bg_img = await download_image_as_pil(bg_url)
            if bg_img:
                return idx, bg_img, bg_url
        return idx, None, ""

    bg_tasks = [gen_background(i, s) for i, s in enumerate(schemes)]
    bg_results = await asyncio.gather(*bg_tasks, return_exceptions=True)

    if progress_callback:
        await progress_callback(60, "背景生成完成，正在合成...")

    # ── Step 6: Composite ALL IN PARALLEL (CPU-bound but fast with Pillow) ──
    async def do_composite(idx: int, bg_image: Optional[Image.Image], bg_url: str, scheme: dict):
        try:
            bg = bg_image if bg_image else Image.new("RGB", target_size, (255, 255, 255))
            position = positions[idx] if idx < len(positions) else "center"
            text_overlay = scheme.get("text_overlay", "")

            # Use the pre-processed product_rgba (no rembg call!)
            composite = composite_with_product(
                product_rgba=product_rgba,
                background_image=bg,
                text_overlay=text_overlay,
                target_size=target_size,
                position=position,
            )

            filename = f"{uuid.uuid4()}.png"
            filepath = os.path.join(save_dir, filename)
            composite.save(filepath, "PNG", quality=95)
            logger.info(f"[IMAGE_GEN] Scheme {idx+1} composite saved: {filepath}")

            return {
                "scheme_name": scheme.get("name", f"方案{idx+1}"),
                "style": scheme.get("style", ""),
                "description": scheme.get("description", ""),
                "text_overlay": text_overlay,
                "url": f"/api/generated/{task_id}/main_images/{filename}",
                "original_url": bg_url,
            }
        except Exception as e:
            logger.error(f"[IMAGE_GEN] Scheme {idx+1} composite failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return None

    composite_tasks = []
    for r in bg_results:
        if isinstance(r, Exception):
            logger.error(f"[IMAGE_GEN] Background generation exception: {r}")
            continue
        idx, bg_img, bg_url = r
        composite_tasks.append(do_composite(idx, bg_img, bg_url, schemes[idx]))

    comp_results = await asyncio.gather(*composite_tasks, return_exceptions=True)

    for r in comp_results:
        if r and not isinstance(r, Exception):
            results.append(r)

    if progress_callback:
        await progress_callback(75, f"主图 {len(results)}/{num_schemes} 合成完成")

    logger.warning(f"[IMAGE_GEN] Generated {len(results)}/{num_schemes} composite main images")

    # Fall back if all failed
    if len(results) == 0:
        logger.warning("[IMAGE_GEN] ALL composites failed! Falling back to text-to-image...")
        return await _fallback_text_to_image(
            provider, task_id, image_urls, product_info,
            selling_points, style, platform, progress_callback, save_dir
        )

    return results, product_info


async def _fallback_text_to_image(
    provider, task_id, image_urls, product_info,
    selling_points, style, platform, progress_callback, save_dir
):
    """Fallback: old pure text-to-image approach when no local image available."""
    logger.warning("[IMAGE_GEN] Using fallback text-to-image (no local product image)")
    results = []

    size_map = {
        "淘宝800×800": "1024*1024",
        "拼多多750×1000": "720*1280",
        "自定义": "1024*1024",
    }
    size = size_map.get(platform, "1024*1024")
    schemes = product_info.get("schemes", [])[:MAX_MAIN_IMAGES]

    # Generate all images in parallel
    async def gen_one_fallback(idx: int, scheme: dict):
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

    tasks = [gen_one_fallback(i, s) for i, s in enumerate(schemes)]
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
) -> list[dict]:
    """Generate detail page modules with parallel image generation."""
    save_dir = os.path.join("./generated", task_id, "detail_pages")
    os.makedirs(save_dir, exist_ok=True)

    if progress_callback:
        await progress_callback(78, "正在规划详情页结构...")

    plan = await provider.plan_detail_page(product_info, selling_points)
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

    # Generate ALL detail images in parallel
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
