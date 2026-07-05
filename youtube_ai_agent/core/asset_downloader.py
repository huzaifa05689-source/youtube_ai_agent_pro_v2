"""
core/asset_downloader.py
---------------------------
High level orchestration for downloading Pexels HD images and videos
based on a topic (and optionally extracted keywords).
"""

from __future__ import annotations

from typing import Any, Callable

from core.logger import log_info
from core.pexels_client import pexels_client


def download_assets_for_topic(
    topic: str,
    image_count: int = 10,
    video_count: int = 5,
    progress_callback: Callable[[str, int, int, str], None] | None = None,
) -> dict[str, Any]:
    """Download both images and videos for a topic. Returns combined result."""
    log_info(f"Starting asset download for topic: {topic}")

    def image_progress(idx: int, total: int, filename: str) -> None:
        if progress_callback:
            progress_callback("image", idx, total, filename)

    def video_progress(idx: int, total: int, filename: str) -> None:
        if progress_callback:
            progress_callback("video", idx, total, filename)

    images_result = pexels_client.download_images(
        topic, count=image_count, progress_callback=image_progress
    )
    videos_result = pexels_client.download_videos(
        topic, count=video_count, progress_callback=video_progress
    )

    success = images_result["success"] and videos_result["success"]
    return {
        "success": success,
        "data": {
            "images": images_result.get("data", []),
            "videos": videos_result.get("data", []),
        },
        "error": images_result.get("error") or videos_result.get("error"),
    }
