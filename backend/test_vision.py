"""
Standalone diagnostic test for WebSpector VisionTool.

Run from the backend/ directory:
    cd "f:\\Documents\\Last Year\\WebSpector\\backend"
    python test_vision.py

Exit codes:
    0  — all tests passed (vision analysis is working)
    1  — one or more tests failed (check output for diagnosis)
"""

import sys
import os

# Allow import from the backend directory itself
sys.path.insert(0, os.path.dirname(__file__))


def test_vision_tool() -> bool:
    print("=" * 70)
    print("  WEBSPECTOR VISION TOOL — DIAGNOSTIC TEST")
    print("=" * 70)

    # ── TEST 1: Import ────────────────────────────────────────────────
    print("\n[TEST 1] Importing VisionTool…")
    try:
        from tools.vision_tool import VisionTool
        print("✅ Import OK")
    except ImportError as exc:
        print(f"❌ Import failed: {exc}")
        return False

    # ── TEST 2: Initialisation (includes API key test) ────────────────
    print("\n[TEST 2] VisionTool.__init__ (validates API key + live ping)…")
    try:
        vision = VisionTool()
        print("✅ Initialisation OK")
    except Exception as exc:
        print(f"❌ Initialisation failed: {exc}")
        return False

    # ── TEST 3: Find a screenshot ─────────────────────────────────────
    print("\n[TEST 3] Locating screenshot for analysis…")
    screenshots_dir = os.path.join(os.path.dirname(__file__), "screenshots")

    if not os.path.isdir(screenshots_dir):
        print(f"❌ Screenshots directory not found: {screenshots_dir}")
        print("   Run at least one test job first to generate screenshots.")
        return False

    shots = [f for f in os.listdir(screenshots_dir) if f.endswith(".png")]
    if not shots:
        print(f"❌ No PNG files in {screenshots_dir}")
        print("   Run at least one test job first to generate screenshots.")
        return False

    # Prefer desktop screenshots for best analysis
    desktop_shots = [s for s in shots if "desktop" in s.lower()]
    test_shot = os.path.join(screenshots_dir, desktop_shots[0] if desktop_shots else shots[0])
    print(f"✅ Using screenshot: {test_shot}")

    # ── TEST 4: _extract_json ─────────────────────────────────────────
    print("\n[TEST 4] _extract_json() with various input formats…")
    cases = [
        ('Direct JSON',        '{"key": "value"}',         {"key": "value"}),
        ('Markdown fences',    '```json\n{"a": 1}\n```',    {"a": 1}),
        ('Trailing comma',     '{"x": 1,}',                 {"x": 1}),
        ('Surrounding prose',  'Here is the result: {"ok": true} done', {"ok": True}),
    ]
    all_passed = True
    for name, input_text, expected in cases:
        try:
            result = vision._extract_json(input_text)
            if result == expected:
                print(f"  ✅ {name}")
            else:
                print(f"  ❌ {name} — got {result}, expected {expected}")
                all_passed = False
        except Exception as exc:
            print(f"  ❌ {name} — exception: {exc}")
            all_passed = False

    if not all_passed:
        print("❌ _extract_json() has failures")
        return False
    print("✅ All _extract_json() cases passed")

    # ── TEST 5: understand_page_context ──────────────────────────────
    print("\n[TEST 5] understand_page_context() with real screenshot…")
    try:
        result = vision.understand_page_context(
            screenshot_path=test_shot,
            dom_data={
                "forms":   [{"action": "/login", "method": "POST"}],
                "buttons": [{"text": "Login"}],
                "links":   [{"href": "/signup", "text": "Sign up"}],
                "images":  [],
            },
            viewport="desktop",
            url="https://diagnostic-test.local",
        )

        print("\n[RESULT]")
        print(f"  page_category    : {result.get('page_category', 'MISSING')}")
        print(f"  confidence       : {result.get('confidence', 'MISSING')}")
        print(f"  primary_user_goal: {result.get('primary_user_goal', 'MISSING')[:80]}")
        print(f"  error (if any)   : {result.get('error', 'none')}")

        conf = result.get("confidence", 0)
        if isinstance(conf, int) and conf > 0 and "error" not in result:
            print("\n✅ TEST 5 PASSED — vision analysis is returning real data")
        else:
            print(f"\n❌ TEST 5 FAILED — confidence={conf}, error={result.get('error')}")
            return False

    except Exception as exc:
        import traceback
        print(f"\n❌ TEST 5 raised exception: {type(exc).__name__}: {exc}")
        traceback.print_exc()
        return False

    return True


if __name__ == "__main__":
    success = test_vision_tool()

    print("\n" + "=" * 70)
    if success:
        print("  ✅ ALL TESTS PASSED — VisionTool is working correctly")
        print("=" * 70)
        sys.exit(0)
    else:
        print("  ❌ TESTS FAILED — fix the errors above, then re-run")
        print("=" * 70)
        sys.exit(1)
