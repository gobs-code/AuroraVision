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

import os

settings = get_settings()
dashscope.api_key = settings.QWEN_API_KEY
os.environ["DASHSCOPE_API_KEY"] = settings.QWEN_API_KEY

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
                "content": [{"text": "你是顶级商业摄影师兼电商视觉总监，精通三点灯光、商业产品摄影和色彩理论。你设计的背景方案要像给专业摄影棚的拍摄brief——包含灯光参数、材质、色温、景深描述。商品会单独抠图合成到背景上，你只需设计背景环境。"}],
            },
            {
                "role": "user",
                "content": [
                    *[{"image": url} for url in image_urls[:3]],
                    {
                        "text": f"""分析图中商品，然后为它设计5套**完全不同拍摄风格**的电商主图方案。

商品卖点：{selling_points}

## ⚠️ 核心规则
- bg_prompt只描述【背景环境+构图+角度】，绝对不要描述商品本身
- bg_prompt中绝对不要包含任何中文、数字、文案、卖点文字
- 所有背景必须是**静态**的，禁止动态元素（速度线、运动模糊、爆炸效果、粒子特效）
- 禁止抽象艺术元素（几何飞溅、霓虹光带、电流效果）
- 背景要像天猫超级品牌日/京东旗舰店的真实产品照片——专业、高级、有质感

## ⚠️ 最重要：5套方案必须在【构图+角度+景别】上完全不同！

不是简单换背景！每套方案的拍摄手法、镜头视角、产品占比、空间关系都要有明显区别。

## bg_prompt撰写规范

每个bg_prompt必须60-90个英文单词，必须包含：
1. **camera angle & composition**（拍摄角度和构图方式）
2. **surface/environment**（台面/环境描述）
3. **lighting setup**（灯光方案）
4. **foreground & background elements**（前景背景元素）
5. 末尾必须加 "no text no characters no words no watermark no logo"

## 5套方案——每套的拍摄手法截然不同

### 方案1: 正面棚拍（name=纯净棚拍, style=简约）
拍摄手法: 经典正面平视，产品居中占画面70%，纯白影棚
构图: 正面平视 eye-level，产品正中央，留白干净
参考: "Eye-level front-facing shot, product perfectly centered occupying 70 percent of frame, pristine white infinity cove studio, glossy acrylic surface with subtle mirror reflection, three-point softbox lighting at 5600K, soft key light from upper left at 45 degrees, gentle fill from right, delicate rim light for edge glow, ultra-clean commercial photography, shot with 85mm f/8, 8K resolution, no text no characters no words no watermark no logo"

### 方案2: 45°生活场景（name=生活场景, style=场景）
拍摄手法: 45°俯拍视角，产品偏左放在真实生活场景中，大量环境道具
构图: 45°高角度俯拍，产品偏左占画面40%，右侧和背景有丰富道具和环境
参考: "45-degree elevated angle looking down, product placed on left side occupying 40 percent of frame, elegant modern living space with warm walnut wood surface, golden hour window light from left with visible rays, ceramic vase with eucalyptus in right foreground slightly blurred, textured linen cloth, blurred warm interior with soft bokeh, shot with 35mm f/2.8 for wide environmental context, editorial lifestyle photography, no text no characters no words no watermark no logo"
注意: 根据商品品类选择最合理的生活场景

### 方案3: 微距特写（name=质感特写, style=轻奢）
拍摄手法: 超近距离微距，只拍产品局部细节/质感，极浅景深
构图: 微距近拍，产品局部占满整个画面，f/1.4极浅景深突出材质纹理
参考: "Extreme close-up macro shot filling entire frame with product surface detail and texture, ultra-shallow f/1.4 depth of field with only sharp focus on front edge, dark emperador marble underneath visible at edges, dramatic single spot light from upper right creating strong highlight and deep shadow on product surface, rich warm amber color grading, cinematic moody atmosphere, shot with 100mm macro lens, premium luxury detail photography, no text no characters no words no watermark no logo"

### 方案4: 俯拍平摊（name=创意平摊, style=创意）
拍摄手法: 90°正俯拍（flat lay），产品和配饰整齐排列，像杂志平摊大片
构图: 正上方90°俯拍 top-down，产品在中央偏上，周围散落相关配饰/道具
参考: "Perfect top-down 90-degree overhead flat lay shot, product centered in upper portion, surrounded by carefully styled accessories and props arranged in organized scatter pattern on clean matte surface, even soft diffused overhead lighting eliminating harsh shadows, subtle colored paper or fabric backdrop matching product aesthetic, styled like Kinfolk or Cereal magazine editorial, shot with 50mm f/4, flat lay product photography, no text no characters no words no watermark no logo"
注意: 根据商品品类选择合理的周边配饰道具

### 方案5: 氛围广角（name=氛围大片, style=氛围）
拍摄手法: 低角度仰拍，产品偏小但气氛震撼，像品牌广告大片
构图: 低角度仰拍 low-angle，产品在画面下部占30%，上方是壮观的氛围背景
参考: "Low angle hero shot looking slightly upward, product in lower third of frame appearing powerful and iconic, expansive atmospheric background with smooth gradient sky transitioning from deep teal to warm sunset gold, volumetric fog at base level, delicate golden bokeh particles floating in mid-air, dramatic back light creating radiant halo silhouette around product, epic cinematic color grading, shot with 24mm f/2.0 wide angle, brand campaign advertising aesthetic, no text no characters no words no watermark no logo"

请输出JSON格式（只输出JSON，不要输出其他内容）：
{{
  "category": "商品具体品类",
  "product_name": "商品名称或品牌（如果可见）",
  "appearance": "商品外观简述",
  "style_analysis": "整体风格分析",
  "colors": ["主色调1", "主色调2"],
  "features": ["核心特征1", "核心特征2", "核心特征3"],
  "schemes": [
    {{
      "name": "方案名称",
      "style": "简约/场景/轻奢/创意/氛围",
      "description": "方案一句话描述",
      "bg_prompt": "60-90词英文prompt，必须在开头描述camera angle和composition（如eye-level/45-degree/macro/top-down/low-angle），末尾必须加 no text no characters no words no watermark no logo",
      "text_overlay": "4-6字中文促销文案"
    }}
  ]
}}

⚠️ 最终检查清单：
1. 5个bg_prompt的【拍摄角度】必须全部不同（正面/45°/微距/俯拍/仰拍）
2. 5个bg_prompt的【产品占比】必须有差异（70%/40%/满屏/居中/30%）
3. 每个bg_prompt都包含camera angle + composition + lighting + 前景背景 + 色调
4. 每个bg_prompt末尾有 "no text no characters no words no watermark no logo"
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
                                       save_path: str, text_overlay: str = "") -> str:
        """Use Gemini 3.1 Flash Image Preview to generate a product photo with background.

        Sends the product RGBA image + prompt to Gemini via OpenAI-compatible streaming API.
        Gemini generates a complete e-commerce product photo with the product naturally
        placed on the described background.

        If text_overlay is provided, the prompt instructs Gemini to natively render
        the text into the image as an integrated design element.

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

            # Build text instruction based on whether text_overlay is provided
            if text_overlay and text_overlay.strip():
                text_instruction = (
                    f"\n\n🎨 TEXT DESIGN (CRITICAL):\n"
                    f"- Integrate the text \"{text_overlay}\" as a NATURAL DESIGN ELEMENT of the image\n"
                    f"- The text should feel like it was designed by a professional graphic designer as part of the composition\n"
                    f"- Text style must match the overall mood and aesthetic of the scene — same color palette, lighting feel\n"
                    f"- Use elegant, premium typography — think Apple product pages, Nike campaigns, luxury brand ads\n"
                    f"- Position text in the lower-left or lower portion of the image, away from the product\n"
                    f"- Text should have subtle depth: slight shadow, glow, or transparency to blend with the background\n"
                    f"- Chinese characters must be rendered CORRECTLY and clearly legible\n"
                    f"- The text should enhance the composition, NOT look like a sticker pasted on top\n"
                    f"- Do NOT add any OTHER text besides \"{text_overlay}\" — no brand names, prices, or extra annotations\n"
                )
            else:
                text_instruction = (
                    f"\n\n⚠️ ABSOLUTE RULES:\n"
                    f"- ZERO text of any kind in the image — no letters, numbers, Chinese characters, watermarks, logos, labels, price tags, or promotional text\n"
                    f"- Do NOT add any text overlays, brand names, or annotations\n"
                )

            prompt_text = (
                f"You are a world-class commercial product photographer. "
                f"Take this product image (transparent background) and create a photorealistic "
                f"e-commerce product photograph.\n\n"
                f"CREATIVE DIRECTION (follow this EXACTLY — it specifies camera angle, composition, and framing):\n{bg_prompt}\n\n"
                f"REQUIREMENTS:\n"
                f"- Preserve the product EXACTLY as shown — same shape, color, texture, proportions. Do NOT alter or reimagine the product\n"
                f"- Focus on the MAIN product body only — ignore floating separate parts\n"
                f"- FOLLOW the camera angle and composition described in CREATIVE DIRECTION above (it may specify eye-level, 45-degree, macro close-up, top-down flat lay, or low-angle — obey it precisely)\n"
                f"- FOLLOW the product size/framing described above (it may say 70%, 40%, or 30% of frame — obey it)\n"
                f"- Natural realistic shadows and contact shadows\n"
                f"- Color grading should match the mood described above\n"
                f"- Photorealistic commercial photography quality\n"
                f"{text_instruction}\n"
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
                                       save_path: str, video_duration: int = 30) -> str:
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

            # 压缩图片到 720p，减少上传体积加速视频生成
            from PIL import Image
            import io
            with Image.open(local_path) as img:
                # 转 RGB（去掉 alpha 通道减小体积）
                if img.mode in ("RGBA", "P", "LA"):
                    img = img.convert("RGB")
                # 缩到最大 720p
                max_dim = 720
                if max(img.size) > max_dim:
                    ratio = max_dim / max(img.size)
                    new_size = (int(img.size[0] * ratio), int(img.size[1] * ratio))
                    img = img.resize(new_size, Image.LANCZOS)
                buf = io.BytesIO()
                img.save(buf, format="JPEG", quality=85)
                img_bytes = buf.getvalue()
            img_b64 = base64.b64encode(img_bytes).decode("utf-8")
            img_type = "jpeg"
            logger.info(f"[GROK-VIDEO] Image compressed to {len(img_bytes)//1024}KB for upload")

            # 映射时长到API支持的秒数区间
            duration_str = f"{video_duration}s"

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
                "generation_config": {
                    "duration": duration_str,
                },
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

    async def generate_video_script(self, product_info: dict, images: list[str], video_duration: int = 30) -> dict:
        """Generate video storyboard script for Ken Burns fallback rendering."""
        category = product_info.get('category', '未知')
        features = ', '.join(product_info.get('features', []))
        num_images = len(images)

        # 根据时长动态调整分镜数量和节奏
        if video_duration <= 15:
            scene_count = "3-5"
            opening = "开场1-2秒"
            middle = f"中段{video_duration - 4}秒"
            closing = "收尾2秒"
        elif video_duration >= 60:
            scene_count = "12-16"
            opening = "开场3-5秒"
            middle = f"中段{video_duration - 10}秒"
            closing = "收尾5秒"
        else:
            scene_count = "6-10"
            opening = "开场2-3秒"
            middle = f"中段{video_duration - 6}秒"
            closing = "收尾3秒"

        prompt = f"""你是顶级电商短视频导演。基于以下商品信息，设计一个严格{video_duration}秒的商品展示短视频分镜脚本。
这是一个用Ken Burns效果（缩放+平移）制作的高级感幻灯片视频。

## 商品信息
- 品类：{category}
- 特征：{features}
- 可用素材：{num_images}张图片（编号0到{num_images-1}）

## ⚠️ 时长硬性要求
所有分镜的 duration 之和必须精确等于 {video_duration} 秒，不能多也不能少！

## 分镜设计原则（参考天猫/抖音爆款短视频节奏）

### 节奏要求
- {opening}：快速抓住注意力，用最震撼的全景图，慢速zoom_in聚焦产品
- {middle}：交替使用不同运镜（zoom_in → pan_left → zoom_out → pan_right），节奏感强
- {closing}：回到全景，慢速zoom_out，配合总结性文案

### 文案要求
- text字段：简短有力的屏幕文字，每条不超过8个中文字
- voiceover字段：口播文案，自然口语化，每条15-25字
- 开场文案要有悬念或共鸣（如"你还在穿普通的XX？"）
- 中段文案突出卖点差异化
- 结尾文案引导行动（如"点击下方立即体验"）

### 运镜选择策略
- zoom_in: 从全景到特写，适合展示细节/材质/做工
- zoom_out: 从特写到全景，适合展示整体造型/全貌
- pan_left: 水平滑动，适合展示产品全长/多角度
- pan_right: 水平反向滑动，制造视觉变化
- fade_in: 淡入，适合开场或转场
- fade_out: 淡出，适合结尾

请输出JSON格式（只输出JSON，不要其他内容）：
{{
  "total_duration": {video_duration},
  "scenes": [
    {{
      "scene_id": 1,
      "image_index": 0,
      "effect": "zoom_in",
      "text": "8字以内屏幕文字",
      "voiceover": "15-25字口播文案",
      "duration": 3
    }}
  ]
}}

生成{scene_count}个分镜，所有duration之和必须精确等于{video_duration}秒。image_index在0到{num_images-1}之间轮换使用。"""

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
                return {"total_duration": video_duration, "scenes": []}

            if hasattr(response, 'status_code') and response.status_code != 200:
                logger.error(f"[QWEN-TEXT] Video script error: {getattr(response, 'code', '?')}")
                return {"total_duration": video_duration, "scenes": []}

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
            return {"total_duration": video_duration, "scenes": []}

    def _fallback_analysis(self, selling_points: str) -> dict:
        """Fallback when VL model fails. Uses professional photography prompts."""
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
                    "name": "纯净棚拍",
                    "style": "简约",
                    "description": "经典正面棚拍，纯白影棚",
                    "bg_prompt": "Eye-level front-facing shot, product perfectly centered occupying 70 percent of frame, pristine white infinity cove studio, glossy acrylic surface with subtle mirror reflection, three-point softbox lighting at 5600K, soft key light from upper left at 45 degrees, gentle fill from right, delicate rim light for edge glow, ultra-clean commercial photography, shot with 85mm f/8, 8K resolution, no text no characters no words no watermark no logo",
                    "text_overlay": "品质之选",
                },
                {
                    "name": "生活场景",
                    "style": "场景",
                    "description": "45°俯拍，温馨生活空间",
                    "bg_prompt": "45-degree elevated angle looking down, product placed on left side occupying 40 percent of frame, elegant modern living room with warm walnut wood surface, golden hour window light from left with visible rays, ceramic vase with eucalyptus in right foreground slightly blurred, textured linen cloth, blurred warm interior with soft bokeh, shot with 35mm f/2.8 for wide environmental context, editorial lifestyle photography, no text no characters no words no watermark no logo",
                    "text_overlay": "生活好物",
                },
                {
                    "name": "质感特写",
                    "style": "轻奢",
                    "description": "微距特写，极浅景深突出质感",
                    "bg_prompt": "Extreme close-up macro shot filling entire frame with product surface detail and texture, ultra-shallow f/1.4 depth of field with only sharp focus on front edge, dark emperador marble underneath visible at edges, dramatic single spot light from upper right creating strong highlight and deep shadow on product surface, rich warm amber color grading, cinematic moody atmosphere, shot with 100mm macro lens, premium luxury detail photography, no text no characters no words no watermark no logo",
                    "text_overlay": "匠心品质",
                },
                {
                    "name": "创意平摊",
                    "style": "创意",
                    "description": "90°正俯拍flat lay，杂志风排列",
                    "bg_prompt": "Perfect top-down 90-degree overhead flat lay shot, product centered in upper portion of frame, surrounded by carefully styled small accessories and props arranged in organized scatter pattern on clean matte white surface, even soft diffused overhead lighting eliminating harsh shadows, subtle natural elements like dried flowers and fabric swatches nearby, styled like Kinfolk magazine editorial, shot with 50mm f/4, flat lay product photography, no text no characters no words no watermark no logo",
                    "text_overlay": "时尚精选",
                },
                {
                    "name": "氛围大片",
                    "style": "氛围",
                    "description": "低角度仰拍，品牌广告大片感",
                    "bg_prompt": "Low angle hero shot looking slightly upward, product in lower third of frame appearing powerful and iconic, expansive atmospheric background with smooth gradient transitioning from deep teal to warm sunset gold, volumetric fog at base level, delicate golden bokeh particles floating in mid-air, dramatic back light creating radiant halo silhouette, epic cinematic color grading, shot with 24mm f/2.0 wide angle, brand campaign advertising aesthetic, no text no characters no words no watermark no logo",
                    "text_overlay": "自然之选",
                },
            ],
        }
