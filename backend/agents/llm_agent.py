"""
WebSpector LLM Agent
=====================
Lightweight text-only LLM wrapper used by AgenticOrchestrator for
planning (Stage 2) and analysis (Stage 4). Re-uses existing API keys
from config — no new environment variables required.

Supports:
  - Google Gemini (primary when ACTIVE_AI_PROVIDER=gemini)
  - Anthropic Claude (primary when ACTIVE_AI_PROVIDER=anthropic)

Provider is controlled entirely by ACTIVE_AI_PROVIDER in .env.
"""

from __future__ import annotations

from typing import Literal, Optional

from config import config
from tools.model_router import router

# Default models per provider
_GEMINI_DEFAULT  = "gemini-2.5-flash"
_CLAUDE_DEFAULT  = "claude-sonnet-4-6"


class LLMAgent:
    """
    Wrapper for text-only LLM calls (no image input).

    Routes all calls based on ACTIVE_AI_PROVIDER in .env:
      - "gemini"     → Gemini primary, Claude fallback
      - "anthropic"  → Claude primary, Gemini fallback

    Used by AgenticOrchestrator to:
      - Generate custom test plans from page understanding (Stage 2)
      - Analyze test results and produce bug reports  (Stage 4)

    Usage::

        llm = LLMAgent()
        plan_json = llm.generate(
            prompt="Generate a test plan for ...",
            response_format="json",
        )
    """

    def __init__(self, provider: str = None) -> None:
        self.provider = provider or config.ACTIVE_AI_PROVIDER
        print(f"[LLMAgent] Initialized  Provider: {self.provider.upper()}")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def generate(
        self,
        prompt: str,
        model: Optional[str] = None,
        temperature: float = 0.3,
        response_format: Literal["text", "json"] = "text",
    ) -> str:
        """
        Generate a text response from an LLM.

        Routes to the provider configured in ACTIVE_AI_PROVIDER (.env).
        If an explicit model is passed it overrides provider routing.

        Args:
            prompt:          The prompt to send.
            model:           Explicit model ID (overrides provider routing).
                             Pass None to let provider routing decide.
            temperature:     Creativity level (0.0–1.0). Lower = more deterministic.
            response_format: "json" appends an instruction to return only JSON.

        Returns:
            Raw string response from the model.
        """
        print(f"[LLMAgent] Active provider: {self.provider}")
        # JSON responses: add explicit instruction
        if response_format == "json":
            prompt = (
                prompt
                + "\n\nIMPORTANT: Return ONLY valid JSON. "
                "No markdown code fences, no extra text, no commentary."
            )

        # If caller specified an explicit model, honour it directly
        if model is not None:
            return self._dispatch(model, prompt, temperature)

        # Otherwise route by ACTIVE_AI_PROVIDER
        try:
            if self.provider == "anthropic":
                return self._call_claude(_CLAUDE_DEFAULT, prompt, temperature)
            else:
                resolved = router.select_model(
                    task_type="understand",
                    complexity="complex",
                    use_case="testing",
                )
                return self._call_gemini(resolved, prompt, temperature)

        except Exception as primary_exc:
            print(f"[LLMAgent] Primary call failed ({primary_exc}), trying fallback …")
            return self._text_fallback(prompt, temperature)

    # ------------------------------------------------------------------
    # Internal dispatcher (used when explicit model ID is passed)
    # ------------------------------------------------------------------

    def _dispatch(self, model: str, prompt: str, temperature: float) -> str:
        """Route to the correct vendor based on model name prefix."""
        try:
            if "gemini" in model:
                return self._call_gemini(model, prompt, temperature)
            elif "claude" in model:
                return self._call_claude(model, prompt, temperature)
            else:
                print(f"[LLMAgent] Unknown model '{model}', falling back to {_GEMINI_DEFAULT}")
                return self._call_gemini(_GEMINI_DEFAULT, prompt, temperature)
        except Exception as exc:
            print(f"[LLMAgent] Explicit model '{model}' failed ({exc}), running fallback…")
            return self._text_fallback(prompt, temperature)

    # ------------------------------------------------------------------
    # Vendor implementations
    # ------------------------------------------------------------------

    def _call_gemini(self, model: str, prompt: str, temperature: float) -> str:
        """Call the Gemini text API with built-in retry for 429 Quota errors."""
        import time
        import google.generativeai as genai
        from google.api_core.exceptions import ResourceExhausted

        if not config.GEMINI_API_KEY:
            raise RuntimeError("[LLMAgent] GEMINI_API_KEY is not set")

        genai.configure(api_key=config.GEMINI_API_KEY)

        generation_config = {
            "temperature": temperature,
            "max_output_tokens": 8192,
        }

        model_instance = genai.GenerativeModel(
            model_name=model,
            generation_config=generation_config,
        )

        print(f"[LLMAgent] → Gemini   model={model}")
        # Allow native exceptions to bubble up to dispatcher/fallback logic
        response = model_instance.generate_content(prompt)
        return response.text

    def _call_claude(self, model: str, prompt: str, temperature: float) -> str:
        """Call the Anthropic Claude text API."""
        try:
            from anthropic import Anthropic
        except ImportError:
            raise RuntimeError(
                "[LLMAgent] 'anthropic' package not installed. "
                "Run: pip install anthropic"
            )

        if not config.ANTHROPIC_API_KEY:
            raise RuntimeError("[LLMAgent] ANTHROPIC_API_KEY is not set in .env")

        print(f"[LLMAgent] → Anthropic  model={model}")
        client = Anthropic(api_key=config.ANTHROPIC_API_KEY)

        response = client.messages.create(
            model=model,
            max_tokens=8192,
            temperature=temperature,
            messages=[{"role": "user", "content": prompt}],
        )

        return response.content[0].text

    def _text_fallback(self, prompt: str, temperature: float) -> str:
        """
        Try fallback models in sequence until one succeeds.

        Fallback order respects self.provider and NEVER crosses over.
        """
        if self.provider == "anthropic":
            fallback_sequence = [
                ("claude", "claude-sonnet-4-6"),
                ("claude", "claude-haiku-4-5"),
            ]
        else:
            fallback_sequence = [
                ("gemini", "gemini-2.5-flash"),
                ("gemini", "gemini-2.0-flash"),
                ("gemini", "gemini-1.5-flash"),
            ]

        # Also honour FALLBACK_MODELS from .env but only for the active provider
        for m in config.FALLBACK_MODELS:
            vendor = "claude" if "claude" in m else "gemini"
            # Only add models that match the active provider
            if (self.provider == "anthropic" and vendor == "claude") or \
               (self.provider != "anthropic" and vendor == "gemini"):
                if (vendor, m) not in fallback_sequence:
                    fallback_sequence.append((vendor, m))

        quota_hit = False
        for vendor, model in fallback_sequence:
            try:
                print(f"[LLMAgent] Fallback attempt → {vendor}:{model}")
                if vendor == "gemini":
                    return self._call_gemini(model, prompt, temperature)
                else:
                    return self._call_claude(model, prompt, temperature)
            except Exception as exc:
                exc_str = str(exc)
                if "429" in exc_str or "Quota" in exc_str or "ResourceExhausted" in str(type(exc).__name__):
                    quota_hit = True
                print(f"[LLMAgent] Fallback {model} failed: {exc}")

        if quota_hit:
            print(f"[LLMAgent] ❌ FATAL QUOTA ERROR during fallback. Terminating test immediately.")
            raise RuntimeError("AI Quota Limit Reached")

        raise RuntimeError(
            "[LLMAgent] All models failed. Check API keys and provider config in .env"
        )
