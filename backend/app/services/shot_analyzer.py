"""
AI 镜头分析服务。
使用 Qwen-VL 逐帧分析视频关键帧，提取拍摄参数并生成复刻提示词。
"""
import json
import asyncio
import logging
from typing import Optional
from dashscope import MultiModalConversation
from app.config import get_settings

logger = logging.getLogger("shot_analyzer")
settings = get_settings()

# 单帧分析 prompt
FRAME_ANALYSIS_PROMPT = """你是专业短视频导演和分镜师。分析这个电商短视频中的一个镜头画面。

请输出严格JSON格式，包含以下字段：
{
  "camera_angle": "正面平视/45度俯拍/微距特写/90度俯拍/低角度仰拍/侧面",
  "framing": "特写/中景/全景/极近特写",
  "movement": "静止/左移/右移/推进/拉远/环绕/缓慢推进",
  "subject": "产品为主/人物为主/场景为主/人物+产品",
  "description": "画面中文描述，20字以内",
  "environment": "演播室/家居/户外/办公/商业空间/纯背景",
  "lighting": "明亮均匀/侧光/逆光/柔光/戏剧性/自然光",
  "clone_prompt": "英文提示词(60-80词)，用于AI视频重新生成这个镜头。保持相同的拍摄角度、镜头运动、构图和灯光氛围，但用[PRODUCT]代替具体产品描述，用[SCENE]代替具体场景。必须描述camera movement。"
}

只输出JSON，不要输出其他任何内容。不要用markdown代码块包裹。"""


async def analyze_single_frame(frame_path: str) -> Optional[dict]:
    """
    用 Qwen-VL 分析单个关键帧。
    frame_path: 本地文件路径（会转为 file:// URI）
    """
    image_uri = f"file://{frame_path}" if not frame_path.startswith("file://") else frame_path

    messages = [
        {
            "role": "user",
            "content": [
                {"image": image_uri},
                {"text": FRAME_ANALYSIS_PROMPT},
            ],
        },
    ]

    try:
        response = await asyncio.to_thread(
            MultiModalConversation.call,
            model=settings.QWEN_VL_MODEL,
            messages=messages,
        )

        if response is None or not hasattr(response, 'output'):
            logger.error("[SHOT_ANALYZER] Qwen-VL returned None/no output")
            return None

        if hasattr(response, 'status_code') and response.status_code != 200:
            logger.error(f"[SHOT_ANALYZER] API error: {getattr(response, 'message', '?')}")
            return None

        if not hasattr(response.output, 'choices') or not response.output.choices:
            logger.error("[SHOT_ANALYZER] No choices in response")
            return None

        content = response.output.choices[0].message.content[0]["text"]
        content = content.strip()

        # 清理 markdown 代码块
        if content.startswith("```json"):
            content = content[7:]
        if content.startswith("```"):
            content = content[3:]
        if content.endswith("```"):
            content = content[:-3]

        result = json.loads(content.strip())
        logger.info(f"[SHOT_ANALYZER] Frame analyzed: {result.get('description', '?')}")
        return result

    except json.JSONDecodeError as e:
        logger.error(f"[SHOT_ANALYZER] JSON parse error: {e}")
        return None
    except Exception as e:
        logger.error(f"[SHOT_ANALYZER] analyze error: {e}")
        return None


async def analyze_shots(frames: list[dict], max_concurrent: int = 5) -> list[dict]:
    """
    批量分析多个镜头帧。

    frames: extract_shots() 的输出，每个元素包含 frame_path, shot_id, timestamp, duration
    max_concurrent: 最大并发分析数（控制 API 调用频率）

    返回: 原始 frames 列表，每个元素增加 analysis 字段
    """
    semaphore = asyncio.Semaphore(max_concurrent)

    async def _analyze_one(frame: dict) -> dict:
        async with semaphore:
            analysis = await analyze_single_frame(frame["frame_path"])
            if analysis is None:
                # 降级：使用默认分析
                analysis = _fallback_analysis(frame)
            frame["analysis"] = analysis
            return frame

    tasks = [_analyze_one(f) for f in frames]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    analyzed = []
    for i, r in enumerate(results):
        if isinstance(r, Exception):
            logger.error(f"[SHOT_ANALYZER] Shot {i + 1} analysis failed: {r}")
            frames[i]["analysis"] = _fallback_analysis(frames[i])
            analyzed.append(frames[i])
        else:
            analyzed.append(r)

    logger.info(f"[SHOT_ANALYZER] Analyzed {len(analyzed)} shots")
    return analyzed


def _fallback_analysis(frame: dict) -> dict:
    """当 AI 分析失败时的降级方案。"""
    return {
        "camera_angle": "正面平视",
        "framing": "中景",
        "movement": "静止",
        "subject": "产品为主",
        "description": f"镜头{frame.get('shot_id', '?')}",
        "environment": "演播室",
        "lighting": "明亮均匀",
        "clone_prompt": (
            "Medium shot, eye-level front-facing angle, [PRODUCT] centered in frame, "
            "clean modern studio with soft even lighting, static camera with subtle "
            "slow zoom in, professional product showcase aesthetic, warm color tones, "
            "[SCENE] background, smooth cinematic quality, "
            "no text, no watermarks, no logos, no overlays."
        ),
    }
