"""
core/utils.py
-------------
Small shared helper utilities used across the app:
    - Retry decorator for flaky network calls
    - Safe filename generation
    - Text file read/write helpers
    - Number formatting (views, likes, etc.)
    - Thread-safe UI callback dispatcher
"""

from __future__ import annotations

import functools
import re
import time
from pathlib import Path
from typing import Callable, TypeVar

from core.logger import log_error, log_warning

T = TypeVar("T")


def retry(max_attempts: int = 3, delay_seconds: float = 1.5, backoff: float = 2.0):
    """Retry decorator with exponential backoff for network / API calls."""

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            attempt = 1
            current_delay = delay_seconds
            last_exception: Exception | None = None
            while attempt <= max_attempts:
                try:
                    return func(*args, **kwargs)
                except Exception as e:  # noqa: BLE001 - intentional broad catch
                    last_exception = e
                    log_warning(
                        f"{func.__name__} failed (attempt {attempt}/{max_attempts}): {e}"
                    )
                    if attempt == max_attempts:
                        break
                    time.sleep(current_delay)
                    current_delay *= backoff
                    attempt += 1
            log_error(f"{func.__name__} exhausted all retry attempts.", last_exception)
            raise last_exception if last_exception else RuntimeError("Unknown retry failure")

        return wrapper

    return decorator


def safe_filename(name: str, max_length: int = 120) -> str:
    """Convert arbitrary text into a filesystem-safe filename."""
    name = name.strip()
    name = re.sub(r"[^\w\s\-\.]", "", name)
    name = re.sub(r"\s+", "_", name.strip())
    name = name.strip("_")
    return name[:max_length] if name else "untitled"


def write_text_file(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def read_text_file(path: Path, default: str = "") -> str:
    if not path.exists():
        return default
    try:
        return path.read_text(encoding="utf-8")
    except Exception as e:
        log_error(f"Failed reading file {path}", e)
        return default


def format_count(value: int | str) -> str:
    """Format large numbers like YouTube does: 1200 -> 1.2K, 2500000 -> 2.5M"""
    try:
        value = int(value)
    except (ValueError, TypeError):
        return str(value)

    if value >= 1_000_000_000:
        return f"{value / 1_000_000_000:.1f}B"
    if value >= 1_000_000:
        return f"{value / 1_000_000:.1f}M"
    if value >= 1_000:
        return f"{value / 1_000:.1f}K"
    return str(value)


def format_duration(iso_duration: str) -> str:
    """Convert ISO 8601 duration (PT#H#M#S) into HH:MM:SS or MM:SS."""
    match = re.match(
        r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso_duration or ""
    )
    if not match:
        return "00:00"
    hours = int(match.group(1) or 0)
    minutes = int(match.group(2) or 0)
    seconds = int(match.group(3) or 0)
    if hours:
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
    return f"{minutes:02d}:{seconds:02d}"


def truncate(text: str, length: int = 80) -> str:
    text = text or ""
    return text if len(text) <= length else text[: length - 1] + "…"


def extract_keywords(text: str, top_n: int = 15) -> list[str]:
    """A lightweight, dependency-free keyword extractor based on word frequency."""
    stopwords = {
        "the", "a", "an", "and", "or", "but", "is", "are", "was", "were", "to",
        "of", "in", "on", "for", "with", "this", "that", "it", "as", "at", "by",
        "be", "will", "your", "you", "i", "we", "our", "from", "how", "what",
        "why", "video", "https", "http", "com", "www",
    }
    words = re.findall(r"[a-zA-Z][a-zA-Z0-9']+", (text or "").lower())
    freq: dict[str, int] = {}
    for w in words:
        if w in stopwords or len(w) < 3:
            continue
        freq[w] = freq.get(w, 0) + 1
    sorted_words = sorted(freq.items(), key=lambda kv: kv[1], reverse=True)
    return [w for w, _ in sorted_words[:top_n]]
