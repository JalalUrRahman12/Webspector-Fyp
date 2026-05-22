"""
WebSpector Configuration — Multi-Model Support
================================================
Loads settings from .env with verified API model names for
Google Gemini and Anthropic Claude.
"""

from __future__ import annotations

from typing import Literal
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()


class Settings(BaseSettings):
    """Application settings with multi-model vision support."""

    # ------------------------------------------------------------------
    # Database
    # ------------------------------------------------------------------
    DATABASE_URL: str = Field(
        default="postgresql://postgres:postgres@localhost:5432/webspector",
    )

    # ------------------------------------------------------------------
    # Server
    # ------------------------------------------------------------------
    HOST: str  = Field(default="0.0.0.0")
    PORT: int  = Field(default=8000)
    DEBUG: bool = Field(default=True)

    # ------------------------------------------------------------------
    # Active AI Provider
    # Controls which provider is PRIMARY for all LLM + Vision calls.
    # Options: "gemini" | "anthropic"
    # ------------------------------------------------------------------
    ACTIVE_AI_PROVIDER: Literal["gemini", "anthropic"] = Field(
        default="gemini",
        description="Primary AI provider — gemini (free) or anthropic (paid)",
    )

    # ------------------------------------------------------------------
    # Vision model selection  (ALL verified API names)
    # ------------------------------------------------------------------
    VISION_MODEL: Literal[
        # ── Gemini Stable FREE ───────────────────────────────────────
        "gemini-2.5-flash",        # Best stable — 1500 req/day FREE
        "gemini-2.5-pro",          # Quality stable — 50 req/day FREE
        "gemini-2.0-flash",        # Backup stable — proven, older
        "gemini-1.5-flash",        # Legacy stable — wide availability
        "gemini-1.5-pro",          # Legacy quality

        # ── Gemini Preview FREE (experimental) ──────────────────────
        "gemini-3.1-pro-preview",  # Latest agentic (preview)
        "gemini-3-flash-preview",  # Latest fast    (preview)
        "gemini-3-pro-preview",    # Latest quality (preview)
        "gemini-2.0-flash-thinking-exp",  # Thinking mode (experimental)

        # ── Claude Paid — Latest Models ─────────────────────────────
        "claude-opus-4-6",         # Best reasoning  — flagship
        "claude-sonnet-4-6",       # Best value      — recommended
        "claude-sonnet-4-5",       # Previous sonnet — stable
        "claude-haiku-4-5",        # Fastest Claude  — budget
        "claude-haiku-3-5",        # Previous haiku  — very fast

        # ── Legacy ───────────────────────────────────────────────────
        "gpt-4o",                  # OpenAI legacy fallback

        # ── Auto ─────────────────────────────────────────────────────
        "auto",                    # ModelRouter decides
    ] = Field(
        default="gemini-2.5-flash",
        description="Primary vision model — set default to most stable option",
    )

    MODEL_ROUTING: Literal["single", "adaptive", "fallback"] = Field(
        default="adaptive",
        description="single=always VISION_MODEL, adaptive=choose per task, fallback=try chain",
    )

    # ------------------------------------------------------------------
    # API Keys
    # ------------------------------------------------------------------
    GEMINI_API_KEY: str = Field(
        default="",
        description="Google Gemini key — FREE at aistudio.google.com",
    )

    ANTHROPIC_API_KEY: str = Field(
        default="",
        description="Anthropic Claude key — ~$5 start credit at console.anthropic.com",
    )

    OPENAI_API_KEY: str = Field(
        default="",
        description="OpenAI key — legacy fallback only",
    )

    # ------------------------------------------------------------------
    # Claude-specific
    # ------------------------------------------------------------------
    CLAUDE_THINKING_MODE: Literal["disabled", "adaptive", "enabled"] = Field(
        default="adaptive",
    )

    CLAUDE_EFFORT_LEVEL: Literal["low", "medium", "high", "max"] = Field(
        default="medium",
    )

    # ------------------------------------------------------------------
    # Fallback  (stable models only in default chain)
    # ------------------------------------------------------------------
    ENABLE_FALLBACK: bool = Field(default=True)

    FALLBACK_MODELS: list[str] = Field(
        default=["gemini-2.5-flash", "gemini-2.0-flash"],
        description="Fallback chain — stable models recommended",
    )

    # ------------------------------------------------------------------
    # Retry
    # ------------------------------------------------------------------
    MAX_RETRIES: int   = Field(default=3)
    RETRY_DELAY: float = Field(default=2.0)

    # ------------------------------------------------------------------
    # Validators
    # ------------------------------------------------------------------
    @field_validator("GEMINI_API_KEY", "ANTHROPIC_API_KEY", "OPENAI_API_KEY", mode="before")
    @classmethod
    def _warn_if_empty(cls, v: str, info) -> str:
        if v and v.strip() not in ("", "your-gemini-key-here", "your-anthropic-key-here"):
            if len(v.strip()) < 10:
                print(f"[Config] ⚠️  {info.field_name} looks too short — check .env")
        return v.strip() if v else ""

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": False,
        "extra": "ignore",
    }


# Singleton
config = Settings()

if config.DEBUG:
    print("\n[Config] WebSpector Multi-Model Configuration")
    print(f"[Config] Primary Model : {config.VISION_MODEL}")
    print(f"[Config] Routing       : {config.MODEL_ROUTING}")
    print(f"[Config] Gemini Key    : {'[OK] Set' if config.GEMINI_API_KEY else '[FAIL] Missing'}")
    print(f"[Config] Anthropic Key : {'[OK] Set' if config.ANTHROPIC_API_KEY else '[FAIL] Missing'}")
    print(f"[Config] OpenAI Key    : {'[OK] Set (legacy)' if config.OPENAI_API_KEY else '—'}")
    print(f"[Config] Fallback      : {'enabled' if config.ENABLE_FALLBACK else 'disabled'}")

    # ── Provider confirmation  (easy visual check after .env change) ──
    if config.ACTIVE_AI_PROVIDER == "anthropic":
        print(f"[Config] AI Provider   : ANTHROPIC (Claude)")
        print(f"[Config] Gemini configured as fallback only")
        if not config.ANTHROPIC_API_KEY:
            print(f"[Config] ⚠️  WARNING: ACTIVE_AI_PROVIDER=anthropic but ANTHROPIC_API_KEY is missing!")
    else:
        print(f"[Config] AI Provider   : GEMINI (Primary)")

    print()
