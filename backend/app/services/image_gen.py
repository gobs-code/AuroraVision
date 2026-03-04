import os
import asyncio
import logging
import httpx
import uuid
import io
from PIL import Image
from typing import Optional, Callable
from app.services.ai_provider import AIProvider
from app.services.compositor import create_composite_main_image
from app.config import get_settings

logger = logging.getLogger("image_gen")
settings = get_settings()

# Max images to generate (fewer = faster)
MAX_MAIN_IMAGES = 3


def _resolve_local_path(url_or_path: str) -> Optional[str]:
    """Convert a file:// URL or /api/files/ path to a local filesystem path."""
    if url_or_path.startswith("file://"):
        return url_or_path[7:]  # strip file://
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
    Generate main product images using composite approach:
    1. Analyze product with VL model
    2. Remove background from product image
    3. Generate AI backgrounds
    4. Composite product onto backgrounds
    5. Add text overlays
    """
    results = []
    save_dir = os.path.join("./generated", task_id, "main_images")
    os.makedirs(save_dir, exist_ok=True)

    # Step 1: Product understanding
    if progress_callback:
        await progress_callback(10, "正在分析商品...")

    product_info = await provider.understand_product(image_urls, selling_points)

    if progress_callback:
        await progress_callback(20, "商品分析完成，正在抠图去背景...")

    # Step 2: Find the first local product image for compositing
    product_local_path = None
    for url in image_urls:
        local = _resolve_local_path(url)
        if local and os.path.exists(local):
            product_local_path = local
            break

    if not product_local_path:
        logger.error(f"[IMAGE_GEN] No local product image found! urls={image_urls}")
        # Fall back to old text-to-image approach
        return await _fallback_text_to_image(
            provider, task_id, image_urls, product_info,
            selling_points, style, platform, progress_callback, save_dir
        )

    logger.info(f"[IMAGE_GEN] Using product image for compositing: {product_local_path}")

    # Step 3: Determine image size based on platform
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

    # Step 4: Generate backgrounds + composite for each scheme
    schemes = product_info.get("schemes", [])[:MAX_MAIN_IMAGES]
    num_schemes = len(schemes)
    logger.info(f"[IMAGE_GEN] Generating {num_schemes} composite main images")

    positions = ["center", "center", "center-bottom"]

    async def gen_one(idx: int, scheme: dict):
        try:
            bg_prompt = scheme.get("bg_prompt", "") or scheme.get("prompt", "")
            # Ensure it's a background-only prompt
            if not bg_prompt:
                bg_prompt = "Clean white studio background with soft lighting"

            logger.info(f"[IMAGE_GEN] Scheme {idx+1} generating background: {bg_prompt[:150]}...")

            # Generate background with Wanx
            bg_url = await provider.generate_image(bg_prompt, size=wanx_size)

            if not bg_url:
                logger.warning(f"[IMAGE_GEN] Scheme {idx+1} background generation failed, using white bg")
                bg_image = Image.new("RGB", target_size, (255, 255, 255))
            else:
                bg_image = await download_image_as_pil(bg_url)
                if bg_image is None:
                    bg_image = Image.new("RGB", target_size, (255, 255, 255))

            # Composite product on background
            position = positions[idx] if idx < len(positions) else "center"
            text_overlay = scheme.get("text_overlay", "")

            composite = await create_composite_main_image(
                product_image_path=product_local_path,
                background_image=bg_image,
                text_overlay=text_overlay,
                target_size=target_size,
                position=position,
            )

            # Save result
            filename = f"{uuid.uuid4()}.png"
            filepath = os.path.join(save_dir, filename)
            composite.save(filepath, "PNG", quality=95)
            logger.info(f"[IMAGE_GEN] Scheme {idx+1} composite saved: {filepath}")

            if progress_callback:
                progress = 20 + int((idx + 1) / num_schemes * 55)
                await progress_callback(min(progress, 75), f"主图 {idx+1}/{num_schemes} 合成完成")

            return {
                "scheme_name": scheme.get("name", f"方案{idx+1}"),
                "style": scheme.get("style", ""),
                "description": scheme.get("description", ""),
                "text_overlay": text_overlay,
                "url": f"/api/generated/{task_id}/main_images/{filename}",
                "original_url": bg_url or "",
            }
        except Exception as e:
            logger.error(f"[IMAGE_GEN] Scheme {idx+1} composite failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return None

    # Run composites sequentially to get better error messages
    for i, s in enumerate(schemes):
        r = await gen_one(i, s)
        if r:
            results.append(r)

    logger.warning(f"[IMAGE_GEN] Generated {len(results)}/{num_schemes} composite main images")

    # If composite approach produced 0 results, fall back to text-to-image
    if len(results) == 0:
        logger.warning("[IMAGE_GEN] ⚠️ ALL composites failed! Falling back to text-to-image...")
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

    for idx, scheme in enumerate(schemes):
        prompt = scheme.get("prompt", "")
        if style:
            prompt += f", {style} style"
        url = await provider.generate_image(prompt, size=size)
        if url:
            local_file = await download_image(url, save_dir)
            if local_file:
                if progress_callback:
                    progress = 25 + int((idx + 1) / len(schemes) * 50)
                    await progress_callback(min(progress, 75), f"主图 {idx+1}/{len(schemes)} 生成完成")
                results.append({
                    "scheme_name": scheme.get("name", f"方案{idx+1}"),
                    "style": scheme.get("style", ""),
                    "description": scheme.get("description", ""),
                    "text_overlay": scheme.get("text_overlay", ""),
                    "url": f"/api/generated/{task_id}/main_images/{local_file}",
                    "original_url": url,
                })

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

    # Plan detail page structure
    plan = await provider.plan_detail_page(product_info, selling_points)
    modules = plan.get("modules", [])

    if progress_callback:
        await progress_callback(82, "详情页结构规划完成，开始并行生成图片...")

    # Separate modules that need images from those that don't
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

    # Clean up internal index
    for r in results:
        r.pop("_idx", None)

    logger.info(f"[IMAGE_GEN] Generated {len(results)} detail page modules")
    return results
