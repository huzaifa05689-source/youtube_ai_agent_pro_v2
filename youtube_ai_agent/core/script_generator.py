"""
core/script_generator.py
--------------------------
Orchestrates AI script generation and persists results to output/script.txt
"""

from __future__ import annotations

from typing import Any

import config
from core.groq_client import groq_client
from core.logger import log_info
from core.utils import write_text_file


def generate_and_save_script(
    topic: str, research_context: str = "", tone: str = "engaging and energetic"
) -> dict[str, Any]:
    log_info(f"Generating script for topic: {topic}")
    result = groq_client.generate_script(topic, research_context, tone)
    if result["success"]:
        write_text_file(config.OUTPUT_DIR / "script.txt", result["data"])
    return result


def generate_hook_only(topic: str) -> dict[str, Any]:
    return groq_client.generate_hook(topic)
