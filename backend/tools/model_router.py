"""
WebSpector Model Router
========================
Selects the best vision model per task using verified API model names.

Stability tiers
---------------
STABLE  — production-ready, proven API endpoints, high quotas
PREVIEW — experimental, may have rate limits or API instability
LEGACY  — not recommended for new code

Provider routing
----------------
When ACTIVE_AI_PROVIDER=anthropic, Claude models are preferred in adaptive selection.
When ACTIVE_AI_PROVIDER=gemini (default), Gemini models are preferred.
"""

from __future__ import annotations

from typing import Literal
from config import config


# ── ALL verified API model names ─────────────────────────────────────────────

GEMINI_STABLE: list[str] = [
    "gemini-2.5-flash",               # 1500 req/day FREE — best default
    "gemini-2.5-pro",                 # 50 req/day FREE — best free quality
    "gemini-2.0-flash",               # Proven backup stable
    "gemini-1.5-flash",               # Legacy, very fast
    "gemini-1.5-pro",                 # Legacy quality
]

GEMINI_PREVIEW: list[str] = [
    "gemini-3.1-pro-preview",         # Latest agentic (experimental)
    "gemini-3-flash-preview",         # Latest fast    (experimental)
    "gemini-3-pro-preview",           # Latest quality (experimental)
    "gemini-2.0-flash-thinking-exp",  # Thinking mode  (experimental)
]

CLAUDE_MODELS: list[str] = [
    "claude-opus-4-6",                # Flagship — best reasoning
    "claude-sonnet-4-6",              # Best value — recommended
    "claude-sonnet-4-5",              # Previous sonnet — stable
    "claude-haiku-4-5",               # Fastest Claude — budget
    "claude-haiku-3-5",               # Previous haiku — very fast
]

# Convenience groupings
STABLE_MODELS: list[str] = GEMINI_STABLE + CLAUDE_MODELS + ["gpt-4o"]
PREVIEW_MODELS: list[str] = GEMINI_PREVIEW

# All model IDs — for frontend model picker
ALL_MODELS: dict[str, list[str]] = {
    "gemini_stable":  GEMINI_STABLE,
    "gemini_preview": GEMINI_PREVIEW,
    "claude":         CLAUDE_MODELS,
    "legacy":         ["gpt-4o"],
}


class ModelRouter:
    """
    Routes vision requests to the best available model.

    Routing strategies
    ------------------
    single   : always use ``config.VISION_MODEL``
    adaptive : pick per task_type + complexity + use_case + ACTIVE_AI_PROVIDER
    fallback : use primary, then stable fallback chain
    """

    def __init__(self) -> None:
        self.primary_model      = config.VISION_MODEL
        self.routing_strategy   = config.MODEL_ROUTING
        self.active_provider    = config.ACTIVE_AI_PROVIDER
        self.available_models   = self._detect_available_models()

        print(f"[ModelRouter] Strategy  : {self.routing_strategy}")
        print(f"[ModelRouter] Provider  : {self.active_provider.upper()}")
        print(f"[ModelRouter] Primary   : {self.primary_model}")
        print(
            f"[ModelRouter] Available : "
            f"{', '.join(self.available_models[:5]) or 'none'}"
            + (f" ... +{len(self.available_models)-5} more" if len(self.available_models) > 5 else "")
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
        """Return every model whose API key is present, provider-order aware."""
        available: list[str] = []

        if self.active_provider == "anthropic":
            # Claude first when Anthropic is primary
            if config.ANTHROPIC_API_KEY:
                available.extend(CLAUDE_MODELS)
            if config.GEMINI_API_KEY:
                available.extend(GEMINI_STABLE)
                available.extend(GEMINI_PREVIEW)
        else:
            # Gemini first (default)
            if config.GEMINI_API_KEY:
                available.extend(GEMINI_STABLE)
                available.extend(GEMINI_PREVIEW)
            if config.ANTHROPIC_API_KEY:
                available.extend(CLAUDE_MODELS)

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
        provider:   str = None,
    ) -> str:
        """Return the best model ID for the given task context."""
        if self.routing_strategy == "single":
            return self.primary_model
        # adaptive + fallback both use adaptive selection as starting point
        return self._adaptive_select(task_type, complexity, use_case, provider)

    def _adaptive_select(
        self, task_type: str, complexity: str, use_case: str, provider: str = None
    ) -> str:
        """
        Deterministic priority selection respecting explicit provider override or ACTIVE_AI_PROVIDER.
        When anthropic: Claude preferred. When gemini: Gemini preferred.
        """

        def first(*candidates: str) -> str | None:
            for m in candidates:
                if m in self.available_models:
                    return m
            return None

        active_provider = provider or self.active_provider

        # Anthropic-primary routing
        if active_provider == "anthropic":
            if use_case == "demo" or complexity == "complex":
                return first(
                    "claude-opus-4-6", "claude-sonnet-4-6",
                    "claude-sonnet-4-5", "gemini-2.5-pro",
                ) or self.primary_model

            if complexity == "simple":
                return first(
                    "claude-haiku-4-5", "claude-haiku-3-5",
                    "gemini-2.5-flash", "gemini-2.0-flash",
                ) or self.primary_model

            if task_type == "understand":
                return first(
                    "claude-sonnet-4-6", "claude-opus-4-6",
                    "gemini-2.5-pro", "gemini-2.5-flash",
                ) or self.primary_model

            if task_type == "detect_bugs":
                return first(
                    "claude-sonnet-4-6", "claude-haiku-4-5",
                    "gemini-2.5-flash",
                ) or self.primary_model

            if task_type == "analyze_form":
                return first(
                    "claude-haiku-4-5", "claude-sonnet-4-6",
                    "gemini-2.5-flash",
                ) or self.primary_model

            return first("claude-sonnet-4-6", "gemini-2.5-flash") or self.primary_model

        # Gemini-primary routing (default)
        if use_case == "demo":
            return first(
                "claude-opus-4-6", "claude-sonnet-4-6",
                "gemini-2.5-pro", "gemini-3.1-pro-preview",
            ) or self.primary_model

        if complexity == "complex":
            return first(
                "claude-sonnet-4-6", "gemini-2.5-pro",
                "gemini-3.1-pro-preview", "claude-haiku-4-5",
            ) or self.primary_model

        if complexity == "simple":
            return first(
                "gemini-2.5-flash", "gemini-2.0-flash",
                "gemini-3-flash-preview", "claude-haiku-4-5",
            ) or self.primary_model

        if task_type == "understand":
            return first(
                "gemini-2.5-pro", "gemini-3.1-pro-preview",
                "claude-sonnet-4-6", "gemini-2.5-flash",
            ) or self.primary_model

        if task_type == "detect_bugs":
            return first(
                "gemini-2.5-flash", "gemini-2.0-flash",
                "gemini-3-flash-preview", "gemini-2.5-pro",
            ) or self.primary_model

        if task_type == "analyze_form":
            return first(
                "gemini-2.5-flash", "gemini-2.0-flash",
                "claude-haiku-4-5", "gemini-3-flash-preview",
            ) or self.primary_model

        return self.primary_model

    # ------------------------------------------------------------------
    # Fallback chain  (stable before preview)
    # ------------------------------------------------------------------

    def get_fallback_models(self, failed_model: str, provider: str = None) -> list[str]:
        """
        Return up to 3 fallback models, stable before preview.
        Respects the requested provider and NEVER crosses over.
        """
        if not config.ENABLE_FALLBACK:
            return []

        active_provider = provider or self.active_provider

        if active_provider == "anthropic":
            priority: list[str] = [
                "claude-sonnet-4-6",
                "claude-sonnet-4-5",
                "claude-haiku-4-5",
                "claude-haiku-3-5",
            ]
        else:
            priority = [
                "gemini-2.5-flash",
                "gemini-2.0-flash",
                "gemini-1.5-flash",
                "gemini-2.5-pro",
                "gemini-3-flash-preview",
                "gemini-3.1-pro-preview",
                "gemini-3-pro-preview",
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
    # Frontend model picker support
    # ------------------------------------------------------------------

    def get_all_models_for_frontend(self) -> dict:
        """
        Return full model catalogue for the frontend model picker.
        Groups models by provider and stability tier.
        """
        return {
            "gemini": {
                "stable": [
                    {"id": "gemini-2.5-flash", "label": "Gemini 2.5 Flash", "tier": "free", "speed": "fast"},
                    {"id": "gemini-2.5-pro",   "label": "Gemini 2.5 Pro",   "tier": "free", "speed": "medium"},
                    {"id": "gemini-2.0-flash", "label": "Gemini 2.0 Flash", "tier": "free", "speed": "fast"},
                    {"id": "gemini-1.5-flash", "label": "Gemini 1.5 Flash", "tier": "free", "speed": "fast"},
                    {"id": "gemini-1.5-pro",   "label": "Gemini 1.5 Pro",   "tier": "free", "speed": "medium"},
                ],
                "preview": [
                    {"id": "gemini-3.1-pro-preview",        "label": "Gemini 3.1 Pro Preview",    "tier": "free-preview", "speed": "medium"},
                    {"id": "gemini-3-flash-preview",         "label": "Gemini 3 Flash Preview",    "tier": "free-preview", "speed": "fast"},
                    {"id": "gemini-3-pro-preview",           "label": "Gemini 3 Pro Preview",      "tier": "free-preview", "speed": "medium"},
                    {"id": "gemini-2.0-flash-thinking-exp",  "label": "Gemini 2.0 Flash Thinking", "tier": "free-preview", "speed": "medium"},
                ],
            },
            "claude": {
                "stable": [
                    {"id": "claude-opus-4-6",    "label": "Claude Opus 4.6",   "tier": "paid", "speed": "slow"},
                    {"id": "claude-sonnet-4-6",  "label": "Claude Sonnet 4.6", "tier": "paid", "speed": "medium"},
                    {"id": "claude-sonnet-4-5",  "label": "Claude Sonnet 4.5", "tier": "paid", "speed": "medium"},
                    {"id": "claude-haiku-4-5",   "label": "Claude Haiku 4.5",  "tier": "paid", "speed": "fast"},
                    {"id": "claude-haiku-3-5",   "label": "Claude Haiku 3.5",  "tier": "paid", "speed": "fast"},
                ],
            },
        }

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
