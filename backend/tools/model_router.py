"""
WebSpector Model Router
========================
Selects the best vision model per task using verified API model names.

Stability tiers
---------------
STABLE  — production-ready, proven API endpoints, high quotas
PREVIEW — experimental, may have rate limits or API instability
LEGACY  — not recommended for new code
"""

from __future__ import annotations

from typing import Literal
from config import config


# ── Verified API model names (March 2026) ─────────────────────────────────

STABLE_MODELS: list[str] = [
    # Google Gemini stable
    "gemini-2.5-flash",    # 1500 req/day free — best stable default
    "gemini-2.5-pro",      # 50 req/day free   — best free quality
    "gemini-2.0-flash",    # proven older stable

    # Anthropic Claude stable
    "claude-opus-4-6",     # best reasoning, $5 credit
    "claude-sonnet-4-6",   # best value, $5 credit
    "claude-haiku-4-5",    # fastest Claude, $5 credit

    # Legacy
    "gpt-4o",
]

PREVIEW_MODELS: list[str] = [
    "gemini-3.1-pro-preview",   # latest agentic (experimental)
    "gemini-3-flash-preview",   # latest fast    (experimental)
    "gemini-3-pro-preview",     # latest quality (experimental)
]


class ModelRouter:
    """
    Routes vision requests to the best available model.

    Routing strategies
    ------------------
    single   : always use ``config.VISION_MODEL``
    adaptive : pick per task_type + complexity + use_case
    fallback : use primary, then stable fallback chain
    """

    def __init__(self) -> None:
        self.primary_model    = config.VISION_MODEL
        self.routing_strategy = config.MODEL_ROUTING
        self.available_models = self._detect_available_models()

        print(f"[ModelRouter] Strategy  : {self.routing_strategy}")
        print(f"[ModelRouter] Primary   : {self.primary_model}")
        print(
            f"[ModelRouter] Available : "
            f"{', '.join(self.available_models) or 'none'}"
        )

        if self.primary_model in PREVIEW_MODELS:
            print(
                f"[ModelRouter] ⚠️  Primary is a PREVIEW model: {self.primary_model}"
            )
            print(
                "[ModelRouter]    Preview models may have rate limits or instability."
            )

        if not self.available_models:
            print(
                "[ModelRouter] ⚠️  No models available — "
                "set GEMINI_API_KEY or ANTHROPIC_API_KEY in .env"
            )

    # ------------------------------------------------------------------
    # Detection
    # ------------------------------------------------------------------

    def _detect_available_models(self) -> list[str]:
        """Return every model whose API key is present."""
        available: list[str] = []

        if config.GEMINI_API_KEY:
            # Stable Gemini first
            available.extend([
                "gemini-2.5-flash",
                "gemini-2.5-pro",
                "gemini-2.0-flash",
            ])
            # Preview Gemini (registered but used last in fallback)
            available.extend(PREVIEW_MODELS)

        if config.ANTHROPIC_API_KEY:
            available.extend([
                "claude-opus-4-6",
                "claude-sonnet-4-6",
                "claude-haiku-4-5",
            ])

        if config.OPENAI_API_KEY:
            available.append("gpt-4o")

        return available

    # ------------------------------------------------------------------
    # Selection
    # ------------------------------------------------------------------

    def select_model(
        self,
        task_type: Literal["understand", "detect_bugs", "analyze_form"],
        complexity: Literal["simple", "medium", "complex"] = "medium",
        use_case:   Literal["testing", "demo", "production"] = "testing",
    ) -> str:
        """Return the best model ID for the given task context."""
        if self.routing_strategy == "single":
            return self.primary_model
        # adaptive + fallback both use adaptive selection as starting point
        return self._adaptive_select(task_type, complexity, use_case)

    def _adaptive_select(
        self, task_type: str, complexity: str, use_case: str
    ) -> str:
        """Deterministic priority: stable > preview, paid > free for quality."""

        def first(*candidates: str) -> str | None:
            for m in candidates:
                if m in self.available_models:
                    return m
            return None

        # Demo — best quality wins
        if use_case == "demo":
            return first(
                "claude-opus-4-6", "claude-sonnet-4-6",
                "gemini-2.5-pro", "gemini-3.1-pro-preview",
            ) or self.primary_model

        # Complex pages — deep reasoning
        if complexity == "complex":
            return first(
                "claude-sonnet-4-6", "gemini-2.5-pro",
                "gemini-3.1-pro-preview", "claude-haiku-4-5",
            ) or self.primary_model

        # Simple pages — speed first
        if complexity == "simple":
            return first(
                "gemini-2.5-flash", "gemini-2.0-flash",
                "gemini-3-flash-preview", "claude-haiku-4-5",
            ) or self.primary_model

        # Stage 1: agentic page understanding
        if task_type == "understand":
            return first(
                "gemini-2.5-pro", "gemini-3.1-pro-preview",
                "claude-sonnet-4-6", "gemini-2.5-flash",
            ) or self.primary_model

        # Stage 2: bug detection — speed + good vision
        if task_type == "detect_bugs":
            return first(
                "gemini-2.5-flash", "gemini-2.0-flash",
                "gemini-3-flash-preview", "gemini-2.5-pro",
            ) or self.primary_model

        # Form analysis — any fast model
        if task_type == "analyze_form":
            return first(
                "gemini-2.5-flash", "gemini-2.0-flash",
                "claude-haiku-4-5", "gemini-3-flash-preview",
            ) or self.primary_model

        return self.primary_model

    # ------------------------------------------------------------------
    # Fallback chain  (stable before preview)
    # ------------------------------------------------------------------

    def get_fallback_models(self, failed_model: str) -> list[str]:
        """
        Return up to 3 fallback models, stable before preview.
        Preview models are only included if no stable alternative exists.
        """
        if not config.ENABLE_FALLBACK:
            return []

        # Stable first, then preview
        priority: list[str] = [
            "gemini-2.5-flash",
            "gemini-2.0-flash",
            "gemini-2.5-pro",
            "claude-sonnet-4-6",
            "claude-haiku-4-5",
            "gemini-3-flash-preview",
            "gemini-3.1-pro-preview",
            "gemini-3-pro-preview",
            "gpt-4o",
        ]

        fallbacks = [
            m for m in priority
            if m != failed_model and m in self.available_models
        ]

        # Honour FALLBACK_MODELS from config (add any extras not already listed)
        for m in config.FALLBACK_MODELS:
            if m not in fallbacks and m != failed_model and m in self.available_models:
                fallbacks.append(m)

        chain = fallbacks[:3]
        if chain:
            print(f"[ModelRouter] Fallback chain: {' → '.join(chain)}")
        return chain

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def is_stable(self, model_id: str) -> bool:
        """Return True if *model_id* is in the stable tier."""
        return model_id in STABLE_MODELS

    def is_preview(self, model_id: str) -> bool:
        """Return True if *model_id* is in the preview tier."""
        return model_id in PREVIEW_MODELS

    def get_model_info(self, model_id: str) -> dict:
        """Return metadata dict for *model_id*."""
        if model_id.startswith("gemini"):
            provider = "google"
        elif model_id.startswith("claude"):
            provider = "anthropic"
        else:
            provider = "openai"

        return {
            "id":         model_id,
            "provider":   provider,
            "stable":     self.is_stable(model_id),
            "is_preview": self.is_preview(model_id),
            "available":  model_id in self.available_models,
        }


# Module-level singleton
router = ModelRouter()
