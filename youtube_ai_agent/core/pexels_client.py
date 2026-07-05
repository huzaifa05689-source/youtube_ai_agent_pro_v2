"""
core/pexels_client.py
------------------------
Wrapper around the Pexels API for downloading HD stock videos and images
used as B-roll assets for generated YouTube videos.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

import requests

import config
from core.logger import log_error, log_info, log_success
from core.utils import retry, safe_filename


PEXELS_PHOTO_SEARCH_URL = "https://api.pexels.com/v1/search"
PEXELS_VIDEO_SEARCH_URL = "https://api.pexels.com/videos/search"


class PexelsClient:
    def __init__(self) -> None:
        pass

    def _headers(self) -> dict[str, str]:
        api_key = config.get_pexels_key()
        if not api_key:
            raise ValueError("Pexels API key is not set. Please add it in Settings.")
        return {"Authorization": api_key}

    # ------------------------------------------------------------------
    def validate_key(self) -> dict[str, Any]:
        try:
            resp = requests.get(
                PEXELS_PHOTO_SEARCH_URL,
                headers=self._headers(),
                params={"query": "nature", "per_page": 1},
                timeout=15,
            )
            resp.raise_for_status()
            log_success("Pexels API key validated successfully.")
            return {"success": True, "data": "Connected", "error": None}
        except Exception as e:
            log_error("Pexels API validation failed", e)
            return {"success": False, "data": None, "error": str(e)}

    # ------------------------------------------------------------------
    @retry(max_attempts=3, delay_seconds=1.5)
    def search_images(self, query: str, count: int = 10) -> list[dict]:
        resp = requests.get(
            PEXELS_PHOTO_SEARCH_URL,
            headers=self._headers(),
            params={"query": query, "per_page": min(count, 80)},
            timeout=20,
        )
        resp.raise_for_status()
        return resp.json().get("photos", [])

    @retry(max_attempts=3, delay_seconds=1.5)
    def search_videos(self, query: str, count: int = 10) -> list[dict]:
        resp = requests.get(
            PEXELS_VIDEO_SEARCH_URL,
            headers=self._headers(),
            params={"query": query, "per_page": min(count, 80)},
            timeout=20,
        )
        resp.raise_for_status()
        return resp.json().get("videos", [])

    # ------------------------------------------------------------------
    def download_images(
        self,
        query: str,
        count: int = 10,
        progress_callback: Callable[[int, int, str], None] | None = None,
    ) -> dict[str, Any]:
        """Download HD images for a query into output/images and images/."""
        try:
            photos = self.search_images(query, count)
            if not photos:
                return {"success": True, "data": [], "error": None}

            saved_paths = []
            total = len(photos)
            for idx, photo in enumerate(photos, start=1):
                url = photo.get("src", {}).get("large2x") or photo.get("src", {}).get("original")
                if not url:
                    continue
                filename = safe_filename(f"{query}_{photo.get('id')}") + ".jpg"
                dest = config.OUTPUT_IMAGES_DIR / filename
                self._download_file(url, dest)
                # Mirror into top-level /images as required by spec
                mirror = config.IMAGES_DIR / filename
                self._download_file(url, mirror)
                saved_paths.append(str(dest))
                if progress_callback:
                    progress_callback(idx, total, filename)

            log_success(f"Downloaded {len(saved_paths)} images for query '{query}'.")
            return {"success": True, "data": saved_paths, "error": None}
        except Exception as e:
            log_error("Image download failed", e)
            return {"success": False, "data": [], "error": str(e)}

    def download_videos(
        self,
        query: str,
        count: int = 5,
        progress_callback: Callable[[int, int, str], None] | None = None,
    ) -> dict[str, Any]:
        """Download HD videos for a query into output/videos and videos/."""
        try:
            videos = self.search_videos(query, count)
            if not videos:
                return {"success": True, "data": [], "error": None}

            saved_paths = []
            total = len(videos)
            for idx, video in enumerate(videos, start=1):
                video_files = sorted(
                    video.get("video_files", []),
                    key=lambda f: f.get("width", 0) or 0,
                    reverse=True,
                )
                hd_file = next(
                    (f for f in video_files if (f.get("width") or 0) >= 1280),
                    video_files[0] if video_files else None,
                )
                if not hd_file:
                    continue
                url = hd_file.get("link")
                filename = safe_filename(f"{query}_{video.get('id')}") + ".mp4"
                dest = config.OUTPUT_VIDEOS_DIR / filename
                self._download_file(url, dest)
                mirror = config.VIDEOS_DIR / filename
                self._download_file(url, mirror)
                saved_paths.append(str(dest))
                if progress_callback:
                    progress_callback(idx, total, filename)

            log_success(f"Downloaded {len(saved_paths)} videos for query '{query}'.")
            return {"success": True, "data": saved_paths, "error": None}
        except Exception as e:
            log_error("Video download failed", e)
            return {"success": False, "data": [], "error": str(e)}

    @staticmethod
    def _download_file(url: str, dest: Path) -> None:
        dest.parent.mkdir(parents=True, exist_ok=True)
        with requests.get(url, stream=True, timeout=60) as r:
            r.raise_for_status()
            with open(dest, "wb") as f:
                for chunk in r.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)


# Singleton instance used throughout the app
pexels_client = PexelsClient()
