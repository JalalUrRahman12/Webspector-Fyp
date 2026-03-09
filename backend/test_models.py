"""
WebSpector Model Validation Script
====================================
Verifies that all configured model names match actual API endpoints.

Usage (from the backend/ directory):
    python test_models.py

Exit codes:
    0 — all available models confirmed working
    1 — one or more errors detected
"""

from __future__ import annotations

import sys
import os

sys.path.insert(0, os.path.dirname(__file__))


# ── Test 1: ModelRouter constants ────────────────────────────────────────────

def test_model_router() -> bool:
    print("\n" + "=" * 70)
    print("TEST 1: ModelRouter — model name constants")
    print("=" * 70)

    try:
        from tools.model_router import router, STABLE_MODELS, PREVIEW_MODELS

        expected_stable = [
            "gemini-2.5-flash",
            "gemini-2.5-pro",
            "gemini-2.0-flash",
            "claude-opus-4-6",
            "claude-sonnet-4-6",
            "claude-haiku-4-5",
        ]
        expected_preview = [
            "gemini-3.1-pro-preview",
            "gemini-3-flash-preview",
            "gemini-3-pro-preview",
        ]

        ok = True
        for m in expected_stable:
            if m in STABLE_MODELS:
                print(f"  ✅ {m} in STABLE_MODELS")
            else:
                print(f"  ❌ {m} NOT in STABLE_MODELS")
                ok = False

        for m in expected_preview:
            if m in PREVIEW_MODELS:
                print(f"  ✅ {m} in PREVIEW_MODELS")
            else:
                print(f"  ❌ {m} NOT in PREVIEW_MODELS")
                ok = False

        print(f"\n  Primary model : {router.primary_model}")
        print(f"  Available     : {', '.join(router.available_models) or 'none'}")

        if router.primary_model in PREVIEW_MODELS:
            print(f"  ⚠️  Primary is PREVIEW — consider switching to a stable model")

        return ok

    except Exception as exc:
        import traceback
        print(f"  ❌ ModelRouter test crashed: {exc}")
        traceback.print_exc()
        return False


# ── Test 2: Gemini models ─────────────────────────────────────────────────────

def test_gemini_models() -> bool:
    print("\n" + "=" * 70)
    print("TEST 2: Google Gemini — stable model API calls")
    print("=" * 70)

    try:
        import google.generativeai as genai
        from config import config

        if not config.GEMINI_API_KEY:
            print("  ⚠️  GEMINI_API_KEY not set — skipping Gemini tests")
            return True

        genai.configure(api_key=config.GEMINI_API_KEY)

        stable_models = [
            "gemini-2.5-flash",
            "gemini-2.5-pro",
            "gemini-2.0-flash",
        ]

        all_ok = True
        for name in stable_models:
            try:
                print(f"\n  Testing {name}…")
                model = genai.GenerativeModel(name)
                resp  = model.generate_content("Reply with one word: OK")
                reply = resp.text.strip()
                print(f"  ✅ {name} → '{reply}'")
            except Exception as exc:
                print(f"  ❌ {name} FAILED: {exc}")
                all_ok = False

        return all_ok

    except Exception as exc:
        print(f"  ❌ Gemini test crashed: {exc}")
        return False


# ── Test 3: Gemini preview models ─────────────────────────────────────────────

def test_gemini_preview_models() -> bool:
    print("\n" + "=" * 70)
    print("TEST 3: Google Gemini — PREVIEW models (failures are non-fatal)")
    print("=" * 70)

    try:
        import google.generativeai as genai
        from config import config

        if not config.GEMINI_API_KEY:
            print("  ⚠️  GEMINI_API_KEY not set — skipping preview tests")
            return True

        genai.configure(api_key=config.GEMINI_API_KEY)

        preview_models = [
            "gemini-3.1-pro-preview",
            "gemini-3-flash-preview",
            "gemini-3-pro-preview",
        ]

        for name in preview_models:
            try:
                print(f"\n  Testing {name}…")
                model = genai.GenerativeModel(name)
                resp  = model.generate_content("Reply with one word: OK")
                print(f"  ✅ {name} → '{resp.text.strip()}'")
            except Exception as exc:
                # Preview failures are expected and non-fatal
                print(f"  ⚠️  {name} not available: {exc}")

        print("\n  (Preview failures are non-fatal — stable models are the fallback)")
        return True  # always pass — preview instability is expected

    except Exception as exc:
        print(f"  ❌ Preview test crashed: {exc}")
        return False


# ── Test 4: Claude models ─────────────────────────────────────────────────────

def test_claude_models() -> bool:
    print("\n" + "=" * 70)
    print("TEST 4: Anthropic Claude — stable model API calls")
    print("=" * 70)

    try:
        from anthropic import Anthropic
        from config import config

        if not config.ANTHROPIC_API_KEY:
            print("  ⚠️  ANTHROPIC_API_KEY not set — skipping Claude tests")
            return True

        client = Anthropic(api_key=config.ANTHROPIC_API_KEY)

        claude_models = [
            "claude-sonnet-4-6",
            "claude-haiku-4-5",
        ]

        all_ok = True
        for name in claude_models:
            try:
                print(f"\n  Testing {name}…")
                resp  = client.messages.create(
                    model=name,
                    max_tokens=10,
                    messages=[{"role": "user", "content": "Reply with one word: OK"}],
                )
                reply = resp.content[0].text.strip()
                print(f"  ✅ {name} → '{reply}'")
            except Exception as exc:
                print(f"  ❌ {name} FAILED: {exc}")
                all_ok = False

        return all_ok

    except Exception as exc:
        print(f"  ❌ Claude test crashed: {exc}")
        return False


# ── Test 5: VisionTool init ───────────────────────────────────────────────────

def test_vision_tool_init() -> bool:
    print("\n" + "=" * 70)
    print("TEST 5: VisionTool — multi-client initialisation")
    print("=" * 70)

    try:
        from tools.vision_tool import VisionTool
        vt = VisionTool()
        print("  ✅ VisionTool initialised successfully")
        return True
    except Exception as exc:
        print(f"  ❌ VisionTool init failed: {exc}")
        return False


# ── Main ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 70)
    print("  WEBSPECTOR MODEL VALIDATION")
    print("=" * 70)

    results = [
        ("ModelRouter constants",   test_model_router()),
        ("Gemini stable models",    test_gemini_models()),
        ("Gemini preview models",   test_gemini_preview_models()),   # non-fatal
        ("Claude stable models",    test_claude_models()),
        ("VisionTool init",         test_vision_tool_init()),
    ]

    print("\n" + "=" * 70)
    print("  SUMMARY")
    print("=" * 70)

    passed = failed = 0
    for name, ok in results:
        icon = "✅" if ok else "❌"
        print(f"  {icon} {name}")
        if ok:
            passed += 1
        else:
            failed += 1

    print()
    if failed == 0:
        print("  ✅ ALL TESTS PASSED")
        sys.exit(0)
    else:
        print(f"  ❌ {failed} TEST(S) FAILED — check output above")
        sys.exit(1)
