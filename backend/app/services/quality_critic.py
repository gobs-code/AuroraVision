"""
AI 质量检查 + 智能重试 (Quality Critic)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
使用 Qwen-VL 对生成图片进行质量评估，自动识别问题并生成重试提示。
成本: ~0.2元/任务（6张图 * Qwen-VL 调用）
"""

import base64
import logging
import numpy as np
from PIL import Image
from typing import Optional
from dashscope import MultiModalConversation

from app.config import get_settings

logger = logging.getLogger("quality_critic")
settings = get_settings()


class QualityCritic:
    """
    AI 质量评审员：
    1. Qwen-VL 视觉评分（语义级）
    2. 像素级统计检查（颜色分布、边缘密度、前景面积）
    3. 综合打分 + 重试建议
    """

    # ── 像素级检查阈值 ──
    MIN_COLOR_STD = 15          # 颜色标准差最低值（太低=纯色/无内容）
    MIN_EDGE_DENSITY = 0.02     # 边缘像素占比最低值
    MAX_SINGLE_COLOR_RATIO = 0.6  # 单一颜色占比上限（超过=背景为主）
    MIN_FOREGROUND_RATIO = 0.08   # 前景物体最小面积比

    async def score_image(
        self,
        generated_path: str,
        original_path: str,
        scheme: dict,
        style: str = "",
        category: str = "",
    ) -> dict:
        """
        综合评估生成图片质量。

        Args:
            generated_path: 生成图片路径
            original_path: 原始产品图路径
            scheme: 方案信息 (name, description, bg_prompt)
            style: 用户选择的风格
            category: 产品品类

        Returns:
            {
                "score": 0.0-1.0,
                "issues": ["issue1", "issue2"],
                "retry_hint": "改进建议 prompt 片段" or "",
                "pixel_score": 0.0-1.0,
                "vl_score": 0.0-1.0,
            }
        """
        issues = []
        pixel_score = 1.0
        vl_score = 0.7  # 默认中等分（VL失败时不阻塞）

        # ── 1. 像素级检查 ──
        try:
            pixel_result = self._pixel_check(generated_path, original_path)
            pixel_score = pixel_result["score"]
            issues.extend(pixel_result["issues"])
        except Exception as e:
            logger.warning(f"[CRITIC] Pixel check failed: {e}")

        # ── 2. Qwen-VL 语义评分 ──
        try:
            vl_result = await self._vl_score(
                generated_path, original_path, scheme, style, category
            )
            vl_score = vl_result["score"]
            issues.extend(vl_result["issues"])
            retry_hint = vl_result.get("retry_hint", "")
        except Exception as e:
            logger.warning(f"[CRITIC] VL scoring failed (non-blocking): {e}")
            retry_hint = ""

        # ── 综合评分 (像素40% + VL60%) ──
        final_score = pixel_score * 0.4 + vl_score * 0.6

        # 如果像素检查严重不合格，直接拉低
        if pixel_score < 0.3:
            final_score = min(final_score, 0.35)

        result = {
            "score": round(final_score, 3),
            "issues": issues,
            "retry_hint": retry_hint,
            "pixel_score": round(pixel_score, 3),
            "vl_score": round(vl_score, 3),
        }

        logger.info(
            f"[CRITIC] score={result['score']:.2f} "
            f"(pixel={pixel_score:.2f}, vl={vl_score:.2f}) "
            f"issues={len(issues)}"
        )
        return result

    def _pixel_check(self, generated_path: str, original_path: str) -> dict:
        """像素级质量检查：颜色分布、边缘密度、前景面积。"""
        issues = []
        score = 1.0

        img = Image.open(generated_path).convert("RGB")
        arr = np.array(img, dtype=np.float32)

        # 1. 颜色标准差 — 太低说明是纯色/渐变背景
        color_std = arr.std()
        if color_std < self.MIN_COLOR_STD:
            issues.append(f"颜色单调 (std={color_std:.1f})")
            score -= 0.3

        # 2. 颜色直方图分析 — 单一颜色占比过高
        gray = img.convert("L")
        hist = np.array(gray.histogram(), dtype=np.float32)
        hist_norm = hist / hist.sum()
        max_bin_ratio = hist_norm.max()
        if max_bin_ratio > self.MAX_SINGLE_COLOR_RATIO:
            issues.append(f"背景占比过高 (max_bin={max_bin_ratio:.2f})")
            score -= 0.25

        # 3. 边缘密度 — 太低说明画面缺少细节
        from PIL import ImageFilter
        edges = gray.filter(ImageFilter.FIND_EDGES)
        edge_arr = np.array(edges)
        edge_density = (edge_arr > 30).mean()
        if edge_density < self.MIN_EDGE_DENSITY:
            issues.append(f"细节不足 (edge_density={edge_density:.4f})")
            score -= 0.2

        # 4. 前景面积比 — 对比原图的主体区域
        try:
            orig = Image.open(original_path).convert("RGB")
            orig_arr = np.array(orig.resize(img.size), dtype=np.float32)
            # 简单差异检测：与纯色背景的差异越大 = 前景越多
            bg_color = arr[0, 0]  # 左上角作为背景参考色
            diff = np.abs(arr - bg_color).mean(axis=2)
            foreground_ratio = (diff > 30).mean()
            if foreground_ratio < self.MIN_FOREGROUND_RATIO:
                issues.append(f"产品面积过小 (fg={foreground_ratio:.3f})")
                score -= 0.25
        except Exception:
            pass

        return {"score": max(0.0, score), "issues": issues}

    async def _vl_score(
        self,
        generated_path: str,
        original_path: str,
        scheme: dict,
        style: str,
        category: str,
    ) -> dict:
        """用 Qwen-VL 做语义级质量评分。"""
        # 将图片转为 base64 data URI
        gen_uri = self._image_to_data_uri(generated_path)
        orig_uri = self._image_to_data_uri(original_path)

        if not gen_uri or not orig_uri:
            return {"score": 0.7, "issues": [], "retry_hint": ""}

        scheme_name = scheme.get("name", "")
        bg_prompt = scheme.get("bg_prompt", "")

        messages = [
            {
                "role": "system",
                "content": [{"text": (
                    "你是电商图片质量审核专家。评估AI生成的商品场景图质量。"
                    "重点关注：1)产品是否完整保留 2)背景是否符合要求 "
                    "3)整体是否像真实电商平台商品图 4)有无畸变/模糊/伪影"
                )}],
            },
            {
                "role": "user",
                "content": [
                    {"image": orig_uri},
                    {"image": gen_uri},
                    {"text": (
                        f"第一张是原始产品图，第二张是AI生成的场景图。\n"
                        f"方案: {scheme_name}\n"
                        f"风格: {style}\n"
                        f"品类: {category}\n"
                        f"背景要求: {bg_prompt[:150]}\n\n"
                        "请严格按以下JSON格式回复（不要任何其他内容）:\n"
                        '{"score": 0.0-1.0, "issues": ["问题1","问题2"], '
                        '"retry_hint": "英文prompt改进建议，空字符串表示无需改进"}\n\n'
                        "评分标准:\n"
                        "- 0.9+: 优秀，可直接使用\n"
                        "- 0.7-0.9: 良好，基本可用\n"
                        "- 0.5-0.7: 一般，有明显问题\n"
                        "- <0.5: 差，需要重新生成"
                    )},
                ],
            },
        ]

        try:
            import json
            response = await self._call_qwen_vl(messages)
            if not response:
                return {"score": 0.7, "issues": [], "retry_hint": ""}

            # 解析 JSON 响应
            text = response.strip()
            # 尝试提取 JSON
            if "```" in text:
                text = text.split("```")[1]
                if text.startswith("json"):
                    text = text[4:]
                text = text.strip()

            result = json.loads(text)
            score = float(result.get("score", 0.7))
            score = max(0.0, min(1.0, score))
            issues = result.get("issues", [])
            retry_hint = result.get("retry_hint", "")

            return {
                "score": score,
                "issues": [str(i) for i in issues],
                "retry_hint": str(retry_hint),
            }
        except Exception as e:
            logger.warning(f"[CRITIC] VL response parse failed: {e}")
            return {"score": 0.7, "issues": [], "retry_hint": ""}

    async def _call_qwen_vl(self, messages: list) -> Optional[str]:
        """调用 Qwen-VL 多模态模型。"""
        import asyncio
        try:
            response = await asyncio.to_thread(
                MultiModalConversation.call,
                model="qwen-vl-max",
                messages=messages,
            )
            if response and response.output:
                choices = response.output.get("choices", [])
                if choices:
                    return choices[0].get("message", {}).get("content", [{}])[0].get("text", "")
            return None
        except Exception as e:
            logger.error(f"[CRITIC] Qwen-VL call failed: {e}")
            return None

    @staticmethod
    def _image_to_data_uri(image_path: str, max_size: int = 1024) -> str:
        """将图片转为 data URI (缩小到 max_size 以控制 token 消耗)。"""
        try:
            img = Image.open(image_path)
            # 缩小尺寸减少 token
            if max(img.size) > max_size:
                ratio = max_size / max(img.size)
                new_size = (int(img.size[0] * ratio), int(img.size[1] * ratio))
                img = img.resize(new_size, Image.LANCZOS)
            if img.mode == "RGBA":
                bg = Image.new("RGB", img.size, (255, 255, 255))
                bg.paste(img, mask=img.split()[3])
                img = bg
            elif img.mode != "RGB":
                img = img.convert("RGB")

            import io
            buf = io.BytesIO()
            img.save(buf, format="JPEG", quality=80)
            b64 = base64.b64encode(buf.getvalue()).decode()
            return f"data:image/jpeg;base64,{b64}"
        except Exception as e:
            logger.warning(f"[CRITIC] Image to data URI failed: {e}")
            return ""

    def check_batch_diversity(self, image_paths: list[str]) -> dict:
        """
        批次多样性检查：确保6张图之间有足够差异。

        Returns:
            {"diverse": bool, "avg_distance": float, "pairs_too_similar": [(i,j)]}
        """
        if len(image_paths) < 2:
            return {"diverse": True, "avg_distance": 1.0, "pairs_too_similar": []}

        hashes = []
        for path in image_paths:
            try:
                img = Image.open(path).convert("L").resize((16, 16), Image.LANCZOS)
                pixels = list(img.getdata())
                avg = sum(pixels) / len(pixels)
                h = sum(1 << i for i, p in enumerate(pixels) if p > avg)
                hashes.append(h)
            except Exception:
                hashes.append(0)

        distances = []
        similar_pairs = []
        for i in range(len(hashes)):
            for j in range(i + 1, len(hashes)):
                dist = bin(hashes[i] ^ hashes[j]).count("1")
                distances.append(dist)
                if dist < 25:  # 太相似
                    similar_pairs.append((i, j))

        avg_dist = sum(distances) / len(distances) if distances else 0
        return {
            "diverse": len(similar_pairs) == 0,
            "avg_distance": round(avg_dist, 1),
            "pairs_too_similar": similar_pairs,
        }


# 单例
quality_critic = QualityCritic()
