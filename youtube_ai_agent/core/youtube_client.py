"""
core/youtube_client.py
------------------------
Wrapper around the YouTube Data API v3 for the Research page.

Provides:
    - search_videos(topic): search + fetch full statistics for top videos
    - get_channel_stats(channel_ids): subscriber counts for those channels
    - validate_key(): connectivity check for Settings page
"""

from __future__ import annotations

from typing import Any

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

import config
from core.logger import log_error, log_success
from core.utils import format_duration, retry


class YouTubeClient:
    def __init__(self) -> None:
        self._service = None

    def _get_service(self):
        api_key = config.get_youtube_key()
        if not api_key:
            raise ValueError("YouTube API key is not set. Please add it in Settings.")
        if self._service is None:
            self._service = build("youtube", "v3", developerKey=api_key)
        return self._service

    def refresh(self) -> None:
        self._service = None

    # ------------------------------------------------------------------
    def validate_key(self) -> dict[str, Any]:
        try:
            service = self._get_service()
            service.search().list(part="snippet", q="test", maxResults=1).execute()
            log_success("YouTube API key validated successfully.")
            return {"success": True, "data": "Connected", "error": None}
        except Exception as e:
            log_error("YouTube API validation failed", e)
            return {"success": False, "data": None, "error": str(e)}

    # ------------------------------------------------------------------
    @retry(max_attempts=3, delay_seconds=1.5)
    def search_videos(self, topic: str, max_results: int = 12) -> dict[str, Any]:
        """Search YouTube for a topic and return enriched video data."""
        try:
            service = self._get_service()

            search_response = service.search().list(
                q=topic,
                part="id,snippet",
                type="video",
                maxResults=max_results,
                order="viewCount",
            ).execute()

            video_ids = [
                item["id"]["videoId"]
                for item in search_response.get("items", [])
                if item.get("id", {}).get("videoId")
            ]
            if not video_ids:
                return {"success": True, "data": [], "error": None}

            videos_response = service.videos().list(
                part="snippet,statistics,contentDetails",
                id=",".join(video_ids),
            ).execute()

            channel_ids = list({
                item["snippet"]["channelId"] for item in videos_response.get("items", [])
            })
            channel_stats = self._get_channel_subscribers(channel_ids)

            results = []
            for item in videos_response.get("items", []):
                snippet = item.get("snippet", {})
                stats = item.get("statistics", {})
                content = item.get("contentDetails", {})
                channel_id = snippet.get("channelId")

                results.append({
                    "video_id": item.get("id"),
                    "title": snippet.get("title", "Untitled"),
                    "description": snippet.get("description", ""),
                    "channel": snippet.get("channelTitle", "Unknown"),
                    "channel_id": channel_id,
                    "published_at": snippet.get("publishedAt", ""),
                    "views": int(stats.get("viewCount", 0)),
                    "likes": int(stats.get("likeCount", 0)),
                    "comments": int(stats.get("commentCount", 0)),
                    "subscribers": channel_stats.get(channel_id, 0),
                    "duration": format_duration(content.get("duration", "")),
                    "url": f"https://www.youtube.com/watch?v={item.get('id')}",
                    "thumbnail": snippet.get("thumbnails", {})
                        .get("high", {})
                        .get("url", ""),
                })

            results.sort(key=lambda v: v["views"], reverse=True)
            log_success(f"YouTube research completed for '{topic}': {len(results)} videos found.")
            return {"success": True, "data": results, "error": None}

        except HttpError as e:
            log_error("YouTube API HTTP error during search", e)
            return {"success": False, "data": [], "error": str(e)}
        except Exception as e:
            log_error("YouTube search failed", e)
            return {"success": False, "data": [], "error": str(e)}

    def _get_channel_subscribers(self, channel_ids: list[str]) -> dict[str, int]:
        if not channel_ids:
            return {}
        try:
            service = self._get_service()
            response = service.channels().list(
                part="statistics", id=",".join(channel_ids)
            ).execute()
            return {
                item["id"]: int(item.get("statistics", {}).get("subscriberCount", 0))
                for item in response.get("items", [])
            }
        except Exception as e:
            log_error("Failed to fetch channel subscriber counts", e)
            return {}


# Singleton instance used throughout the app
youtube_client = YouTubeClient()
