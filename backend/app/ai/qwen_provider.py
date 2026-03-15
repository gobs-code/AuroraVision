import json
import logging
import asyncio
import base64
import httpx
import dashscope
from dashscope import ImageSynthesis, Generation, MultiModalConversation, VideoSynthesis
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
                "content": [{"text": "你是资深电商运营+产品摄影师，在天猫、京东、淘宝上操盘过大量爆款商品的主图设计。你非常了解电商平台的主图规范：第1张是首图（决定点击率）、第2张是场景/卖点图、第3张是细节图、第4张是多角度图、第5张是白底图（平台推荐必须）。你设计的背景方案必须像真实电商平台上在售商品的主图——干净、专业、真实，绝不做艺术化处理。商品会单独抠图合成到背景上，你只需设计背景环境。"}],
            },
            {
                "role": "user",
                "content": [
                    *[{"image": url} for url in image_urls[:3]],
                    {
                        "text": f"""分析图中商品，然后为它设计6套电商主图方案。

商品卖点：{selling_points}

## ⚠️ 核心规则（必须严格遵守）
- bg_prompt只描述【背景环境+构图+角度】，绝对不要描述商品本身
- bg_prompt中绝对不要包含任何中文、数字、文案、卖点文字
- 所有背景必须是**静态**的，禁止动态元素（速度线、运动模糊、爆炸效果、粒子特效）
- 禁止抽象艺术元素（几何飞溅、霓虹光带、电流效果、雾气、光晕、金色粒子、梦幻光效）
- ⚠️ 必须像天猫旗舰店/京东自营店真实在售商品的主图——你打开淘宝/天猫/京东，看到的真实商品主图长什么样，就生成什么样

## ⚠️⚠️ 品类专属背景规则（必须遵守！）

根据商品品类，背景选择必须不同：

**服装/鞋帽/箱包品类：**
- 首图：纯白/浅灰纯色影棚背景，柔和均匀布光，绝不要任何场景元素
- 场景图：木地板/衣架/叠放在简洁桌面/挂在白墙衣钩上，旁边放简单配饰（手表、围巾、帽子）
- ⛔ 严禁：云朵、天空、梦幻光效、渐变彩色背景、科幻元素、户外自然风景、粒子效果
- ⛔ 严禁：任何看起来像壁纸/海报/艺术作品的背景
- ✅ 正确参考：优衣库/ZARA/Nike天猫旗舰店的真实主图风格

**3C数码/电子产品品类：**
- 首图：纯色深灰/黑色/白色高端影棚背景，产品居中
- 场景图：办公桌、书桌、咖啡桌等桌面场景，搭配笔记本/鼠标/咖啡杯等办公道具
- ⛔ 严禁：霓虹灯、电路板纹理、科技感光线、赛博朋克风格

**食品/饮料品类：**
- 首图：纯白或浅色干净背景
- 场景图：厨房台面/餐桌/木质砧板，搭配新鲜食材/餐具/餐巾
- ⛔ 严禁：非食品相关的任何元素

**美妆/护肤品类：**
- 首图：纯白或浅粉/浅米色背景
- 场景图：大理石台面/梳妆台/浴室台面，搭配鲜花/棉垫/毛巾
- ⛔ 严禁：暗色调、戏剧性灯光

**家居/家纺品类：**
- 首图：纯白背景
- 场景图：客厅/卧室/阳台等真实家居场景
- ⛔ 严禁：空旷的工业风/仓库感场景

## ⚠️ 重要：参照真实电商平台的5张主图逻辑

淘宝/天猫/京东的5张主图有明确的行业规范，不是随意拍5个不同角度。请严格按以下逻辑设计：

## 5张主图方案——遵循电商行业标准

### 方案1: 首图点击（name=电商首图, style=首图）
这是搜索结果中第一个看到的图，决定点击率。
要求: 正面平视，产品居中占画面60-70%，背景干净简洁（纯色/浅渐变），突出产品本身
参考: "Eye-level front-facing shot, product centered occupying 65 percent of frame, clean solid light gray to white gradient background, product placed on clean white surface, soft even studio lighting from above and both sides eliminating harsh shadows, product fully visible with every detail sharp, clean commercial e-commerce product photography like Tmall flagship store listing, NO human NO model NO mannequin, product displayed as physical item, shot with 85mm f/8, no text no characters no words no watermark no logo"

### 方案2: 卖点场景（name=场景展示, style=场景）
展示产品在真实使用场景中的样子，让买家产生代入感。
要求: 45°俯拍，产品放在与品类匹配的真实场景中（桌面/厨房/客厅/办公桌等），搭配2-3个场景道具
参考: "45-degree elevated angle, product placed as physical item on left side occupying 40 percent of frame, realistic everyday setting matching product category — wooden desk with coffee cup and notebook for tech products OR kitchen counter with fresh ingredients for food products OR living room coffee table for home goods, warm natural window light from left side, shallow depth of field blurring background slightly, product in sharp focus, realistic lifestyle product photography, NO human NO model NO mannequin, no text no characters no words no watermark no logo"
注意: 必须根据商品品类选择最合理的场景——数码产品放办公桌、食品放厨房、家居用品放客厅。服装品类展示平铺/折叠/悬挂，绝不展示人穿着。

### 方案3: 细节特写（name=细节展示, style=细节）
展示产品的材质、工艺、关键设计细节，建立品质信任感。
要求: 近景但产品仍可辨认（占画面50-60%），浅景深聚焦产品某个关键细节（接口/面料/按钮/logo/瓶口等），背景虚化
参考: "Close-up three-quarter angle shot, product fully visible as physical item occupying 55 percent of frame, camera focused on key product detail area showing texture and craftsmanship, shallow depth of field f/2.8 with background softly blurred, neutral light background, clean bright studio lighting highlighting surface texture and material quality, professional product detail photography for e-commerce listing, NO human NO model NO mannequin, no text no characters no words no watermark no logo"

### 方案4: 侧面/背面展示（name=多角度, style=角度）
从不同角度展示产品，让买家全面了解产品外观。
要求: 3/4侧面角度或背面，产品占画面60%，背景干净，展示产品正面看不到的设计元素
参考: "Three-quarter side view or back angle shot, product fully visible as physical item occupying 60 percent of frame showing side or back design details not visible from front, clean pure white or very light gray background, even soft studio lighting from multiple directions, product on simple clean surface, standard e-commerce multi-angle product photography, NO human NO model NO mannequin, no text no characters no words no watermark no logo"

### 方案5: 白底图（name=白底图, style=白底）
⚠️ 第五张必须是白底图！这是淘宝/天猫/京东的硬性要求，白底图才能被平台首页推荐算法抓取。
要求: 纯白背景RGB(255,255,255)，正面平视，产品居中占画面70-80%，无阴影无道具，绝对干净
参考: "Eye-level front-facing shot, product perfectly centered as physical item occupying 75 percent of frame, pure solid white background RGB 255 255 255, absolutely no shadow no reflection no surface visible, product floating on pure white, flat even lighting from all sides eliminating all shadows completely, ultra-clean white background product photo required by Tmall and JD platform standards, NO human NO model NO mannequin, no text no characters no words no watermark no logo"

### 方案6: 色彩对比（name=色彩对比, style=对比色）
用与产品形成鲜明对比的纯色背景，形成视觉冲击力，吸引注意力。
要求: 正面或3/4角度，产品居中占画面65%，背景是与商品主色调互补/对比的纯色或双色渐变
参考: "Front-facing or three-quarter angle shot, product centered as physical item occupying 65 percent of frame, bold solid contrasting color background that creates strong visual contrast with the product color, professional studio lighting, eye-catching commercial product photography, NO human NO model NO mannequin, no text no characters no words no watermark no logo"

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
      "style": "首图/场景/细节/角度/白底/对比色",
      "description": "方案一句话描述",
      "bg_prompt": "60-90词英文prompt，必须在开头描述camera angle和composition，末尾必须加 no text no characters no words no watermark no logo",
      "text_overlay": "4-6字中文促销文案（方案5白底图此字段留空字符串）"
    }}
  ]
}}

⚠️ 最终检查清单：
1. 方案1=首图（正面、浅色干净背景、产品居中占大比例）
2. 方案2=场景图（45°角、真实生活场景+道具、根据品类选场景）
3. 方案3=细节图（近景、浅景深聚焦细节、产品仍可辨认）
4. 方案4=多角度（侧面/背面/3/4角度、白色或浅色背景）
5. 方案5=白底图（纯白背景、正面、无阴影、产品占75%以上）⚠️ 这是平台硬性要求！
6. 方案6=色彩对比（与产品互补色/对比色纯色背景、正面或3/4角度、视觉冲击力强）
7. 每个bg_prompt末尾有 "no text no characters no words no watermark no logo"
7. ❗ 严禁生成模特穿着/佩戴/使用商品的图片！所有bg_prompt中必须加入 "NO human NO model NO mannequin, product displayed as physical item"。即使是服装品类，也必须展示衣物本身（平铺/折叠/悬挂），绝不能出现人穿着。
8. 每张图必须看起来像真实电商平台在售商品的主图——不允许艺术化、梦幻化、电影化的风格
9. 禁止出现以下元素：雾气(fog/mist)、光粒子(particles/bokeh)、光晕(halo/glow)、渐变天空(gradient sky)、戏剧性灯光(dramatic/cinematic lighting)、任何非真实摄影元素
10. 方案2的场景必须与商品品类匹配（数码→办公桌、食品→厨房、家居→客厅、美妆→梳妆台）
11. ⚠️ 服装/鞋帽品类：背景必须是纯色影棚或简洁室内场景，严禁云朵/天空/梦幻光效/渐变彩色/科幻元素！参考优衣库/ZARA天猫旗舰店风格
12. 所有品类的bg_prompt中禁止出现这些词：clouds, sky, dreamy, fantasy, magical, ethereal, cosmic, nebula, aurora, galaxy, sparkle, glitter, fairy, mystical, surreal, abstract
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
            # Wanx 只支持固定尺寸，强制映射到最近的支持尺寸
            _SUPPORTED_SIZES = ["1024*1024", "720*1280", "1280*720"]
            if size not in _SUPPORTED_SIZES:
                # 尝试匹配最接近的，默认用 1024*1024
                try:
                    w, h = map(int, size.split("*"))
                    if w > h:
                        size = "1280*720"
                    elif h > w:
                        size = "720*1280"
                    else:
                        size = "1024*1024"
                except Exception:
                    size = "1024*1024"
                logger.info(f"[WANX] Mapped size to supported: {size}")

            logger.info(f"[WANX] Generating image: prompt={prompt[:80]}..., size={size}")

            kwargs = {
                "n": 1,
                "size": size,
            }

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
                results = getattr(response.output, 'results', [])
                if results and len(results) > 0:
                    url = results[0].url
                    logger.info(f"[WANX] Generated image: {url[:80]}...")
                    return url
                else:
                    logger.error(f"[WANX] API returned 200 but results is empty")
                    return ""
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
                                       save_path: str, text_overlay: str = "",
                                       product_identity: str = "") -> str:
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

            # 产品身份描述
            identity_line = ""
            if product_identity:
                identity_line = f"\nPRODUCT IDENTITY: This is a {product_identity}. The generated image MUST clearly show this exact product.\n"

            prompt_text = (
                f"You are a professional e-commerce product photographer shooting for Tmall, JD.com, or Amazon.\n"
                f"Take the attached product image (transparent background) and create a REALISTIC commercial product photo.\n"
                f"{identity_line}\n"
                f"BACKGROUND SCENE:\n{bg_prompt}\n\n"
                f"⚠️⚠️⚠️ #1 ABSOLUTE TOP PRIORITY — PRODUCT MUST BE PIXEL-PERFECT COPY:\n"
                f"The product in your output MUST be an EXACT, UNCHANGED reproduction of the input product image.\n"
                f"You are ONLY allowed to: (1) place the product onto the background, (2) add realistic shadows beneath it.\n"
                f"You are NOT allowed to modify the product in ANY way — not even 'improving' it.\n"
                f"\n"
                f"ZERO-TOLERANCE PRODUCT FIDELITY RULES:\n"
                f"- The product's silhouette/outline must be IDENTICAL to the input — trace it pixel by pixel\n"
                f"- SHOES (CRITICAL): heel height MUST be exactly the same (do NOT make it taller or shorter), "
                f"heel shape (stiletto/block/wedge/flat/chunky) MUST NOT change, "
                f"sole thickness MUST stay the same, toe shape (pointed/round/square/open) MUST match, "
                f"upper material pattern and stitching MUST be preserved, "
                f"shoe opening angle and height MUST be identical\n"
                f"- CLOTHING: neckline, collar, sleeve length, hem shape, pocket position, button count, "
                f"fabric drape/fold pattern, print/pattern must ALL be exactly the same\n"
                f"- BAGS: handle length, clasp type, flap shape, hardware, stitching pattern must be identical\n"
                f"- MATERIAL & TEXTURE: if the input shows leather, output MUST show the SAME leather texture. "
                f"Suede stays suede, canvas stays canvas, mesh stays mesh. Do NOT change surface finish.\n"
                f"- COLOR: reproduce the EXACT same hue, saturation, and brightness. "
                f"Do NOT make colors warmer/cooler/brighter/darker than the original.\n"
                f"- PROPORTIONS: width-to-height ratio of the product must be IDENTICAL. "
                f"Do NOT stretch, squish, or resize any part disproportionately.\n"
                f"- If any part of the product looks different from the input, THE IMAGE IS A FAILURE.\n"
                f"\n"
                f"📸 PHOTOGRAPHY STYLE:\n"
                f"- The final image must look like a REAL photo shot with a REAL camera in a REAL studio\n"
                f"- Reference: Tmall product listing, JD.com main images, Amazon product photography\n"
                f"- Lighting: soft, even studio lighting — NO dramatic/cinematic/moody lighting\n"
                f"- Colors: natural, true-to-life — NO color grading, NO fantasy palettes\n"
                f"- Mood: clean, professional, commercial — NOT artistic, NOT editorial\n"
                f"\n"
                f"🚫 STRICTLY FORBIDDEN:\n"
                f"- Sky, clouds, sunset, cosmic backgrounds, horizon lines, outdoor landscapes\n"
                f"- Particles, sparkles, glitter, bokeh, light rays, lens flares, golden dust\n"
                f"- Fog, mist, smoke, haze, volumetric effects, glow effects\n"
                f"- Fantasy, sci-fi, surreal, dreamlike, magical, ethereal atmospheres\n"
                f"- CG rendering, 3D graphics, illustration styles\n"
                f"- ANY background element that couldn't exist in a real photography studio\n"
                f"\n"
                f"🚫 NO HUMANS — product displayed as a physical item only, not worn\n"
                f"- Natural realistic contact shadows beneath the product\n"
                f"- Do NOT duplicate/mirror/repeat the product\n"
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

    async def generate_product_scene_creative(self, product_image_path: str, bg_prompt: str,
                                                save_path: str, product_identity: str = "") -> str:
        """Generate a CREATIVE product scene where AI re-renders the product from a NEW ANGLE.

        Unlike generate_product_scene (pixel-perfect copy), this method tells the AI to:
        - Use the input image as a REFERENCE for what the product looks like
        - RE-DRAW the product from a completely different angle/perspective
        - Place it naturally in the described scene

        Used for main images 2-6 where visual diversity is more important than pixel fidelity.
        """
        import re

        api_url = settings.GEMINI_IMAGE_GEN_API_URL
        api_key = settings.GEMINI_IMAGE_GEN_API_KEY

        if not api_key or not api_url:
            logger.warning("[GEMINI-IMG-CREATIVE] No API key or URL configured, skipping")
            return ""

        try:
            local_path = product_image_path
            if local_path.startswith("file://"):
                local_path = local_path[7:]

            with open(local_path, "rb") as f:
                img_bytes = f.read()
            img_b64 = base64.b64encode(img_bytes).decode("utf-8")

            identity_line = ""
            if product_identity:
                identity_line = f"\nPRODUCT: This is a {product_identity}.\n"

            prompt_text = (
                f"You are a professional e-commerce product photographer.\n"
                f"The attached image shows product(s) for REFERENCE — study EVERY ITEM carefully.\n"
                f"{identity_line}\n"
                f"⚠️ IMPORTANT: Include ALL items from the reference. Do NOT omit any item.\n\n"
                f"YOUR TASK: Create a professional product photo showing the SAME product(s) "
                f"in a NEW SCENE from a different angle.\n\n"
                f"SCENE & ANGLE:\n{bg_prompt}\n\n"
                f"🔒 PRODUCT FIDELITY (MOST IMPORTANT):\n"
                f"- The product's SHAPE, SILHOUETTE, and PROPORTIONS must EXACTLY match the reference\n"
                f"- Do NOT change the product's form factor — if it's rectangular keep it rectangular, "
                f"if it has sharp corners keep sharp corners, if it's oval keep it oval\n"
                f"- Same color, same brand markings, same material texture, same design details\n"
                f"- The product must be INSTANTLY RECOGNIZABLE as the exact same product from the reference\n"
                f"- If you are unsure about a detail, copy it exactly from the reference\n\n"
                f"📐 COMPOSITION:\n"
                f"- Show the product from the angle described above\n"
                f"- Product naturally placed on a surface — NOT floating\n"
                f"- Products occupy 40-70% of the frame\n"
                f"- Realistic shadows and reflections\n\n"
                f"📸 STYLE: Professional commercial photography (Tmall/JD/Amazon). "
                f"Soft natural lighting, clean premium feel.\n\n"
                f"🚫 FORBIDDEN:\n"
                f"- Do NOT alter the product's shape, proportions, or silhouette in any way\n"
                f"- Do NOT omit any item from the reference\n"
                f"- No fantasy, sci-fi, particles, glow, fog, smoke\n"
                f"- No text, watermarks, logos, labels\n"
                f"- No humans or body parts\n\n"
                f"Generate the image directly without any explanation."
            )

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

            logger.info(f"[GEMINI-IMG-CREATIVE] Generating creative scene: {bg_prompt[:100]}...")

            # Reuse the same streaming + image extraction logic as generate_product_scene
            collected_content = []
            collected_parts = []

            async with httpx.AsyncClient(timeout=180) as client:
                async with client.stream(
                    "POST", api_url,
                    content=request_body,
                    headers=headers,
                ) as resp:
                    if resp.status_code != 200:
                        body = await resp.aread()
                        logger.error(f"[GEMINI-IMG-CREATIVE] API error {resp.status_code}: {body[:500]}")
                        return ""

                    async for line in resp.aiter_lines():
                        if not line.startswith("data: "):
                            continue
                        data_str = line[6:]
                        if data_str.strip() == "[DONE]":
                            break
                        try:
                            chunk = json.loads(data_str)
                            choices = chunk.get("choices", [])
                            if not choices:
                                continue
                            delta = choices[0].get("delta", {})

                            # Text content
                            if "content" in delta and delta["content"]:
                                collected_content.append(delta["content"])

                            # Multimodal parts
                            if "multimodal_content" in delta:
                                for part in delta["multimodal_content"]:
                                    collected_parts.append(part)
                            if "parts" in delta:
                                for part in delta["parts"]:
                                    collected_parts.append(part)
                        except json.JSONDecodeError:
                            continue

            full_content = "".join(collected_content)

            # === Extract image (same logic as generate_product_scene) ===
            # Method 1: multimodal parts
            for part in collected_parts:
                image_url = part.get("image_url", {})
                url_val = image_url.get("url", "") if isinstance(image_url, dict) else ""
                if url_val.startswith("data:image/"):
                    match = re.match(r"data:image/\w+;base64,(.+)", url_val)
                    if match:
                        img_data = base64.b64decode(match.group(1))
                        with open(save_path, "wb") as f:
                            f.write(img_data)
                        logger.info(f"[GEMINI-IMG-CREATIVE] Saved from multimodal part: {save_path}")
                        return save_path
                elif url_val.startswith("http"):
                    async with httpx.AsyncClient(timeout=60) as dl:
                        r = await dl.get(url_val)
                        if r.status_code == 200:
                            with open(save_path, "wb") as f:
                                f.write(r.content)
                            logger.info(f"[GEMINI-IMG-CREATIVE] Saved from URL: {save_path}")
                            return save_path

                inline = part.get("inline_data", {})
                if inline.get("data"):
                    img_data = base64.b64decode(inline["data"])
                    with open(save_path, "wb") as f:
                        f.write(img_data)
                    logger.info(f"[GEMINI-IMG-CREATIVE] Saved from inline_data: {save_path}")
                    return save_path

            # Method 2: data URI in text
            data_uri_match = re.search(r"data:image/(\w+);base64,([A-Za-z0-9+/=]+)", full_content)
            if data_uri_match:
                img_data = base64.b64decode(data_uri_match.group(2))
                with open(save_path, "wb") as f:
                    f.write(img_data)
                logger.info(f"[GEMINI-IMG-CREATIVE] Saved from data URI in text: {save_path}")
                return save_path

            # Method 3: raw base64
            b64_match = re.search(r"(?:^|[\s\"'])([A-Za-z0-9+/]{500,}={0,2})(?:[\s\"']|$)", full_content)
            if b64_match:
                try:
                    img_data = base64.b64decode(b64_match.group(1))
                    if img_data[:4] in [b'\x89PNG', b'\xff\xd8\xff\xe0', b'\xff\xd8\xff\xe1']:
                        with open(save_path, "wb") as f:
                            f.write(img_data)
                        logger.info(f"[GEMINI-IMG-CREATIVE] Saved from raw base64: {save_path}")
                        return save_path
                except Exception:
                    pass

            # Method 4: HTTP URL
            url_match = re.search(r'(https?://[^\s"\'\]>]+\.(?:png|jpg|jpeg|webp))', full_content)
            if url_match:
                async with httpx.AsyncClient(timeout=60) as dl:
                    r = await dl.get(url_match.group(1))
                    if r.status_code == 200:
                        with open(save_path, "wb") as f:
                            f.write(r.content)
                        logger.info(f"[GEMINI-IMG-CREATIVE] Saved from URL in text: {save_path}")
                        return save_path

            logger.warning(f"[GEMINI-IMG-CREATIVE] Could not extract image. "
                          f"content_len={len(full_content)}, parts={len(collected_parts)}")
            return ""

        except Exception as e:
            logger.error(f"[GEMINI-IMG-CREATIVE] Generation error: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return ""

    async def generate_product_scene_google_gemini(self, product_image_path: str, bg_prompt: str,
                                                     save_path: str, product_identity: str = "") -> str:
        """Generate a product scene using Google's official Gemini API (direct, not proxy).

        This method sends the product image + scene prompt to Google Gemini,
        which can re-render the product from different angles and place it in new scenes.

        Uses the REST API directly (no SDK dependency).
        Returns save_path on success, empty string on failure.
        """
        api_key = settings.GOOGLE_GEMINI_API_KEY
        model = settings.GOOGLE_GEMINI_IMAGE_MODEL

        if not api_key:
            logger.warning("[GOOGLE-GEMINI] No GOOGLE_GEMINI_API_KEY configured, skipping")
            return ""

        try:
            local_path = product_image_path
            if local_path.startswith("file://"):
                local_path = local_path[7:]

            with open(local_path, "rb") as f:
                img_bytes = f.read()
            img_b64 = base64.b64encode(img_bytes).decode("utf-8")

            # Detect mime type
            mime_type = "image/png"
            if local_path.lower().endswith((".jpg", ".jpeg")):
                mime_type = "image/jpeg"
            elif local_path.lower().endswith(".webp"):
                mime_type = "image/webp"

            identity_line = ""
            if product_identity:
                identity_line = f"\nPRODUCT: This is a {product_identity}.\n"

            prompt_text = (
                f"You are a professional e-commerce product photographer.\n"
                f"The attached image shows product(s) for REFERENCE — study EVERY ITEM carefully.\n"
                f"{identity_line}\n"
                f"⚠️ IMPORTANT: Include ALL items from the reference. Do NOT omit any item.\n\n"
                f"YOUR TASK: Create a professional product photo showing the SAME product(s) "
                f"in a NEW SCENE from a different angle.\n\n"
                f"SCENE & ANGLE:\n{bg_prompt}\n\n"
                f"🔒 PRODUCT FIDELITY (MOST IMPORTANT):\n"
                f"- The product's SHAPE, SILHOUETTE, and PROPORTIONS must EXACTLY match the reference\n"
                f"- Do NOT change the product's form factor\n"
                f"- Same color, same brand markings, same material texture, same design details\n"
                f"- The product must be INSTANTLY RECOGNIZABLE as the exact same product\n\n"
                f"📐 COMPOSITION:\n"
                f"- Show the product from the angle described above\n"
                f"- Product naturally placed on a surface — NOT floating\n"
                f"- Products occupy 40-70% of the frame\n"
                f"- Realistic shadows and reflections\n\n"
                f"📸 STYLE: Professional commercial photography. Soft natural lighting, clean premium feel.\n\n"
                f"🚫 FORBIDDEN: No fantasy, sci-fi, particles, glow, fog, smoke, text, watermarks, humans.\n\n"
                f"Generate the image directly."
            )

            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"

            request_body = {
                "contents": [
                    {
                        "parts": [
                            {"text": prompt_text},
                            {
                                "inline_data": {
                                    "mime_type": mime_type,
                                    "data": img_b64
                                }
                            }
                        ]
                    }
                ],
                "generationConfig": {
                    "responseModalities": ["Text", "Image"]
                }
            }

            logger.info(f"[GOOGLE-GEMINI] Generating scene: {bg_prompt[:100]}...")

            async with httpx.AsyncClient(timeout=180) as client:
                resp = await client.post(
                    url,
                    json=request_body,
                    headers={"Content-Type": "application/json"},
                )

                if resp.status_code != 200:
                    logger.error(f"[GOOGLE-GEMINI] API error {resp.status_code}: {resp.text[:500]}")
                    return ""

                result = resp.json()

            # Extract image from response
            candidates = result.get("candidates", [])
            if not candidates:
                logger.warning(f"[GOOGLE-GEMINI] No candidates in response")
                return ""

            parts = candidates[0].get("content", {}).get("parts", [])
            for part in parts:
                inline_data = part.get("inlineData") or part.get("inline_data")
                if inline_data and inline_data.get("data"):
                    img_data = base64.b64decode(inline_data["data"])
                    with open(save_path, "wb") as f:
                        f.write(img_data)
                    logger.info(f"[GOOGLE-GEMINI] Saved scene image: {save_path}")
                    return save_path

            logger.warning(f"[GOOGLE-GEMINI] No image in response parts (got {len(parts)} parts)")
            return ""

        except Exception as e:
            logger.error(f"[GOOGLE-GEMINI] Generation error: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return ""

    async def generate_product_video(self, image_path: str, prompt: str,
                                       save_path: str, video_duration: int = 30) -> str:
        """Use DashScope VideoSynthesis (Wan I2V) to generate video from image + prompt.

        Submits async task → polls for completion → downloads video to save_path.
        Model is configurable via WANX_VIDEO_MODEL in config/env.
        Returns saved MP4 path or empty string on failure.
        """
        model = settings.WANX_VIDEO_MODEL
        api_key = settings.QWEN_API_KEY

        if not api_key:
            logger.warning("[WAN-VIDEO] No QWEN_API_KEY configured, skipping")
            return ""

        try:
            local_path = image_path
            if local_path.startswith("file://"):
                local_path = local_path[7:]

            if not os.path.exists(local_path):
                logger.error(f"[WAN-VIDEO] Image not found: {local_path}")
                return ""

            # Step 1: Upload image to DashScope OSS to get a URL
            logger.info(f"[WAN-VIDEO] Uploading image to OSS: {local_path[-50:]}")
            img_url = await self._upload_local_file(local_path)
            if not img_url:
                # Fallback: try data URI (some models accept it)
                from PIL import Image
                import io
                with Image.open(local_path) as img:
                    if img.mode in ("RGBA", "P", "LA"):
                        img = img.convert("RGB")
                    max_dim = 720
                    if max(img.size) > max_dim:
                        ratio = max_dim / max(img.size)
                        new_size = (int(img.size[0] * ratio), int(img.size[1] * ratio))
                        img = img.resize(new_size, Image.LANCZOS)
                    buf = io.BytesIO()
                    img.save(buf, format="JPEG", quality=85)
                    img_bytes = buf.getvalue()
                img_b64 = base64.b64encode(img_bytes).decode("utf-8")
                img_url = f"data:image/jpeg;base64,{img_b64}"
                logger.info(f"[WAN-VIDEO] Using base64 data URI ({len(img_bytes)//1024}KB)")

            # Step 2: Submit async video generation task
            # wan2.6-i2v-flash 用 5s 出片质量最佳（动态更强，无静止开头）
            # 过长的 duration 容易导致开头冻结帧
            clip_duration = min(video_duration, 5)  # 5秒是 flash 模型的最佳时长
            # 强化去文字 + 去遮挡指令
            clean_prompt = prompt.rstrip(". ") + ". ABSOLUTELY NO text, subtitles, captions, labels, watermarks, logos, written characters, floating images, overlaid graphics, or picture-in-picture in the video."
            neg_prompt = "text, subtitles, captions, words, letters, characters, numbers, watermark, logo, label, title, overlay, writing, Chinese text, English text, floating images, screenshot, picture-in-picture, split screen, graphics overlay, UI elements, price tag, comparison image"

            logger.info(f"[WAN-VIDEO] Submitting task: model={model}, duration={clip_duration}s, prompt={prompt[:80]}...")
            response = await asyncio.to_thread(
                VideoSynthesis.async_call,
                model=model,
                prompt=clean_prompt,
                img_url=img_url,
                api_key=api_key,
                extend_prompt=False,
                duration=clip_duration,
                negative_prompt=neg_prompt,
            )

            if response is None:
                logger.error("[WAN-VIDEO] API returned None response")
                return ""

            if not hasattr(response, 'output') or response.output is None:
                code = getattr(response, 'code', '?')
                msg = getattr(response, 'message', '?')
                status = getattr(response, 'status_code', '?')
                logger.error(f"[WAN-VIDEO] Submit failed: status={status}, code={code}, message={msg}")
                return ""

            task_id = response.output.task_id
            logger.info(f"[WAN-VIDEO] Task submitted: {task_id}, polling for result...")

            # Step 3: Wait for task completion (blocking poll, run in thread, 5min timeout)
            result = await asyncio.wait_for(
                asyncio.to_thread(
                    VideoSynthesis.wait,
                    task=task_id,
                    api_key=api_key,
                ),
                timeout=300,  # 5分钟超时
            )

            if result is None:
                logger.error(f"[WAN-VIDEO] Wait returned None for task {task_id}")
                return ""

            result_status = getattr(result, 'status_code', None)
            task_status = getattr(result.output, 'task_status', '') if hasattr(result, 'output') and result.output else ''

            if result_status != 200 or task_status not in ('SUCCEEDED',):
                code = getattr(result, 'code', '?')
                msg = getattr(result, 'message', '?')
                logger.error(f"[WAN-VIDEO] Task {task_id} failed: status={result_status}, "
                            f"task_status={task_status}, code={code}, message={msg}")
                return ""

            # Step 4: Get video URL and download
            video_url = getattr(result.output, 'video_url', '')
            if not video_url:
                logger.error(f"[WAN-VIDEO] Task {task_id} succeeded but no video_url in output")
                return ""

            logger.info(f"[WAN-VIDEO] Task {task_id} SUCCEEDED, downloading: {video_url[:120]}")

            async with httpx.AsyncClient(timeout=120) as dl:
                dl_resp = await dl.get(video_url)
                if dl_resp.status_code == 200:
                    with open(save_path, "wb") as f:
                        f.write(dl_resp.content)
                    file_size = os.path.getsize(save_path)
                    logger.info(f"[WAN-VIDEO] ✅ Saved: {save_path} ({file_size//1024}KB)")
                    return save_path
                else:
                    logger.error(f"[WAN-VIDEO] Download failed: status={dl_resp.status_code}")
                    return ""

        except asyncio.TimeoutError:
            logger.error(f"[WAN-VIDEO] Timed out after 300s waiting for video generation")
            return ""
        except Exception as e:
            logger.error(f"[WAN-VIDEO] Generation error: {e}")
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

**hero首屏** — 高级商业摄影大片感
- 广角镜头(24mm wide-angle)，产品居中偏下，大量负空间
- 专业影棚灯光：柔和的三点布光(soft three-point lighting)，主光+辅助光+轮廓光
- 背景：根据品类选择——服装/鞋帽用纯白或浅灰影棚背景；数码用深灰高端感背景；美妆用浅粉/米色背景
- ⛔ 严禁：volumetric fog、light rays、科幻元素、渐变天空、任何非真实摄影背景
- 色调：干净明亮、专业商业摄影感

**selling_point卖点** — 每个卖点必须用完全不同的视觉手法！从以下手法中选择不同的：
- 手法A：微距特写(100mm macro, f/4) — 极近距离展示材质纹理/缝线/面料细节，浅景深
- 手法B：45度俯拍(bird's eye tilted 45°) — 产品搭配精心摆放的配件道具flat lay
- 手法C：侧面展示(side profile, soft rim light) — 柔和轮廓光，突出产品线条和形态
- 手法D：环境肖像(35mm, f/1.8) — 产品融入精心布置的场景中，背景大虚化
- 手法E：近景特写(85mm, f/2.8) — 聚焦产品某个关键细节区域
- ⛔ 所有手法的背景必须是真实摄影场景（影棚/桌面/室内），严禁科幻/暗黑/梦幻/抽象背景

**scene场景** — 真实生活方式摄影
- 纪实风格镜头(35mm or 50mm)，自然光线
- 真实场景：客厅/咖啡馆/户外草地/办公桌/厨房操作台等（必须与品类匹配）
- 有人物手部或局部入镜（但不露脸），增加使用感
- 暖色调自然光，有窗户光或golden hour光线
- ⛔ 服装/鞋帽品类的场景必须是：衣帽间/卧室/简洁客厅/户外草坪，绝不能是暗黑/科幻场景

### 色调差异化规则
模块之间的色调必须交替变化，禁止连续两个模块使用相似色调：
- 浅色系(bright airy) → 暖色系(warm golden) → 中性色(neutral earth tones) → 冷色系(cool blue-gray) → 浅色系
- ⛔ 严禁使用dark moody/暗黑色调，除非商品是深色系3C数码产品
- ⛔ 服装/鞋帽/美妆/食品品类：所有模块必须使用明亮、干净、自然的色调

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

        prompt = f"""你是千川素材创作专家级电商短视频导演。基于以下商品信息和千川爆量方法论，设计一个严格{video_duration}秒的商品展示短视频分镜脚本。
这是一个用Ken Burns效果（缩放+平移）制作的高级感幻灯片视频。

## 商品信息
- 品类：{category}
- 特征：{features}
- 可用素材：{num_images}张图片（编号0到{num_images-1}）

## ⚠️ 时长硬性要求
所有分镜的 duration 之和必须精确等于 {video_duration} 秒，不能多也不能少！

## 千川爆量三段论结构（核心方法论）

### 第一段：开头前3秒 — 视觉钩子（决定用户留不留）
- {opening}：必须在前3秒制造强烈视觉冲击
- 运镜策略：快速zoom_in（从全景到特写）制造悬念，或fade_in + 微距特写引发好奇
- 文案策略（9大句式选1）：
  · 价格利益："从没想过这个价格能买到..."
  · 点名人群："XX的人一定要看..."
  · 直陈痛点："还在为XX发愁？"
  · 引发好奇："100个人买XX，99个都选错了"
  · 直陈效果："用了之后效果绝了"
  · 正话反说："我劝你千万别买，不然停不下来"

### 第二段：中间卖点 — 视觉锤（核心说服力）
- {middle}：交替使用不同运镜，节奏感强，多角度展示核心卖点
- 运镜策略：zoom_in（细节质感）→ pan_left/right（全貌展示）→ zoom_out（整体效果）
- 卖点展示技巧：
  · 主卖点前置：最能打动用户的卖点放最前面
  · 视觉化表达：用微距特写展示材质工艺，用对比展示效果
  · 多角度切换：每个卖点用不同角度/运镜
- 文案策略：每个卖点用简短有力的文字标注（不超过8字），口播自然拆解

### 第三段：结尾引导 — 英雄定格（促转化临门一脚）
- {closing}：回到产品最美角度，慢速zoom_out，产品居中
- 文案策略（5大结尾选1）：
  · 优惠诱导："入手还不到一杯奶茶的钱"
  · 饥饿营销："限时优惠，手慢无"
  · 从众引导："已有50万人选择"
  · 行动引导："点击下方立即体验"

### 运镜效果
- zoom_in: 从全景到特写，展示细节/材质/做工
- zoom_out: 从特写到全景，展示整体造型/全貌
- pan_left: 水平滑动，展示产品全长/多角度
- pan_right: 水平反向滑动，制造视觉变化
- fade_in: 淡入，适合开场
- fade_out: 淡出，适合结尾

## 视觉化10大技巧（尽量融入分镜）
1. 微距特写：放大产品细节纹理质感
2. 光影运用：逆光/侧光营造氛围感
3. 色彩对比：产品颜色与背景形成对比
4. 动态转场：丝滑连接不同角度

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
                    "name": "电商首图",
                    "style": "首图",
                    "description": "正面居中，干净背景，突出产品",
                    "bg_prompt": "Eye-level front-facing shot, product centered occupying 65 percent of frame, clean solid light gray to white gradient background, product placed on clean white surface, soft even studio lighting from above and both sides eliminating harsh shadows, product fully visible with every detail sharp, clean commercial e-commerce product photography like Tmall flagship store listing, NO human NO model NO mannequin, product displayed as physical item, shot with 85mm f/8, no text no characters no words no watermark no logo",
                    "text_overlay": "品质之选",
                },
                {
                    "name": "场景展示",
                    "style": "场景",
                    "description": "45°俯拍，真实生活场景搭配道具",
                    "bg_prompt": "45-degree elevated angle, product placed as physical item on left side occupying 40 percent of frame, realistic everyday setting with warm wooden desk surface, coffee cup and notebook nearby, warm natural window light from left side, shallow depth of field blurring background slightly, product in sharp focus, realistic lifestyle product photography, NO human NO model NO mannequin, no text no characters no words no watermark no logo",
                    "text_overlay": "生活好物",
                },
                {
                    "name": "细节展示",
                    "style": "细节",
                    "description": "近景展示材质工艺细节",
                    "bg_prompt": "Close-up three-quarter angle shot, product fully visible as physical item occupying 55 percent of frame, camera focused on key product detail area showing texture and craftsmanship, shallow depth of field f/2.8 with background softly blurred, neutral light background, clean bright studio lighting highlighting surface texture and material quality, professional product detail photography for e-commerce listing, NO human NO model NO mannequin, no text no characters no words no watermark no logo",
                    "text_overlay": "匠心品质",
                },
                {
                    "name": "多角度",
                    "style": "角度",
                    "description": "侧面/3/4角度展示产品全貌",
                    "bg_prompt": "Three-quarter side view shot, product fully visible as physical item occupying 60 percent of frame showing side design details not visible from front, clean pure white or very light gray background, even soft studio lighting from multiple directions, product on simple clean surface, standard e-commerce multi-angle product photography, NO human NO model NO mannequin, no text no characters no words no watermark no logo",
                    "text_overlay": "全方位展示",
                },
                {
                    "name": "白底图",
                    "style": "白底",
                    "description": "纯白底，平台推荐抓取专用",
                    "bg_prompt": "Eye-level front-facing shot, product perfectly centered as physical item occupying 75 percent of frame, pure solid white background RGB 255 255 255, absolutely no shadow no reflection no surface visible, product floating on pure white, flat even lighting from all sides eliminating all shadows completely, ultra-clean white background product photo required by Tmall and JD platform standards, NO human NO model NO mannequin, no text no characters no words no watermark no logo",
                    "text_overlay": "",
                },
            ],
        }
