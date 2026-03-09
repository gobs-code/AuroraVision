"""
视频帧提取 & 镜头边界检测服务。
使用 FFmpeg 场景检测提取关键帧，并计算每个镜头的时长。
"""
import os
import json
import asyncio
import logging
import subprocess
from typing import Optional

logger = logging.getLogger("frame_extractor")

# 场景检测阈值（0~1，越小越敏感）
# 电商短视频剪辑节奏快，用较低阈值捕获更多切换
SCENE_THRESHOLD = 0.25


def _get_video_duration(video_path: str) -> float:
    """获取视频时长（秒）。"""
    try:
        cmd = [
            "ffprobe", "-v", "quiet",
            "-print_format", "json",
            "-show_format",
            video_path,
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        if result.returncode == 0:
            info = json.loads(result.stdout)
            return float(info.get("format", {}).get("duration", 0))
    except Exception as e:
        logger.error(f"[EXTRACTOR] get_duration error: {e}")
    return 0


async def detect_shot_boundaries(video_path: str) -> list[float]:
    """
    用 FFmpeg 场景检测找到镜头切换点的时间戳。
    返回: [0.0, 5.2, 10.4, ...] — 每个镜头开始的时间戳
    """
    try:
        # ffmpeg scene detection 输出每个场景变化帧的时间戳
        cmd = [
            "ffmpeg", "-i", video_path,
            "-vf", f"select='gt(scene,{SCENE_THRESHOLD})',showinfo",
            "-vsync", "vfr",
            "-f", "null", "-",
        ]
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        _, stderr = await asyncio.wait_for(proc.communicate(), timeout=120)
        stderr_text = stderr.decode("utf-8", errors="replace")

        # 解析 showinfo 输出中的 pts_time
        timestamps = [0.0]  # 第一个镜头从0开始
        for line in stderr_text.split("\n"):
            if "pts_time:" in line:
                try:
                    pts_str = line.split("pts_time:")[1].split()[0]
                    ts = float(pts_str)
                    # 避免太短的镜头（< 1秒认为是同一个镜头）
                    if timestamps and ts - timestamps[-1] < 1.0:
                        continue
                    timestamps.append(round(ts, 2))
                except (ValueError, IndexError):
                    continue

        logger.info(f"[EXTRACTOR] Detected {len(timestamps)} shot boundaries: {timestamps}")
        return timestamps

    except Exception as e:
        logger.error(f"[EXTRACTOR] detect_shot_boundaries error: {e}")
        return [0.0]


async def extract_shots(video_path: str, output_dir: str) -> list[dict]:
    """
    提取视频的关键帧并返回镜头列表。

    对每个镜头，在其开始后0.5秒处提取一帧作为代表帧。

    返回: [{
        "shot_id": 1,
        "frame_path": "/abs/path/frame_001.jpg",
        "timestamp": 0.0,
        "duration": 5.2,
    }, ...]
    """
    os.makedirs(output_dir, exist_ok=True)

    # Step 1: 检测镜头边界
    boundaries = await detect_shot_boundaries(video_path)
    total_duration = _get_video_duration(video_path)

    if not boundaries:
        boundaries = [0.0]

    # 如果只有一个边界（没有检测到镜头切换），手动分段
    if len(boundaries) == 1 and total_duration > 5:
        # 按5秒一段分割
        seg_len = min(5.0, total_duration / 6)
        boundaries = [round(i * seg_len, 2) for i in range(int(total_duration / seg_len))]
        logger.info(f"[EXTRACTOR] No scene changes detected, splitting by {seg_len:.1f}s segments")

    # 限制最多 8 个镜头（减少分析和生成时间）
    if len(boundaries) > 8:
        # 均匀抽样
        step = len(boundaries) / 8
        boundaries = [boundaries[int(i * step)] for i in range(8)]

    # Step 2: 并行提取所有关键帧（大幅加速）
    frame_tasks = []
    for i, start_ts in enumerate(boundaries):
        shot_id = i + 1
        if i + 1 < len(boundaries):
            duration = round(boundaries[i + 1] - start_ts, 2)
        else:
            duration = round(total_duration - start_ts, 2) if total_duration > start_ts else 3.0

        extract_ts = start_ts + min(0.5, duration / 2)
        frame_filename = f"frame_{shot_id:03d}.jpg"
        frame_path = os.path.join(output_dir, frame_filename)

        frame_tasks.append({
            "shot_id": shot_id,
            "frame_path": frame_path,
            "frame_filename": frame_filename,
            "timestamp": start_ts,
            "duration": max(duration, 0.5),
            "extract_ts": extract_ts,
        })

    # 并行提取（最多4个并发，平衡速度与磁盘IO稳定性）
    semaphore = asyncio.Semaphore(4)

    async def _extract_one(task):
        async with semaphore:
            success = await _extract_frame_at(video_path, task["extract_ts"], task["frame_path"])
            return {**task, "_success": success}

    results = await asyncio.gather(*[_extract_one(t) for t in frame_tasks])

    shots = []
    for r in results:
        if r["_success"]:
            shots.append({
                "shot_id": r["shot_id"],
                "frame_path": r["frame_path"],
                "frame_filename": r["frame_filename"],
                "timestamp": r["timestamp"],
                "duration": r["duration"],
            })
        else:
            logger.warning(f"[EXTRACTOR] Failed to extract frame for shot {r['shot_id']} at {r['extract_ts']}s")

    logger.info(f"[EXTRACTOR] Extracted {len(shots)} shots from {video_path} (parallel)")
    return shots


async def _extract_frame_at(video_path: str, timestamp: float, output_path: str) -> bool:
    """在指定时间戳提取一帧。"""
    try:
        cmd = [
            "ffmpeg", "-y",
            "-ss", str(timestamp),
            "-i", video_path,
            "-vframes", "1",
            "-q:v", "2",  # JPEG quality (2=high)
            output_path,
        ]
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        await asyncio.wait_for(proc.communicate(), timeout=30)

        if proc.returncode != 0:
            return False

        # 等待文件系统刷新（FFmpeg 进程结束后文件可能尚未完全写入磁盘）
        for _ in range(10):
            if os.path.exists(output_path) and os.path.getsize(output_path) > 100:
                return True
            await asyncio.sleep(0.1)

        return os.path.exists(output_path) and os.path.getsize(output_path) > 100
    except Exception as e:
        logger.error(f"[EXTRACTOR] extract_frame error at {timestamp}s: {e}")
        return False
