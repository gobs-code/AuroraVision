import json
import logging
import asyncio
import base64
import httpx
import dashscope
from dashscope import ImageSynthesis, Generation, MultiModalConversation
from dashscope.utils.oss_utils import OssUtils
from typing import Optional
from app.services.ai_provider import AIProvider
from app.config import get_settings

logger = logging.getLogger("qwen_provider")

settings = get_settings()
dashscope.api_key = settings.QWEN_API_KEY

# DashScope API endpoint for background generation
DASHSCOPE_BG_GEN_URL = "https://dashscope.aliyuncs.com/api/v1/services/aigc/background-generation/generation/"
DASHSCOPE_TASK_URL = "https://dashscope.aliyuncs.com/api/v1/tasks/"


class QwenProvider(AIProvider):
    """Implementation using Alibaba Cloud DashScope (Qwen + Wanx)."""

    async def understand_product(self, image_urls: list[str], selling_points: str) -> dict:
        """Use Qwen-VL to analyze product and generate scheme descriptions."""
        logger.warning(f"[QWEN-VL] understand_product called with {len(image_urls)} images: {image_urls}")

        messages = [
            {
                "role": "system",
                "content": [{"text": "你是一个电商视觉设计专家。分析商品图片，为商品主图设计不同风格的背景方案。注意：商品会单独抠图合成到背景上，所以你只需要设计背景即可。"}],
            },
            {
                "role": "user",
                "content": [
                    *[{"image": url} for url in image_urls[:3]],
                    {
                        "text": f"""分析图中商品，然后为它设计5套不同风格的电商主图背景方案。

商品卖点：{selling_points}

⚠️ 极其重要的规则：
- 商品已自动抠图，bg_prompt只描述【背景】，绝对不要描述商品本身
- bg_prompt中绝对不要包含任何中文、数字、文案、卖点文字（文字由text_overlay单独处理）
- 背景必须是**真实的、安静的、专业的产品摄影背景**
- **禁止**使用任何动态元素（速度线、运动模糊、光线拖尾、爆炸效果、粒子特效）
- **禁止**使用任何抽象艺术元素（几何形状飞溅、霓虹光带、电流效果）
- 背景应该像**天猫/京东品牌旗舰店**的真实产品照片，简洁、干净、专业
- 所有背景都必须是**静态的**，适合电商详情页使用
- bg_prompt必须包含 "no text, no characters, no letters, no numbers, no words" 这句话

请输出JSON格式（不要输出其他内容）：
{{
  "category": "商品具体品类",
  "product_name": "商品名称或品牌（如果可见）",
  "appearance": "商品外观描述",
  "style_analysis": "整体风格分析",
  "colors": ["主色调1", "主色调2"],
  "features": ["核心特征1", "核心特征2", "核心特征3"],
  "schemes": [
    {{
      "name": "方案名称",
      "style": "风格描述",
      "description": "方案详细描述",
      "bg_prompt": "英文prompt，只描述静态背景场景，末尾必须加上 no text no characters no words。参考下面的示例",
      "text_overlay": "图片上的中文促销文案，4-6字，简洁有力"
    }}
  ]
}}

5套方案的背景风格和对应的bg_prompt参考（注意：prompt要丰富有层次，包含前景、背景、光效、装饰道具等元素，不要只是简单背景）：

1. 简约白底（name=简约白底, style=简约）：
参考prompt: "Premium white studio environment with layered depth: glossy reflective floor surface, soft volumetric light rays from upper right, subtle rainbow light prism effect, three-point professional photography lighting with rim light accent, ultra-clean commercial product photography with depth and atmosphere, no text no characters no words"

2. 场景化（name=场景化, style=场景）：
参考prompt: "Elegant modern living room vignette: warm wooden shelf with curated decor objects, lush green plant in ceramic pot, soft golden hour window light with visible light rays, blurred cozy interior with warm bokeh lights in far background, fabric texture detail nearby, editorial lifestyle photography with cinematic depth of field, no text no characters no words"
注意：场景要有层次感，前景+中景+背景

3. 轻奢感（name=轻奢感, style=轻奢）：
参考prompt: "Opulent dark marble surface with dramatic gold veining, soft warm rim lighting from behind creating product halo, deep moody atmosphere with dark charcoal tones, scattered luxury fabric or velvet draping, warm bokeh light orbs in background, premium boutique display with cinematic lighting, no text no characters no words"
注意：奢华有质感，光影要戏剧化

4. 渐变色（name=渐变色, style=渐变）：
参考prompt: "Dreamy smooth gradient from soft periwinkle blue to gentle lavender to pale pink, floating translucent soap bubbles catching light, delicate sparkle particles, soft lens flare accent, ethereal volumetric mist, modern and clean aesthetic with magical atmosphere, studio product photography with depth, no text no characters no words"
注意：渐变基础上要有梦幻的装饰元素

5. 自然清新（name=自然清新, style=自然）：
参考prompt: "Sunlit natural wooden table with rich grain texture, fresh green leaves and small wildflowers in foreground, golden hour sunlight streaming through with visible warm light rays, soft green foliage with dreamy bokeh blur in background, rustic linen fabric nearby, organic lifestyle photography with vibrant natural atmosphere, no text no characters no words"
注意：自然生动，要有生命力和层次
"""
                    },
                ],
            },
        ]

        try:
            # MultiModalConversation.call() is synchronous, run in thread
            response = await asyncio.to_thread(
                MultiModalConversation.call,
                model=settings.QWEN_VL_MODEL,
                messages=messages,
            )

            # Check if response is valid
            if response is None:
                logger.error("[QWEN-VL] API returned None response")
                logger.warning("[QWEN-VL] ⚠️ USING FALLBACK - images won't match product")
                return self._fallback_analysis(selling_points)

            # Check response status
            if hasattr(response, 'status_code') and response.status_code != 200:
                logger.error(f"[QWEN-VL] API error: code={getattr(response, 'code', '?')}, "
                             f"message={getattr(response, 'message', '?')}, "
                             f"status_code={response.status_code}")
                logger.warning("[QWEN-VL] ⚠️ USING FALLBACK - images won't match product")
                return self._fallback_analysis(selling_points)

            # Check output structure
            if not hasattr(response, 'output') or response.output is None:
                logger.error(f"[QWEN-VL] No output in response: {response}")
                logger.warning("[QWEN-VL] ⚠️ USING FALLBACK - images won't match product")
                return self._fallback_analysis(selling_points)

            if not hasattr(response.output, 'choices') or not response.output.choices:
                logger.error(f"[QWEN-VL] No choices in output: {response.output}")
                logger.warning("[QWEN-VL] ⚠️ USING FALLBACK - images won't match product")
                return self._fallback_analysis(selling_points)

            content = response.output.choices[0].message.content[0]["text"]
            logger.info(f"[QWEN-VL] Got response, length={len(content)}")

            # Extract JSON from response
            content = content.strip()
            if content.startswith("```json"):
                content = content[7:]
            if content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]
            result = json.loads(content.strip())
            logger.warning(f"[QWEN-VL] ✅ Product analysis SUCCESS: category={result.get('category')}, "
                          f"product_name={result.get('product_name', 'N/A')}, "
                          f"schemes={len(result.get('schemes', []))}")
            # Log first scheme prompt for debugging
            if result.get("schemes"):
                logger.info(f"[QWEN-VL] First scheme prompt: {result['schemes'][0].get('prompt', '')[:200]}")
            return result
        except json.JSONDecodeError as e:
            logger.error(f"[QWEN-VL] JSON parse error: {e}, content={content[:500] if 'content' in dir() else '?'}")
            logger.warning("[QWEN-VL] ⚠️ USING FALLBACK - VL model failed, generated images will be GENERIC")
            return self._fallback_analysis(selling_points)
        except Exception as e:
            logger.error(f"[QWEN-VL] understand error: {e}")
            logger.warning("[QWEN-VL] ⚠️ USING FALLBACK - VL model failed, generated images will be GENERIC")
            return self._fallback_analysis(selling_points)

    async def generate_image(self, prompt: str, ref_image_url: Optional[str] = None, size: str = "1024*1024") -> str:
        """Use Wanx to generate an image."""
        try:
            logger.info(f"[WANX] Generating image: prompt={prompt[:80]}..., size={size}, ref={ref_image_url is not None}")

            # ImageSynthesis.call(model, prompt, ...) - prompt is a positional/keyword arg
            # NOT nested inside an 'input' dict
            kwargs = {
                "n": 1,
                "size": size,
            }

            # ImageSynthesis.call() is synchronous, run in thread
            response = await asyncio.to_thread(
                ImageSynthesis.call,
                model=settings.WANX_MODEL,
                prompt=prompt,
                **kwargs,
            )

            if response is None:
                logger.error("[WANX] API returned None response")
                return ""

            if hasattr(response, 'status_code') and response.status_code == 200 and response.output:
                url = response.output.results[0].url
                logger.info(f"[WANX] Generated image: {url[:80]}...")
                return url
            else:
                code = getattr(response, 'code', '?')
                msg = getattr(response, 'message', '?')
                status = getattr(response, 'status_code', '?')
                logger.error(f"[WANX] Generation failed: status={status}, code={code}, message={msg}")
                return ""
        except Exception as e:
            logger.error(f"[WANX] Generation error: {e}")
            return ""

    async def _upload_local_file(self, local_path: str) -> str:
        """Upload a local file to DashScope OSS and return the OSS URL."""
        try:
            file_url, cert = await asyncio.to_thread(
                OssUtils.upload,
                model="wanx-background-generation-v2",
                file_path=local_path,
                api_key=settings.QWEN_API_KEY,
            )
            if file_url:
                logger.info(f"[WANX-BG] Uploaded {local_path[-40:]} → {file_url[:80]}")
                return file_url
            logger.error(f"[WANX-BG] Upload returned None for {local_path}")
            return ""
        except Exception as e:
            logger.error(f"[WANX-BG] Upload failed: {e}")
            return ""

    async def generate_background(self, base_image_url: str, ref_prompt: str, n: int = 1,
                                   noise_level: int = 200, ref_prompt_weight: float = 0.6,
                                   foreground_edge_url: str = "") -> list[str]:
        """Use wanx-background-generation-v2 (v3 mode) via direct HTTP API.

        Uses the HTTP API directly instead of SDK for precise control over
        all parameters (model_version, noise_level, ref_prompt_weight, foreground_edge).

        base_image_url: RGBA image path - supports file://, local path, or https://
        ref_prompt: text description of desired background
        foreground_edge_url: optional edge image for better edge quality
        Returns: list of generated image URLs
        """
        try:
            # ── Step 1: Resolve and upload local files ──
            actual_url = base_image_url
            if base_image_url.startswith("file://"):
                actual_url = base_image_url[7:]

            # Upload local file to OSS if needed
            oss_url = actual_url
            if not actual_url.startswith("http"):
                oss_url = await self._upload_local_file(actual_url)
                if not oss_url:
                    logger.error("[WANX-BG] Failed to upload base image to OSS")
                    return []

            # Upload foreground edge if provided
            fg_edge_oss = ""
            if foreground_edge_url:
                fg_path = foreground_edge_url
                if fg_path.startswith("file://"):
                    fg_path = fg_path[7:]
                if not fg_path.startswith("http"):
                    fg_edge_oss = await self._upload_local_file(fg_path)
                else:
                    fg_edge_oss = fg_path

            logger.info(f"[WANX-BG] Generating background (HTTP API, v3): "
                        f"prompt={ref_prompt[:100]}..., noise_level={noise_level}, "
                        f"ref_prompt_weight={ref_prompt_weight}, "
                        f"has_fg_edge={bool(fg_edge_oss)}")

            # ── Step 2: Build the API request body ──
            request_body = {
                "model": "wanx-background-generation-v2",
                "input": {
                    "base_image_url": oss_url,
                    "ref_prompt": ref_prompt,
                },
                "parameters": {
                    "n": n,
                    "model_version": "v3",
                    "noise_level": noise_level,
                    "ref_prompt_weight": ref_prompt_weight,
                },
            }

            # Add foreground_edge for better edge quality
            if fg_edge_oss:
                request_body["input"]["reference_edge"] = {
                    "foreground_edge": [fg_edge_oss]
                }

            headers = {
                "Authorization": f"Bearer {settings.QWEN_API_KEY}",
                "Content-Type": "application/json",
                "X-DashScope-Async": "enable",
                "X-DashScope-OssResourceResolve": "enable",
            }

            # ── Step 3: Submit async task ──
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.post(
                    DASHSCOPE_BG_GEN_URL,
                    json=request_body,
                    headers=headers,
                )

            if resp.status_code != 200:
                error_data = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {}
                logger.error(f"[WANX-BG] Submit failed: status={resp.status_code}, "
                             f"code={error_data.get('code', '?')}, msg={error_data.get('message', resp.text[:200])}")

                # Retry without v3 if it fails
                if "model_version" in str(error_data):
                    logger.info("[WANX-BG] Retrying without v3...")
                    del request_body["parameters"]["model_version"]
                    async with httpx.AsyncClient(timeout=30) as client:
                        resp = await client.post(DASHSCOPE_BG_GEN_URL, json=request_body, headers=headers)
                    if resp.status_code != 200:
                        logger.error(f"[WANX-BG] Retry also failed: {resp.text[:200]}")
                        return []
                else:
                    return []

            result = resp.json()
            task_id = result.get("output", {}).get("task_id", "")
            if not task_id:
                logger.error(f"[WANX-BG] No task_id in response: {result}")
                return []

            logger.info(f"[WANX-BG] Task submitted: {task_id}, polling for result...")

            # ── Step 4: Poll for task completion ──
            poll_url = f"{DASHSCOPE_TASK_URL}{task_id}"
            poll_headers = {
                "Authorization": f"Bearer {settings.QWEN_API_KEY}",
            }

            max_polls = 120  # 10 minutes max (5s intervals)
            for i in range(max_polls):
                await asyncio.sleep(5)

                async with httpx.AsyncClient(timeout=15) as client:
                    poll_resp = await client.get(poll_url, headers=poll_headers)

                if poll_resp.status_code != 200:
                    logger.warning(f"[WANX-BG] Poll error: {poll_resp.status_code}")
                    continue

                poll_data = poll_resp.json()
                task_status = poll_data.get("output", {}).get("task_status", "")

                if task_status == "SUCCEEDED":
                    results = poll_data.get("output", {}).get("results", [])
                    urls = [r.get("url", "") for r in results if r.get("url")]
                    logger.info(f"[WANX-BG] ✅ Task {task_id} SUCCEEDED: {len(urls)} images generated (v3)")
                    return urls

                elif task_status == "FAILED":
                    code = poll_data.get("output", {}).get("code", "?")
                    msg = poll_data.get("output", {}).get("message", "?")
                    logger.error(f"[WANX-BG] Task {task_id} FAILED: code={code}, msg={msg}")
                    return []

                elif task_status in ("PENDING", "RUNNING"):
                    if i % 6 == 0:  # Log every 30s
                        logger.info(f"[WANX-BG] Task {task_id} status: {task_status} (poll {i+1})")
                    continue

                else:
                    logger.warning(f"[WANX-BG] Unknown task status: {task_status}")
                    continue

            logger.error(f"[WANX-BG] Task {task_id} timed out after {max_polls * 5}s")
            return []

        except Exception as e:
            logger.error(f"[WANX-BG] Background generation error: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return []

    async def generate_product_scene(self, product_image_path: str, bg_prompt: str,
                                       save_path: str) -> str:
        """Use Gemini 3.1 Flash Image Preview to generate a product photo with background.

        Sends the product RGBA image + prompt to Gemini via OpenAI-compatible streaming API.
        Gemini generates a complete e-commerce product photo with the product naturally
        placed on the described background.

        Returns: saved file path on success, empty string on failure.
        """
        import re

        api_url = settings.GEMINI_IMAGE_GEN_API_URL
        api_key = settings.GEMINI_IMAGE_GEN_API_KEY

        if not api_key or not api_url:
            logger.warning("[GEMINI-IMG] No API key or URL configured, skipping")
            return ""

        try:
            # Read and encode the product image as base64
            local_path = product_image_path
            if local_path.startswith("file://"):
                local_path = local_path[7:]

            with open(local_path, "rb") as f:
                img_bytes = f.read()
            img_b64 = base64.b64encode(img_bytes).decode("utf-8")

            prompt_text = (
                f"You are a world-class commercial product photographer. "
                f"Take this product image (transparent background) and create a photorealistic "
                f"e-commerce product photograph that looks indistinguishable from a real studio shoot.\n\n"
                f"CREATIVE DIRECTION:\n{bg_prompt}\n\n"
                f"PHOTOGRAPHY REQUIREMENTS:\n"
                f"- Preserve the product EXACTLY as shown — same shape, color, texture, proportions. Do NOT alter, redesign, or reimagine the product\n"
                f"- Focus on the MAIN product body only — ignore any floating separate parts (loose soles, caps, small accessories)\n"
                f"- Product is the HERO: properly centered, filling 70-85% of the frame, naturally placed with realistic contact shadow\n"
                f"- Create depth and dimension: foreground elements slightly out of focus, layered background with bokeh, atmospheric haze or light particles\n"
                f"- Professional three-point lighting setup: soft key light, fill light to reduce harsh shadows, rim/back light for edge separation\n"
                f"- Natural realistic shadows beneath the product (contact shadow + soft ambient shadow)\n"
                f"- Color grading should match the mood described above — rich, cinematic, magazine-quality\n"
                f"- Ultra-high resolution output, photorealistic commercial photography quality, 8K detail\n"
                f"- The composition should look like it belongs in a premium brand's product catalog or Tmall flagship store\n\n"
                f"⚠️ ABSOLUTE RULES:\n"
                f"- ZERO text of any kind in the image — no letters, numbers, Chinese characters, watermarks, logos, labels, price tags, or promotional text\n"
                f"- Do NOT add any text overlays, brand names, or annotations\n"
                f"- Generate the image directly without any explanation"
            )

            # Build request following the vectorengine.ai API format
            request_body = json.dumps({
                "model": settings.GEMINI_IMAGE_GEN_MODEL,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/png;base64,{img_b64}"
                                }
                            },
                            {
                                "type": "text",
                                "text": prompt_text
                            }
                        ]
                    }
                ],
                "stream": True,
            })

            headers = {
                "Accept": "text/event-stream",
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            }

            logger.info(f"[GEMINI-IMG] Generating product scene (streaming): {bg_prompt[:80]}...")

            # Collect the full streamed response
            collected_content = []
            collected_parts = []  # for multimodal parts

            async with httpx.AsyncClient(timeout=180) as client:
                async with client.stream(
                    "POST", api_url,
                    content=request_body,
                    headers=headers,
                ) as resp:
                    if resp.status_code != 200:
                        body = await resp.aread()
                        logger.error(f"[GEMINI-IMG] API error: status={resp.status_code}, body={body.decode()[:300]}")
                        return ""

                    async for line in resp.aiter_lines():
                        if not line:
                            continue
                        line = line.strip()
                        if not line.startswith("data: "):
                            continue
                        data_str = line[6:]  # remove "data: " prefix
                        if data_str == "[DONE]":
                            break

                        try:
                            data = json.loads(data_str)
                            if "choices" in data and len(data["choices"]) > 0:
                                delta = data["choices"][0].get("delta", {})
                                content = delta.get("content", "")

                                # Content could be string (text/base64) or list (multimodal parts)
                                if isinstance(content, str) and content:
                                    collected_content.append(content)
                                elif isinstance(content, list):
                                    collected_parts.extend(content)
                        except json.JSONDecodeError:
                            continue

            # Combine all collected content
            full_content = "".join(collected_content)

            logger.info(f"[GEMINI-IMG] Stream complete. Content length={len(full_content)}, "
                        f"parts={len(collected_parts)}")

            # Try to extract image from collected parts (multimodal response)
            for part in collected_parts:
                if isinstance(part, dict):
                    if part.get("type") == "image_url":
                        img_url = part.get("image_url", {}).get("url", "")
                        if img_url.startswith("data:"):
                            b64_data = img_url.split(",", 1)[1] if "," in img_url else img_url
                            img_data = base64.b64decode(b64_data)
                            with open(save_path, "wb") as f:
                                f.write(img_data)
                            logger.info(f"[GEMINI-IMG] ✅ Saved (part image_url b64): {save_path}")
                            return save_path
                        elif img_url.startswith("http"):
                            async with httpx.AsyncClient(timeout=60) as dl:
                                dl_resp = await dl.get(img_url)
                                if dl_resp.status_code == 200:
                                    with open(save_path, "wb") as f:
                                        f.write(dl_resp.content)
                                    logger.info(f"[GEMINI-IMG] ✅ Saved (part URL): {save_path}")
                                    return save_path

                    # Also check for inline_data format (Gemini native)
                    if "inline_data" in part:
                        b64_data = part["inline_data"].get("data", "")
                        if b64_data:
                            img_data = base64.b64decode(b64_data)
                            with open(save_path, "wb") as f:
                                f.write(img_data)
                            logger.info(f"[GEMINI-IMG] ✅ Saved (inline_data): {save_path}")
                            return save_path

            # Try to extract image from the full text content
            if full_content:
                # Check for data URI
                if "data:image" in full_content:
                    b64_match = re.search(r'data:image/[^;]+;base64,([A-Za-z0-9+/=\n]+)', full_content)
                    if b64_match:
                        b64_data = b64_match.group(1).replace("\n", "")
                        img_data = base64.b64decode(b64_data)
                        with open(save_path, "wb") as f:
                            f.write(img_data)
                        logger.info(f"[GEMINI-IMG] ✅ Saved (text data URI): {save_path}")
                        return save_path

                # Check for raw base64 (long alphanumeric string, common in Gemini responses)
                # Base64 PNG starts with iVBOR, JPEG starts with /9j/
                b64_raw = re.search(r'(iVBOR[A-Za-z0-9+/=\n]{1000,}|/9j/[A-Za-z0-9+/=\n]{1000,})', full_content)
                if b64_raw:
                    b64_data = b64_raw.group(1).replace("\n", "")
                    img_data = base64.b64decode(b64_data)
                    with open(save_path, "wb") as f:
                        f.write(img_data)
                    logger.info(f"[GEMINI-IMG] ✅ Saved (raw b64): {save_path}")
                    return save_path

                # Check for HTTP URL to image
                url_match = re.search(r'(https?://[^\s"\'<>]+\.(?:png|jpg|jpeg|webp))', full_content)
                if url_match:
                    img_url = url_match.group(1)
                    async with httpx.AsyncClient(timeout=60) as dl:
                        dl_resp = await dl.get(img_url)
                        if dl_resp.status_code == 200:
                            with open(save_path, "wb") as f:
                                f.write(dl_resp.content)
                            logger.info(f"[GEMINI-IMG] ✅ Saved (text URL): {save_path}")
                            return save_path

            logger.warning(f"[GEMINI-IMG] Could not extract image. "
                          f"content_len={len(full_content)}, parts={len(collected_parts)}, "
                          f"content_preview={full_content[:300]}")
            return ""

        except Exception as e:
            logger.error(f"[GEMINI-IMG] Generation error: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return ""

    async def generate_product_video(self, image_path: str, prompt: str,
                                       save_path: str) -> str:
        """Use Grok Video to generate a product short video from image + prompt.

        Sends a product image + text prompt to Grok video model via
        OpenAI-compatible streaming API. Returns saved MP4 path or empty string.
        """
        import re

        api_url = settings.GROK_VIDEO_API_URL
        api_key = settings.GROK_VIDEO_API_KEY

        if not api_key or not api_url:
            logger.warning("[GROK-VIDEO] No API key or URL configured, skipping")
            return ""

        try:
            local_path = image_path
            if local_path.startswith("file://"):
                local_path = local_path[7:]

            with open(local_path, "rb") as f:
                img_bytes = f.read()
            img_b64 = base64.b64encode(img_bytes).decode("utf-8")

            # Detect image type
            img_type = "png"
            if local_path.lower().endswith((".jpg", ".jpeg")):
                img_type = "jpeg"
            elif local_path.lower().endswith(".webp"):
                img_type = "webp"

            request_body = json.dumps({
                "model": settings.GROK_VIDEO_MODEL,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/{img_type};base64,{img_b64}"
                                }
                            },
                            {
                                "type": "text",
                                "text": prompt
                            }
                        ]
                    }
                ],
                "stream": True,
            })

            headers = {
                "Accept": "text/event-stream",
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            }

            logger.info(f"[GROK-VIDEO] Generating video: {prompt[:80]}...")

            collected_content = []
            collected_parts = []

            async with httpx.AsyncClient(timeout=300) as client:
                async with client.stream(
                    "POST", api_url,
                    content=request_body,
                    headers=headers,
                ) as resp:
                    if resp.status_code != 200:
                        body = await resp.aread()
                        logger.error(f"[GROK-VIDEO] API error: status={resp.status_code}, body={body.decode()[:300]}")
                        return ""

                    async for line in resp.aiter_lines():
                        if not line:
                            continue
                        line = line.strip()
                        if not line.startswith("data: "):
                            continue
                        data_str = line[6:]
                        if data_str == "[DONE]":
                            break

                        try:
                            data = json.loads(data_str)
                            if "choices" in data and len(data["choices"]) > 0:
                                delta = data["choices"][0].get("delta", {})
                                content = delta.get("content", "")

                                if isinstance(content, str) and content:
                                    collected_content.append(content)
                                elif isinstance(content, list):
                                    collected_parts.extend(content)
                        except json.JSONDecodeError:
                            continue

            full_content = "".join(collected_content)
            logger.info(f"[GROK-VIDEO] Stream complete. Content length={len(full_content)}, "
                        f"parts={len(collected_parts)}")

            # Try to extract video from multimodal parts
            for part in collected_parts:
                if isinstance(part, dict):
                    # Check for video URL in parts
                    if part.get("type") == "video_url":
                        video_url = part.get("video_url", {}).get("url", "")
                        if video_url.startswith("data:"):
                            b64_data = video_url.split(",", 1)[1] if "," in video_url else video_url
                            vid_data = base64.b64decode(b64_data)
                            with open(save_path, "wb") as f:
                                f.write(vid_data)
                            logger.info(f"[GROK-VIDEO] ✅ Saved (part video_url b64): {save_path}")
                            return save_path
                        elif video_url.startswith("http"):
                            async with httpx.AsyncClient(timeout=120) as dl:
                                dl_resp = await dl.get(video_url)
                                if dl_resp.status_code == 200:
                                    with open(save_path, "wb") as f:
                                        f.write(dl_resp.content)
                                    logger.info(f"[GROK-VIDEO] ✅ Saved (part URL): {save_path}")
                                    return save_path

                    # Check inline_data
                    if "inline_data" in part:
                        b64_data = part["inline_data"].get("data", "")
                        if b64_data:
                            vid_data = base64.b64decode(b64_data)
                            with open(save_path, "wb") as f:
                                f.write(vid_data)
                            logger.info(f"[GROK-VIDEO] ✅ Saved (inline_data): {save_path}")
                            return save_path

            # Try to extract from text content
            if full_content:
                # Check for data URI (video)
                vid_uri = re.search(r'data:video/[^;]+;base64,([A-Za-z0-9+/=\n]+)', full_content)
                if vid_uri:
                    b64_data = vid_uri.group(1).replace("\n", "")
                    vid_data = base64.b64decode(b64_data)
                    with open(save_path, "wb") as f:
                        f.write(vid_data)
                    logger.info(f"[GROK-VIDEO] ✅ Saved (text data URI): {save_path}")
                    return save_path

                # Check for markdown video/image link with data URI
                md_match = re.search(r'\[.*?\]\((data:video/[^)]+)\)', full_content)
                if md_match:
                    data_uri = md_match.group(1)
                    if ";base64," in data_uri:
                        b64_data = data_uri.split(",", 1)[1]
                        vid_data = base64.b64decode(b64_data)
                        with open(save_path, "wb") as f:
                            f.write(vid_data)
                        logger.info(f"[GROK-VIDEO] ✅ Saved (markdown data URI): {save_path}")
                        return save_path

                # Check for HTTP URL to video
                url_match = re.search(r'(https?://[^\s"\'<>]+\.(?:mp4|webm|mov))', full_content)
                if url_match:
                    vid_url = url_match.group(1)
                    async with httpx.AsyncClient(timeout=120) as dl:
                        dl_resp = await dl.get(vid_url)
                        if dl_resp.status_code == 200:
                            with open(save_path, "wb") as f:
                                f.write(dl_resp.content)
                            logger.info(f"[GROK-VIDEO] ✅ Saved (text URL): {save_path}")
                            return save_path

                # Check for any HTTP URL (might not have extension)
                any_url = re.search(r'(https?://[^\s"\'<>)]+)', full_content)
                if any_url:
                    vid_url = any_url.group(1)
                    async with httpx.AsyncClient(timeout=120) as dl:
                        dl_resp = await dl.get(vid_url)
                        if dl_resp.status_code == 200:
                            content_type = dl_resp.headers.get("content-type", "")
                            if "video" in content_type or len(dl_resp.content) > 100000:
                                with open(save_path, "wb") as f:
                                    f.write(dl_resp.content)
                                logger.info(f"[GROK-VIDEO] ✅ Saved (generic URL): {save_path}")
                                return save_path

            logger.warning(f"[GROK-VIDEO] Could not extract video. "
                          f"content_len={len(full_content)}, parts={len(collected_parts)}, "
                          f"content_preview={full_content[:300]}")
            return ""

        except Exception as e:
            logger.error(f"[GROK-VIDEO] Generation error: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return ""

    async def generate_text(self, prompt: str) -> str:
        """Use Qwen-max to generate text content."""
        try:
            response = await asyncio.to_thread(
                Generation.call,
                model=settings.QWEN_TEXT_MODEL,
                messages=[
                    {"role": "system", "content": "你是一个资深电商文案专家，擅长写吸引人的商品文案。"},
                    {"role": "user", "content": prompt},
                ],
                result_format="message",
            )

            if response is None:
                logger.error("[QWEN-TEXT] API returned None response")
                return ""

            if hasattr(response, 'status_code') and response.status_code != 200:
                logger.error(f"[QWEN-TEXT] API error: code={getattr(response, 'code', '?')}, "
                             f"message={getattr(response, 'message', '?')}")
                return ""

            return response.output.choices[0].message.content
        except Exception as e:
            logger.error(f"[QWEN-TEXT] Generation error: {e}")
            return ""

    async def plan_detail_page(self, product_info: dict, selling_points: str,
                               modules: list[str] = None, style: str = "modern") -> dict:
        """Use Qwen to plan detail page structure."""
        if modules is None:
            modules = ["hero", "selling_point", "params", "scene"]

        style_desc_map = {
            "modern": "现代简约风格，干净利落，留白多，大字标题，扁平设计",
            "creative": "创意排版风格，不拘一格的布局，大胆配色，视觉冲击力强",
            "premium": "高端大气风格，深色系或金色点缀，质感强，奢华氛围",
            "cute": "活泼可爱风格，圆角多，粉嫩色系，卡通元素，轻松愉快",
        }
        style_desc = style_desc_map.get(style, style_desc_map["modern"])

        # Build module instructions based on user selection
        module_instructions = []
        if "hero" in modules:
            module_instructions.append("- 1个首屏大图模块（type: hero）：震撼的首屏设计，突出品牌/产品核心卖点")
        if "selling_point" in modules:
            module_instructions.append("- 2-3个卖点模块（type: selling_point）：每个卖点配图文，详细阐述核心优势")
        if "params" in modules:
            module_instructions.append("- 1个参数规格模块（type: params）：列出产品关键参数")
        if "scene" in modules:
            module_instructions.append("- 1-2个使用场景模块（type: scene）：展示真实使用场景")

        modules_text = "\n".join(module_instructions)

        prompt = f"""你是顶级电商详情页视觉总监。基于以下商品信息，规划一个高转化率的电商详情页（参考天猫/京东超级品牌日级别详情页设计）。

## 商品信息
- 品类：{product_info.get('category', '未知')}
- 风格：{product_info.get('style_analysis', '')}
- 卖点：{selling_points}
- 特征：{', '.join(product_info.get('features', []))}

## 设计风格
{style_desc}

## 需要模块
{modules_text}

## ⚠️ prompt撰写规范（极其重要！）

每个模块的 prompt 必须是**专业摄影级别的英文描述**，严格遵循以下模板结构：

```
Ultra-realistic [shot type] photograph of the product [action/placement description],
[background/environment description],
shot with [lens spec, e.g. 85mm prime lens, f/2.8],
[lighting setup, e.g. three-point softbox lighting with warm key light from upper left],
[color tone/mood, e.g. warm golden hour tones],
[additional atmosphere, e.g. shallow depth of field, bokeh background],
photorealistic commercial photography, 8K quality
```

### 各模块prompt风格要求（每个必须截然不同！）：

**hero首屏** — 史诗级商业大片感
- 广角镜头(24mm wide-angle)，产品居中偏下，大量负空间
- 戏剧化灯光：rim light + volumetric fog/light rays
- 宏大背景：大理石台面/无限延伸的抽象空间/渐变色彩背景
- 色调：深色调或高对比度

**selling_point卖点** — 每个卖点必须用完全不同的视觉手法！从以下手法中选择不同的：
- 手法A：微距特写(100mm macro, f/4) — 极近距离展示材质纹理/缝线/面料细节，浅景深
- 手法B：动态抓拍(1/500s shutter) — 产品在使用中的动态瞬间，有运动模糊
- 手法C：45度俯拍(bird's eye tilted 45°) — 产品搭配精心摆放的配件道具flat lay
- 手法D：侧面剪影(side profile, backlit) — 逆光轮廓，突出产品线条和形态
- 手法E：环境肖像(35mm, f/1.8) — 产品融入精心布置的场景中，背景大虚化

**scene场景** — 真实生活方式摄影
- 纪实风格镜头(35mm or 50mm)，自然光线
- 真实场景：客厅/咖啡馆/户外草地/办公桌/厨房操作台等
- 有人物手部或局部入镜（但不露脸），增加使用感
- 暖色调自然光，有窗户光或golden hour光线

### 色调差异化规则
模块之间的色调必须交替变化，禁止连续两个模块使用相似色调：
- 深色系(dark moody) → 浅色系(bright airy) → 暖色系(warm golden) → 冷色系(cool blue) → 中性色(neutral earth tones)

## 输出JSON格式（只输出JSON，不要其他内容）：
{{
  "modules": [
    {{
      "type": "hero",
      "title": "6-8字大标题，有力量感",
      "subtitle": "12-15字副标题，补充说明",
      "prompt": "严格按照上述模板写的英文摄影prompt，50-80词，包含镜头参数+灯光+色调+氛围，末尾加 no text no watermark no logo",
      "text_content": "2-3句精炼营销文案，突出核心价值"
    }},
    {{
      "type": "selling_point",
      "title": "6-8字卖点标题",
      "subtitle": "卖点副标题",
      "prompt": "英文摄影prompt，必须与其他模块视觉手法完全不同，末尾加 no text no watermark no logo",
      "text_content": "2-3句卖点具体描述"
    }},
    {{
      "type": "params",
      "title": "产品参数",
      "params": [{{"name": "参数名", "value": "参数值"}}]
    }},
    {{
      "type": "scene",
      "title": "6-8字场景标题",
      "subtitle": "场景副标题",
      "prompt": "英文生活方式摄影prompt，真实场景+自然光线，末尾加 no text no watermark no logo",
      "text_content": "场景描述文案"
    }}
  ]
}}

只生成用户选择的模块类型，总共5-8个模块。每个prompt末尾必须包含"no text no watermark no logo"。"""

        try:
            response = await asyncio.to_thread(
                Generation.call,
                model=settings.QWEN_TEXT_MODEL,
                messages=[
                    {"role": "system", "content": "你是顶级电商视觉总监，精通商业摄影和详情页转化设计。你的prompt必须像给专业摄影师的拍摄brief一样精确——包含镜头焦距、光圈、灯光方案、色调情绪。请严格输出JSON格式。"},
                    {"role": "user", "content": prompt},
                ],
                result_format="message",
            )

            if response is None:
                logger.error("[QWEN-TEXT] Detail page planning returned None")
                return {"modules": []}

            if hasattr(response, 'status_code') and response.status_code != 200:
                logger.error(f"[QWEN-TEXT] Detail page planning error: {getattr(response, 'code', '?')}")
                return {"modules": []}

            content = response.output.choices[0].message.content.strip()
            if content.startswith("```json"):
                content = content[7:]
            if content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]
            return json.loads(content.strip())
        except Exception as e:
            logger.error(f"[QWEN-TEXT] Detail page planning error: {e}")
            return {"modules": []}

    async def generate_video_script(self, product_info: dict, images: list[str]) -> dict:
        """Generate video storyboard script."""
        prompt = f"""基于以下商品信息，生成一个15-30秒的商品短视频分镜脚本：

商品品类：{product_info.get('category', '未知')}
商品特征：{', '.join(product_info.get('features', []))}
可用素材数量：{len(images)}张图片

请输出JSON格式（不要输出其他内容）：
{{
  "total_duration": 20,
  "scenes": [
    {{
      "scene_id": 1,
      "image_index": 0,
      "effect": "zoom_in",
      "text": "画面上的文字",
      "voiceover": "配音文本",
      "duration": 3
    }}
  ]
}}

请生成5-8个分镜，动效可选：zoom_in, zoom_out, pan_left, pan_right, fade_in, fade_out"""

        try:
            response = await asyncio.to_thread(
                Generation.call,
                model=settings.QWEN_TEXT_MODEL,
                messages=[
                    {"role": "system", "content": "你是一个短视频创意专家。请严格输出JSON格式。"},
                    {"role": "user", "content": prompt},
                ],
                result_format="message",
            )

            if response is None:
                logger.error("[QWEN-TEXT] Video script generation returned None")
                return {"total_duration": 15, "scenes": []}

            if hasattr(response, 'status_code') and response.status_code != 200:
                logger.error(f"[QWEN-TEXT] Video script error: {getattr(response, 'code', '?')}")
                return {"total_duration": 15, "scenes": []}

            content = response.output.choices[0].message.content.strip()
            if content.startswith("```json"):
                content = content[7:]
            if content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]
            return json.loads(content.strip())
        except Exception as e:
            logger.error(f"[QWEN-TEXT] Video script generation error: {e}")
            return {"total_duration": 15, "scenes": []}

    def _fallback_analysis(self, selling_points: str) -> dict:
        """Fallback when VL model fails. Uses high-quality background-only prompts."""
        logger.warning("[QWEN-VL] ⚠️ _fallback_analysis called - using generic backgrounds")
        return {
            "category": "通用商品",
            "product_name": "",
            "appearance": selling_points or "商品",
            "style_analysis": "现代简约风格",
            "colors": ["白色", "灰色"],
            "features": selling_points.split("，")[:3] if selling_points else ["品质优良"],
            "schemes": [
                {
                    "name": "简约白底",
                    "style": "简约",
                    "description": "纯白背景，精致光效",
                    "bg_prompt": "Premium white studio environment with layered depth: glossy reflective floor surface, floating translucent geometric crystal shapes in mid-air, soft volumetric light rays from upper right, subtle rainbow light prism effect, scattered micro light particles, three-point professional photography lighting with rim light accent, ultra-clean commercial product photography with depth and atmosphere",
                    "text_overlay": "品质之选",
                },
                {
                    "name": "场景化",
                    "style": "场景",
                    "description": "温馨生活场景，层次丰富",
                    "bg_prompt": "Elegant modern living room vignette with rich layering: warm wooden shelf with curated decor objects, lush green plant in ceramic pot, soft golden hour window light with visible light rays, scattered flower petals in foreground, blurred cozy interior with warm bokeh lights in far background, fabric texture detail nearby, editorial lifestyle photography with cinematic depth of field",
                    "text_overlay": "生活好物",
                },
                {
                    "name": "轻奢感",
                    "style": "轻奢",
                    "description": "高端深色质感，金色点缀",
                    "bg_prompt": "Opulent dark marble surface with dramatic gold veining, floating gold dust particles catching light, soft warm rim lighting from behind creating product halo, crystal glass prism refracting rainbow light nearby, deep moody atmosphere with dark charcoal tones, scattered luxury fabric or velvet draping, warm bokeh light orbs in background, premium boutique display with cinematic lighting",
                    "text_overlay": "匠心品质",
                },
                {
                    "name": "渐变色",
                    "style": "渐变",
                    "description": "梦幻渐变，气泡光效",
                    "bg_prompt": "Dreamy smooth gradient from soft periwinkle blue to gentle lavender to pale pink, floating translucent soap bubbles or glass spheres catching light, delicate sparkle particles scattered throughout, soft lens flare accent, ethereal volumetric mist, subtle iridescent light reflections, modern and clean aesthetic with magical atmosphere, studio product photography with depth",
                    "text_overlay": "时尚精选",
                },
                {
                    "name": "自然清新",
                    "style": "自然",
                    "description": "自然光线，生机盎然",
                    "bg_prompt": "Sunlit natural wooden table with rich grain texture, fresh green leaves and small wildflowers scattered in foreground, golden hour sunlight streaming through with visible warm light rays, water droplets on leaf surface, soft green foliage with dreamy bokeh blur in background, floating dandelion seeds, rustic linen fabric nearby, organic lifestyle photography with vibrant natural atmosphere",
                    "text_overlay": "自然之选",
                },
            ],
        }
