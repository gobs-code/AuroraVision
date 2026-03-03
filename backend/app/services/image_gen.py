import os
import asyncio
import logging
import httpx
import uuid
from typing import Optional, Callable
from app.services.ai_provider import AIProvider
from app.config import get_settings

logger = logging.getLogger("image_gen")
settings = get_settings()

# Max images to generate (fewer = faster)
MAX_MAIN_IMAGES = 3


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
    Generate main product images.
    1. Use VL model to analyze product and plan schemes
    2. Generate images in parallel for each scheme
    """
    results = []
    save_dir = os.path.join("./generated", task_id, "main_images")
    os.makedirs(save_dir, exist_ok=True)

    # Step 1: Product understanding and scheme planning
    if progress_callback:
        await progress_callback(10, "正在分析商品...")

    product_info = await provider.understand_product(image_urls, selling_points)

    if progress_callback:
        await progress_callback(25, "商品分析完成，开始生成主图...")

    # Step 2: Determine image size based on platform
    size_map = {
        "淘宝800×800": "1024*1024",
        "拼多多750×1000": "720*1280",
        "自定义": "1024*1024",
    }
    size = size_map.get(platform, "1024*1024")

    # Step 3: Generate images concurrently (capped at MAX_MAIN_IMAGES for speed)
    schemes = product_info.get("schemes", [])[:MAX_MAIN_IMAGES]
    num_schemes = len(schemes)
    logger.info(f"[IMAGE_GEN] Generating {num_schemes} main images in parallel")

    # Build product description prefix for more relevant images
    product_desc = product_info.get("appearance", "") or product_info.get("category", "product")
    product_name = product_info.get("product_name", "")

    async def gen_one(idx: int, scheme: dict):
        prompt = scheme.get("prompt", "")
        # Ensure prompt starts with product description for relevance
        if product_name and product_name.lower() not in prompt.lower():
            prompt = f"{product_name} {product_desc}: {prompt}"
        elif product_desc and product_desc.lower() not in prompt.lower():
            prompt = f"{product_desc}: {prompt}"
        if style:
            prompt += f", {style} style"
        logger.info(f"[IMAGE_GEN] Scheme {idx+1} final prompt: {prompt[:200]}...")
        url = await provider.generate_image(prompt, size=size)
        if url:
            local_file = await download_image(url, save_dir)
            if local_file:
                if progress_callback:
                    progress = 25 + int((idx + 1) / num_schemes * 50)
                    await progress_callback(min(progress, 75), f"主图 {idx+1}/{num_schemes} 生成完成")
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

    for r in gen_results:
        if r and not isinstance(r, Exception):
            results.append(r)

    logger.info(f"[IMAGE_GEN] Generated {len(results)}/{num_schemes} main images")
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

    # Generate ALL detail images in parallel (not sequentially!)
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
