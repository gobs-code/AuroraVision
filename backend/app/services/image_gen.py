import os
import asyncio
import httpx
import uuid
from typing import Optional, Callable
from app.services.ai_provider import AIProvider
from app.config import get_settings

settings = get_settings()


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
        print(f"Download image error: {e}")
    return ""


async def generate_main_images(
    provider: AIProvider,
    task_id: str,
    image_urls: list[str],
    selling_points: str,
    style: str,
    platform: str,
    progress_callback: Optional[Callable] = None,
) -> list[dict]:
    """
    Generate 5 main product images.
    1. Use VL model to analyze product and plan 5 schemes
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
        await progress_callback(20, "商品分析完成，开始生成主图...")

    # Step 2: Determine image size based on platform
    size_map = {
        "淘宝800×800": "1024*1024",
        "拼多多750×1000": "720*1280",
        "自定义": "1024*1024",
    }
    size = size_map.get(platform, "1024*1024")

    # Step 3: Generate 5 images concurrently
    schemes = product_info.get("schemes", [])[:5]
    ref_image = image_urls[0] if image_urls else None

    async def gen_one(idx: int, scheme: dict):
        prompt = scheme.get("prompt", "")
        if style:
            prompt += f", {style} style"
        url = await provider.generate_image(prompt, ref_image, size)
        if url:
            local_file = await download_image(url, save_dir)
            if local_file:
                if progress_callback:
                    progress = 20 + (idx + 1) * 12
                    await progress_callback(min(progress, 80), f"主图 {idx+1}/5 生成完成")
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

    return results, product_info


async def generate_detail_pages(
    provider: AIProvider,
    task_id: str,
    product_info: dict,
    selling_points: str,
    progress_callback: Optional[Callable] = None,
) -> list[dict]:
    """Generate detail page modules."""
    results = []
    save_dir = os.path.join("./generated", task_id, "detail_pages")
    os.makedirs(save_dir, exist_ok=True)

    if progress_callback:
        await progress_callback(82, "正在规划详情页结构...")

    # Plan detail page structure
    plan = await provider.plan_detail_page(product_info, selling_points)
    modules = plan.get("modules", [])

    if progress_callback:
        await progress_callback(85, "详情页结构规划完成，开始生成...")

    total = len(modules)
    for idx, module in enumerate(modules):
        module_result = {
            "type": module.get("type", "selling_point"),
            "title": module.get("title", ""),
            "text_content": module.get("text_content", ""),
        }

        if module.get("type") == "params":
            module_result["params"] = module.get("params", [])
        elif module.get("prompt"):
            # Generate image for this module
            url = await provider.generate_image(module["prompt"], size="720*1280")
            if url:
                local_file = await download_image(url, save_dir)
                if local_file:
                    module_result["image_url"] = f"/api/generated/{task_id}/detail_pages/{local_file}"

        results.append(module_result)

        if progress_callback:
            progress = 85 + int((idx + 1) / total * 10)
            await progress_callback(min(progress, 95), f"详情页模块 {idx+1}/{total} 完成")

    return results
