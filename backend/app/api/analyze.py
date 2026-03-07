"""
快速图片分析接口 - 用于上传商品图片后自动生成卖点文案
使用 Gemini Flash 或 Qwen-VL 进行轻量级视觉分析
"""
import json
import logging
import asyncio
import os
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from app.auth import get_current_user
from app.models import User
from app.config import get_settings

logger = logging.getLogger("analyze")
router = APIRouter(prefix="/api", tags=["analyze"])
settings = get_settings()


class AnalyzeRequest(BaseModel):
    image_urls: list[str]  # 图片路径列表，如 ["/api/files/uid/xxx.jpg"]


class AnalyzeResponse(BaseModel):
    selling_points: str   # 格式化的卖点文案
    category: str         # 商品品类
    product_name: str     # 商品名称


def _load_image_bytes(url_or_path: str) -> Optional[tuple[bytes, str]]:
    """从本地路径加载图片字节。"""
    local_path = None
    if url_or_path.startswith("file://"):
        local_path = url_or_path[7:]
    elif url_or_path.startswith("/api/files/"):
        upload_dir = os.path.abspath(settings.UPLOAD_DIR)
        relative = url_or_path[len("/api/files/"):]
        local_path = os.path.join(upload_dir, relative)

    if local_path and os.path.exists(local_path):
        ext = os.path.splitext(local_path)[1].lower()
        mime_map = {
            ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
            ".png": "image/png", ".webp": "image/webp",
        }
        mime = mime_map.get(ext, "image/jpeg")
        with open(local_path, "rb") as f:
            return f.read(), mime
    return None


ANALYZE_PROMPT = """你是电商文案专家。请快速分析图中商品，提取卖点信息。

请输出JSON格式（不要其他内容，不要用```包裹）：
{
  "category": "商品品类",
  "product_name": "商品名称",
  "material": "材质工艺描述（简洁，10字内）",
  "function": "核心功能（简洁，15字内）",
  "scene": "使用场景（简洁，10字内）",
  "audience": "目标人群（简洁，10字内）",
  "specs": "规格参数亮点（简洁，10字内）"
}

要求：
- 根据图片内容真实描述，不要编造
- 每项都要简洁有力，突出卖点
- 如果某项无法从图片判断，留空字符串""
- 直接输出JSON，不要任何多余文字"""


async def _analyze_with_gemini(image_urls: list[str]) -> dict:
    """使用 Gemini Flash 分析（快速）"""
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=settings.GEMINI_API_KEY)

    parts = []
    for url in image_urls[:3]:
        img_data = _load_image_bytes(url)
        if img_data:
            data_bytes, mime = img_data
            parts.append(types.Part.from_bytes(data=data_bytes, mime_type=mime))

    if not parts:
        raise HTTPException(status_code=400, detail="无法读取图片文件")

    parts.append(types.Part.from_text(text=ANALYZE_PROMPT))

    response = await asyncio.to_thread(
        client.models.generate_content,
        model=settings.GEMINI_VISION_MODEL,
        contents=[types.Content(role="user", parts=parts)],
        config=types.GenerateContentConfig(
            temperature=0.3,  # 低温度，更快更稳定
        ),
    )

    content = response.text.strip()
    if content.startswith("```json"):
        content = content[7:]
    if content.startswith("```"):
        content = content[3:]
    if content.endswith("```"):
        content = content[:-3]

    return json.loads(content.strip())


async def _analyze_with_qwen(image_urls: list[str]) -> dict:
    """使用 Qwen-VL 分析"""
    import dashscope
    from dashscope import MultiModalConversation

    # 手动设置 dashscope api_key（模块级 + 环境变量，后者供 OSS 上传工具使用）
    dashscope.api_key = settings.QWEN_API_KEY
    os.environ["DASHSCOPE_API_KEY"] = settings.QWEN_API_KEY

    msgs = [{
        "role": "user",
        "content": []
    }]
    for url in image_urls[:3]:
        # Qwen 需要完整的文件路径
        local_path = None
        if url.startswith("/api/files/"):
            upload_dir = os.path.abspath(settings.UPLOAD_DIR)
            relative = url[len("/api/files/"):]
            local_path = os.path.join(upload_dir, relative)
        if local_path and os.path.exists(local_path):
            msgs[0]["content"].append({"image": f"file://{local_path}"})

    if not msgs[0]["content"]:
        raise HTTPException(status_code=400, detail="无法读取图片文件")

    msgs[0]["content"].append({"text": ANALYZE_PROMPT})

    response = await asyncio.to_thread(
        MultiModalConversation.call,
        model=settings.QWEN_VL_MODEL,
        messages=msgs,
    )

    content = response.output.choices[0].message.content[0]["text"].strip()
    if content.startswith("```json"):
        content = content[7:]
    if content.startswith("```"):
        content = content[3:]
    if content.endswith("```"):
        content = content[:-3]

    return json.loads(content.strip())


def _format_selling_points(data: dict) -> str:
    """将分析结果格式化为卖点文案字符串"""
    parts = []
    field_map = [
        ("material", "材质工艺"),
        ("function", "核心功能"),
        ("scene", "使用场景"),
        ("audience", "目标人群"),
        ("specs", "规格参数"),
    ]
    for key, label in field_map:
        val = data.get(key, "").strip()
        if val:
            parts.append(f"{label}：{val}")

    return "，".join(parts)


@router.post("/analyze-image", response_model=AnalyzeResponse)
async def analyze_image(
    req: AnalyzeRequest,
    user: User = Depends(get_current_user),
):
    """快速分析商品图片，自动生成卖点文案。"""
    if not req.image_urls:
        raise HTTPException(status_code=400, detail="请提供图片")

    logger.info(f"[ANALYZE] User {user.id} analyzing {len(req.image_urls)} images")

    try:
        provider = settings.AI_PROVIDER.lower()
        if provider == "gemini" and settings.GEMINI_API_KEY:
            data = await _analyze_with_gemini(req.image_urls)
        elif settings.QWEN_API_KEY:
            data = await _analyze_with_qwen(req.image_urls)
        elif settings.GEMINI_API_KEY:
            data = await _analyze_with_gemini(req.image_urls)
        else:
            raise HTTPException(status_code=500, detail="未配置AI服务")

        selling_points = _format_selling_points(data)

        return AnalyzeResponse(
            selling_points=selling_points,
            category=data.get("category", ""),
            product_name=data.get("product_name", ""),
        )

    except json.JSONDecodeError as e:
        logger.error(f"[ANALYZE] JSON parse error: {e}")
        raise HTTPException(status_code=500, detail="图片分析返回格式异常")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[ANALYZE] Error: {e}")
        import traceback
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"图片分析失败：{str(e)[:100]}")
