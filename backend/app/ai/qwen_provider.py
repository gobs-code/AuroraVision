import json
import logging
import asyncio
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

⚠️ 重要说明：
- 商品图片会自动抠图（去除背景），然后合成到AI生成的背景上
- 所以每个scheme的 bg_prompt 只需要描述【背景场景】，不要描述商品本身！
- 背景要和商品品类搭配（如运动鞋配运动场景、化妆品配优雅背景）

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
      "bg_prompt": "英文prompt，只描述背景场景，不要包含商品！例如 'Clean pure white studio background with soft gradient shadow, professional product photography lighting, minimalist'",
      "text_overlay": "图片上的中文促销文案，10字以内"
    }}
  ]
}}

5套方案的背景风格（bg_prompt一定要非常详细，至少50个英文单词，包含灯光、材质、氛围、色彩等细节）：
1. 简约白底：纯白/浅灰渐变背景，柔和阴影，三点专业摄影灯光，干净高级
2. 场景化：与商品品类相关的真实生活场景（如运动鞋→跑道/健身房，食品→厨房/餐桌），要有景深虚化
3. 轻奢感：深色大理石/丝绒/金属质感背景，高端氛围，暗调光线，金色点缀
4. 渐变色：与商品主色调搭配的柔和渐变色背景，现代时尚，科技感
5. 户外/自然：自然光线下的户外场景（如草地/天空/木桌），清新自然，阳光温暖

bg_prompt示例（要求这个级别的详细程度）：
"Clean pure white studio background with three-point professional photography lighting setup, very soft gradient shadow at bottom, subtle reflection on glossy white surface, ultra minimal, 8K high resolution product photography, commercial advertising quality"
"Elegant dark marble surface with gold veining, dramatic rim lighting from behind, deep moody atmosphere, dark navy and black tones with warm gold accents, luxury boutique product display, soft bokeh lights in background, ultra premium feel"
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

        prompt = f"""基于以下商品信息，规划一个电商详情页结构：

商品品类：{product_info.get('category', '未知')}
风格分析：{product_info.get('style_analysis', '')}
商品卖点：{selling_points}
核心特征：{', '.join(product_info.get('features', []))}

设计风格要求：{style_desc}

需要包含以下模块：
{modules_text}

请输出JSON格式（不要输出其他内容）：
{{
  "modules": [
    {{
      "type": "hero",
      "title": "首屏大图标题",
      "description": "首屏描述",
      "prompt": "用于AI生图的英文prompt，风格要{style_desc}",
      "text_content": "首屏文案"
    }},
    {{
      "type": "selling_point",
      "title": "卖点模块标题",
      "description": "卖点描述",
      "prompt": "用于AI生图的英文prompt",
      "text_content": "卖点详细文案"
    }},
    {{
      "type": "params",
      "title": "参数规格",
      "params": [{{"name": "参数名", "value": "参数值"}}]
    }},
    {{
      "type": "scene",
      "title": "使用场景",
      "description": "场景描述",
      "prompt": "用于AI生图的英文prompt",
      "text_content": "场景文案"
    }}
  ]
}}

只生成用户选择的模块类型，总共5-8个模块。所有AI生图prompt都要体现"{style_desc}"的视觉风格。"""

        try:
            response = await asyncio.to_thread(
                Generation.call,
                model=settings.QWEN_TEXT_MODEL,
                messages=[
                    {"role": "system", "content": "你是一个电商详情页设计专家。请严格输出JSON格式。"},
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
                    "description": "纯白背景，突出商品",
                    "bg_prompt": "Clean pure white studio background with three-point professional photography lighting setup, very soft gradient shadow at bottom, subtle reflection on glossy white surface, ultra minimal composition, 8K high resolution product photography, commercial advertising quality, neutral color temperature",
                    "text_overlay": "品质之选",
                },
                {
                    "name": "场景化",
                    "style": "场景",
                    "description": "温馨生活场景背景",
                    "bg_prompt": "Warm cozy modern living room interior background, soft natural daylight streaming through large windows, beautiful bokeh effect, light beige and cream tones, wooden accents, green plants slightly blurred in background, depth of field, lifestyle product photography, editorial quality, inviting atmosphere",
                    "text_overlay": "生活好物",
                },
                {
                    "name": "轻奢感",
                    "style": "轻奢",
                    "description": "高端深色质感背景",
                    "bg_prompt": "Elegant dark marble surface with subtle gold veining, dramatic rim lighting from behind creating a halo effect, deep moody atmosphere with dark navy and charcoal black tones, warm gold accent lights, luxury boutique product display setting, soft bokeh pin lights in far background, ultra premium feel, Vogue magazine editorial style",
                    "text_overlay": "匠心品质",
                },
                {
                    "name": "渐变色",
                    "style": "渐变",
                    "description": "柔和渐变色背景",
                    "bg_prompt": "Smooth ethereal gradient background transitioning from soft periwinkle blue to gentle lavender purple to light rose pink, modern minimalist aesthetic, subtle light rays creating depth, clean futuristic product photography backdrop, fashion brand advertising quality, soft diffused studio lighting",
                    "text_overlay": "时尚精选",
                },
                {
                    "name": "自然清新",
                    "style": "自然",
                    "description": "户外自然光线背景",
                    "bg_prompt": "Beautiful natural outdoor setting with warm golden hour sunlight, lush green leaves with gorgeous bokeh in background, rustic light wooden table surface with natural grain texture, fresh and organic atmosphere, dappled sunlight creating warm shadows, professional lifestyle product photography with shallow depth of field",
                    "text_overlay": "自然之选",
                },
            ],
        }
