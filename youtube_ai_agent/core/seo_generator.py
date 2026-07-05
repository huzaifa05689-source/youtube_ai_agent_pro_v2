"""
core/seo_generator.py
------------------------
Orchestrates AI SEO generation, parses the structured response, and
persists each component to its own output file:
    output/title.txt
    output/description.txt
    output/keywords.txt
    output/hashtags.txt
"""

from __future__ import annotations

import re
from typing import Any

import config
from core.groq_client import groq_client
from core.logger import log_info, log_warning
from core.utils import write_text_file


def _extract_section(text: str, header: str, next_headers: list[str]) -> str:
    """Extract the content under `header:` up until the next known header."""
    pattern = rf"{header}\s*:\s*(.*?)(?=(?:{'|'.join(next_headers)})\s*:|\Z)"
    match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
    return match.group(1).strip() if match else ""


def parse_seo_response(raw: str) -> dict[str, str]:
    headers = ["TITLE", "DESCRIPTION", "KEYWORDS", "TAGS", "HASHTAGS"]
    parsed = {}
    for i, header in enumerate(headers):
        remaining = headers[i + 1:]
        parsed[header.lower()] = _extract_section(raw, header, remaining)
    return parsed


def generate_and_save_seo(topic: str, script_excerpt: str = "") -> dict[str, Any]:
    log_info(f"Generating SEO metadata for topic: {topic}")
    result = groq_client.generate_seo(topic, script_excerpt)
    if not result["success"]:
        return result

    parsed = parse_seo_response(result["data"])
    if not any(parsed.values()):
        log_warning("SEO response could not be parsed into sections; saving raw output.")
        write_text_file(config.OUTPUT_DIR / "seo_raw.txt", result["data"])

    write_text_file(config.OUTPUT_DIR / "title.txt", parsed.get("title", ""))
    write_text_file(
        config.OUTPUT_DIR / "description.txt", parsed.get("description", "")
    )
    keywords_and_tags = (
        f"KEYWORDS:\n{parsed.get('keywords', '')}\n\nTAGS:\n{parsed.get('tags', '')}"
    )
    write_text_file(config.OUTPUT_DIR / "keywords.txt", keywords_and_tags)
    write_text_file(config.OUTPUT_DIR / "hashtags.txt", parsed.get("hashtags", ""))

    return {"success": True, "data": parsed, "error": None}
