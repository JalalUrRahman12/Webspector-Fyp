"""
WebSpector LLM Agent
=====================
Lightweight text-only LLM wrapper used by AgenticOrchestrator for
planning (Stage 2) and analysis (Stage 4). Re-uses existing API keys
from config — no new environment variables required.

Supports:
  - Google Gemini (primary)
  - Anthropic Claude (fallback)
"""

from __future__ import annotations

from typing import Literal, Optional

from config import config
from tools.model_router import router


class LLMAgent:
    """
    Wrapper for text-only LLM calls (no image input).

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

    def __init__(self) -> None:
        print("[LLMAgent] Initialized")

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

        Args:
            prompt:          The prompt to send.
            model:           Model ID, or None to auto-select via ModelRouter.
            temperature:     Creativity level (0.0–1.0). Lower = more deterministic.
            response_format: "json" appends an instruction to return only JSON.

        Returns:
            Raw string response from the model.

        Raises:
            ValueError: If the resolved model provider is unsupported.
            RuntimeError: If the API call fails and no fallback succeeds.
        """
        # Auto-select model when not specified
        if model is None:
            model = router.select_model(
                task_type="understand",
                complexity="complex",
                use_case="testing",
            )

        print(f"[LLMAgent] Using model: {model}")

        # JSON responses: add explicit instruction
        if response_format == "json":
            prompt = (
                prompt
                + "\n\nIMPORTANT: Return ONLY valid JSON. "
                "No markdown code fences, no extra text, no commentary."
            )

        # Dispatch to vendor
        try:
            if "gemini" in model:
                return self._call_gemini(model, prompt, temperature)
            elif "claude" in model:
                return self._call_claude(model, prompt, temperature)
            else:
                # Best-effort: try Gemini default
                fallback_model = "gemini-2.5-flash"
                print(
                    f"[LLMAgent] Unknown model '{model}', falling back to {fallback_model}"
                )
                return self._call_gemini(fallback_model, prompt, temperature)

        except Exception as primary_exc:
            print(f"[LLMAgent] Primary call failed ({primary_exc}), trying fallback …")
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

        max_attempts = 3
        for attempt in range(max_attempts):
            try:
                response = model_instance.generate_content(prompt)
                return response.text
            except ResourceExhausted as e:
                if attempt < max_attempts - 1:
                    print(f"[LLMAgent] ⚠️ Gemini rate limit (429) on attempt {attempt+1}. Retrying in 15s...")
                    time.sleep(15)
                else:
                    raise e

    def _call_claude(self, model: str, prompt: str, temperature: float) -> str:
        """Call the Anthropic Claude text API."""
        from anthropic import Anthropic

        if not config.ANTHROPIC_API_KEY:
            raise RuntimeError("[LLMAgent] ANTHROPIC_API_KEY is not set")

        client = Anthropic(api_key=config.ANTHROPIC_API_KEY)

        response = client.messages.create(
            model=model,
            max_tokens=8192,
            temperature=temperature,
            messages=[{"role": "user", "content": prompt}],
        )

        return response.content[0].text

    def _text_fallback(self, prompt: str, temperature: float) -> str:
        """Try each fallback model in sequence until one succeeds."""
        fallbacks = [m for m in config.FALLBACK_MODELS if m]

        # Prepend stable defaults if not already included
        for default in ("gemini-2.5-flash", "gemini-2.0-flash"):
            if default not in fallbacks:
                fallbacks.insert(0, default)

        for model in fallbacks:
            try:
                print(f"[LLMAgent] Fallback attempt with {model}")
                if "gemini" in model:
                    return self._call_gemini(model, prompt, temperature)
                elif "claude" in model:
                    return self._call_claude(model, prompt, temperature)
            except Exception as exc:
                print(f"[LLMAgent] Fallback {model} failed: {exc}")

        raise RuntimeError(
            "[LLMAgent] All models failed. Check API keys in .env"
        )
