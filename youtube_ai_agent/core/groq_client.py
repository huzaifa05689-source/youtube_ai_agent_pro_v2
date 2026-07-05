"""
core/groq_client.py
--------------------
Wrapper around the Groq API used for all AI text-generation features:
    - Script generation (hook, storytelling, facts, CTA, structure)
    - SEO generation (titles, descriptions, keywords, tags, hashtags)
    - Research report summarization

The client fails gracefully: every public method returns a result dict of
the shape {"success": bool, "data": ..., "error": str | None} so the UI
never crashes on a bad/missing API key or network failure.
"""

from __future__ import annotations

from typing import Any

from groq import Groq

import config
from core.logger import log_error, log_info, log_success, log_warning
from core.utils import retry


class GroqClient:
    def __init__(self) -> None:
        self._client: Groq | None = None
        self._model = config.get_groq_model()

    # ------------------------------------------------------------------
    def _get_client(self) -> Groq:
        api_key = config.get_groq_key()
        if not api_key:
            raise ValueError("Groq API key is not set. Please add it in Settings.")
        if self._client is None:
            self._client = Groq(api_key=api_key)
        return self._client

    def refresh(self) -> None:
        """Force the client to re-read the API key (called after Settings save)."""
        self._client = None
        self._model = config.get_groq_model()

    # ------------------------------------------------------------------
    def validate_key(self) -> dict[str, Any]:
        """Perform a minimal request to confirm the API key works."""
        try:
            client = self._get_client()
            client.chat.completions.create(
                model=self._model,
                messages=[{"role": "user", "content": "Reply with the single word: OK"}],
                max_tokens=5,
            )
            log_success("Groq API key validated successfully.")
            return {"success": True, "data": "Connected", "error": None}
        except Exception as e:
            log_error("Groq API validation failed", e)
            return {"success": False, "data": None, "error": str(e)}

    # ------------------------------------------------------------------
    @staticmethod
    def _looks_like_model_deprecation(exc: Exception) -> bool:
        text = str(exc).lower()
        return any(
            marker in text
            for marker in ("decommission", "deprecat", "model_not_found", "does not exist")
        )

    @retry(max_attempts=3, delay_seconds=2.0)
    def _complete(self, system_prompt: str, user_prompt: str, max_tokens: int = 2000) -> str:
        client = self._get_client()
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        try:
            response = client.chat.completions.create(
                model=self._model, messages=messages, max_tokens=max_tokens, temperature=0.8,
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            # Groq periodically retires models. If the configured model was
            # decommissioned, transparently fall back once instead of hard
            # failing the whole request.
            if self._looks_like_model_deprecation(e) and self._model != config.FALLBACK_GROQ_MODEL:
                log_warning(
                    f"Model '{self._model}' appears deprecated ({e}); "
                    f"retrying with fallback '{config.FALLBACK_GROQ_MODEL}'."
                )
                self._model = config.FALLBACK_GROQ_MODEL
                response = client.chat.completions.create(
                    model=self._model, messages=messages, max_tokens=max_tokens, temperature=0.8,
                )
                return response.choices[0].message.content.strip()
            raise

    # ------------------------------------------------------------------
    # PUBLIC GENERATION METHODS
    # ------------------------------------------------------------------
    def generate_script(
        self,
        topic: str,
        research_context: str = "",
        tone: str = "engaging and energetic",
        target_length_minutes: int = 8,
    ) -> dict[str, Any]:
        """Generate a full YouTube video script with hook, body, and CTA."""
        try:
            system_prompt = (
                "You are an elite YouTube scriptwriter who has written scripts for "
                "channels with tens of millions of subscribers. You specialize in "
                "high-retention hooks, storytelling, and strong calls to action."
            )
            user_prompt = f"""
Write a complete YouTube video script about: "{topic}"

Tone: {tone}
Target length: approximately {target_length_minutes} minutes when spoken aloud.

Research context to ground the facts (may be empty):
{research_context or "No additional research provided."}

Structure the script with these clearly labeled sections:
1. HOOK (first 15 seconds - must grab attention immediately)
2. INTRODUCTION (set up what the viewer will learn/experience)
3. MAIN CONTENT (storytelling, facts, examples, broken into clear beats)
4. CLIMAX / KEY INSIGHT (the most valuable or surprising part)
5. CALL TO ACTION (subscribe, like, comment prompt, natural and not pushy)
6. OUTRO

Write in a natural spoken voice, as if narrating directly to camera.
"""
            content = self._complete(system_prompt, user_prompt, max_tokens=3000)
            log_success(f"Script generated for topic: {topic}")
            return {"success": True, "data": content, "error": None}
        except Exception as e:
            log_error("Script generation failed", e)
            return {"success": False, "data": None, "error": str(e)}

    def generate_hook(self, topic: str) -> dict[str, Any]:
        try:
            system_prompt = "You write viral, scroll-stopping YouTube video hooks."
            user_prompt = (
                f"Write 5 different high-retention hook options (1-3 sentences each) "
                f"for a YouTube video about: '{topic}'. Number them 1-5."
            )
            content = self._complete(system_prompt, user_prompt, max_tokens=500)
            return {"success": True, "data": content, "error": None}
        except Exception as e:
            log_error("Hook generation failed", e)
            return {"success": False, "data": None, "error": str(e)}

    def generate_seo(self, topic: str, script_excerpt: str = "") -> dict[str, Any]:
        """Generate SEO title, description, keywords, tags, and hashtags."""
        try:
            system_prompt = (
                "You are a YouTube SEO expert who has optimized thousands of videos "
                "to rank on the front page and in suggested videos."
            )
            user_prompt = f"""
Generate complete YouTube SEO metadata for a video about: "{topic}"

Context from the script (may be empty):
{script_excerpt[:1500] if script_excerpt else "No script excerpt provided."}

Return the response using EXACTLY this format with these exact section headers:

TITLE:
(One single compelling, click-worthy title under 70 characters)

DESCRIPTION:
(A rich 150-300 word YouTube description including a hook line, summary,
and a natural call to action)

KEYWORDS:
(15-20 comma-separated SEO keywords, ordered by relevance)

TAGS:
(15-20 comma-separated YouTube video tags)

HASHTAGS:
(8-10 hashtags starting with #, space-separated)
"""
            content = self._complete(system_prompt, user_prompt, max_tokens=1500)
            log_success(f"SEO metadata generated for topic: {topic}")
            return {"success": True, "data": content, "error": None}
        except Exception as e:
            log_error("SEO generation failed", e)
            return {"success": False, "data": None, "error": str(e)}

    def summarize_research(self, topic: str, videos_data: list[dict]) -> dict[str, Any]:
        """Turn raw YouTube research results into a readable analysis report."""
        try:
            system_prompt = (
                "You are a YouTube content strategist analyzing competitor videos "
                "to find winning patterns."
            )
            compact = "\n".join(
                f"- {v.get('title', '')} | Views: {v.get('views', 0)} | "
                f"Likes: {v.get('likes', 0)} | Channel: {v.get('channel', '')}"
                for v in videos_data[:15]
            )
            user_prompt = f"""
Topic researched: "{topic}"

Top performing videos found:
{compact}

Write a concise research report covering:
1. Common patterns among top performers (title style, length, hooks)
2. What content gaps or opportunities exist
3. Recommended angle for a new video on this topic
4. Suggested title direction
"""
            content = self._complete(system_prompt, user_prompt, max_tokens=1200)
            return {"success": True, "data": content, "error": None}
        except Exception as e:
            log_error("Research summarization failed", e)
            return {"success": False, "data": None, "error": str(e)}


# Singleton instance used throughout the app
groq_client = GroqClient()
