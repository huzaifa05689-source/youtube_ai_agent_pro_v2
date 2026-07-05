"""
core/pipeline.py
-------------------
Runs the full end-to-end automation pipeline triggered by the
"Run Full Pipeline" button on the Dashboard:

    1. YouTube research on the topic
    2. AI research report summary
    3. AI script generation (using research as context)
    4. AI SEO generation (using script as context)
    5. Pexels HD asset download (images + videos)
    6. Save everything as a Project

Each step reports progress via a callback so the UI can update a progress
bar and status label without freezing (this function is expected to be
run inside a worker thread by the caller).
"""

from __future__ import annotations

from typing import Any, Callable

import config
from core.asset_downloader import download_assets_for_topic
from core.groq_client import groq_client
from core.logger import log_error, log_info, log_success
from core.project_manager import create_project
from core.script_generator import generate_and_save_script
from core.seo_generator import generate_and_save_seo
from core.utils import write_text_file
from core.youtube_client import youtube_client

ProgressCallback = Callable[[str, int, str], None]  # (stage, percent, message)


def run_full_pipeline(
    topic: str,
    progress_callback: ProgressCallback | None = None,
) -> dict[str, Any]:
    def report(stage: str, percent: int, message: str) -> None:
        log_info(f"[Pipeline] ({percent}%) {stage}: {message}")
        if progress_callback:
            progress_callback(stage, percent, message)

    try:
        # ------------------------------------------------------------
        # STEP 1: YouTube Research
        # ------------------------------------------------------------
        report("Research", 5, "Searching YouTube for top videos...")
        research_result = youtube_client.search_videos(topic, max_results=12)
        if not research_result["success"]:
            return {"success": False, "data": None,
                    "error": f"Research failed: {research_result['error']}"}
        videos = research_result["data"]
        report("Research", 20, f"Found {len(videos)} videos.")

        # ------------------------------------------------------------
        # STEP 2: AI Research Analysis
        # ------------------------------------------------------------
        report("Analysis", 25, "Analyzing competitor videos with AI...")
        analysis_result = groq_client.summarize_research(topic, videos)
        analysis_text = analysis_result.get("data", "") or ""
        if analysis_text:
            write_text_file(config.OUTPUT_DIR / "analysis.txt", analysis_text)
        report("Analysis", 35, "Research analysis complete.")

        # ------------------------------------------------------------
        # STEP 3: Script Generation
        # ------------------------------------------------------------
        report("Script", 45, "Generating video script with AI...")
        script_result = generate_and_save_script(topic, research_context=analysis_text)
        if not script_result["success"]:
            return {"success": False, "data": None,
                    "error": f"Script generation failed: {script_result['error']}"}
        script_text = script_result["data"]
        report("Script", 60, "Script generated successfully.")

        # ------------------------------------------------------------
        # STEP 4: SEO Generation
        # ------------------------------------------------------------
        report("SEO", 65, "Generating SEO metadata with AI...")
        seo_result = generate_and_save_seo(topic, script_excerpt=script_text)
        if not seo_result["success"]:
            return {"success": False, "data": None,
                    "error": f"SEO generation failed: {seo_result['error']}"}
        report("SEO", 75, "SEO metadata generated successfully.")

        # ------------------------------------------------------------
        # STEP 5: Asset Download
        # ------------------------------------------------------------
        report("Assets", 80, "Downloading HD images and videos from Pexels...")

        def asset_progress(kind: str, idx: int, total: int, filename: str) -> None:
            pct = 80 + int((idx / max(total, 1)) * 15)
            report("Assets", min(pct, 95), f"Downloaded {kind}: {filename}")

        assets_result = download_assets_for_topic(
            topic, image_count=10, video_count=5, progress_callback=asset_progress
        )

        # ------------------------------------------------------------
        # STEP 6: Save Project
        # ------------------------------------------------------------
        report("Project", 97, "Saving project...")
        project_result = create_project(
            name=topic,
            topic=topic,
            script=script_text,
            seo=seo_result["data"],
            research=videos,
            asset_paths=assets_result.get("data", {}),
        )

        report("Complete", 100, "Full pipeline finished successfully!")
        log_success(f"Full pipeline completed for topic: {topic}")

        return {
            "success": True,
            "data": {
                "research": videos,
                "analysis": analysis_text,
                "script": script_text,
                "seo": seo_result["data"],
                "assets": assets_result.get("data", {}),
                "project_path": project_result.get("data"),
            },
            "error": None,
        }

    except Exception as e:
        log_error("Full pipeline execution failed", e)
        return {"success": False, "data": None, "error": str(e)}
