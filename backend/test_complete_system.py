"""
WebSpector Complete System Integration Test
===========================================
Tests the full two-stage agentic pipeline end-to-end.

Usage:
    cd backend
    python test_complete_system.py

Exit codes:
    0 — all tests passed
    1 — one or more failures
"""

from __future__ import annotations

import sys
import os

sys.path.insert(0, os.path.dirname(__file__))


def test_imports() -> bool:
    """Verify all critical modules import cleanly."""
    print("\n" + "=" * 70)
    print("TEST 1: Module imports")
    print("=" * 70)
    try:
        from agents.master_agent import WebSpectorAgent
        print("  ✅ WebSpectorAgent imported")
        from tools.vision_tool import VisionTool
        print("  ✅ VisionTool imported")
        from tools.browser_tool import BrowserTool
        print("  ✅ BrowserTool imported")
        from tools.model_router import router, STABLE_MODELS, PREVIEW_MODELS
        print(f"  ✅ ModelRouter imported  (primary={router.primary_model})")
        from config import config
        print(f"  ✅ Config loaded  (model={config.VISION_MODEL})")
        return True
    except Exception as exc:
        print(f"  ❌ Import failed: {exc}")
        import traceback; traceback.print_exc()
        return False


def test_report_structure() -> bool:
    """
    Verify _generate_report() returns all required Phase 2.5 sections
    using a mocked test_results list — no real browser/API calls needed.
    """
    print("\n" + "=" * 70)
    print("TEST 2: Report structure (_generate_report with mock data)")
    print("=" * 70)
    try:
        from agents.master_agent import WebSpectorAgent

        agent = WebSpectorAgent.__new__(WebSpectorAgent)
        # Initialise state attrs without calling __init__ (avoids Playwright)
        agent.issues_found       = []
        agent.pages_visited      = []
        agent.form_test_results  = []
        agent.page_contexts      = []

        mock_results = [
            {
                "url": "https://example.com",
                "observations": {
                    "desktop": {
                        "title": "Example Domain",
                        "status_code": 200,
                        "screenshot_path": "",
                        "observed_at": "2026-03-01T00:00:00",
                    }
                },
                "page_context": {
                    "page_pattern": "informational",
                    "confidence_in_pattern": 85,
                    "user_goal": "Read content",
                    "critical_elements": [],
                    "recommended_tests": ["Check readability"],
                    "business_context": {
                        "conversion_critical": False,
                        "user_journey_stage": "awareness",
                    },
                },
                "issues": [
                    {
                        "title": "Low contrast text",
                        "severity": "minor",
                        "confidence": 78,
                        "viewport": "desktop",
                        "estimated_fix_time": "30min",
                        "suggested_fix": "Increase contrast ratio to 4.5:1",
                        "technical_details": {"css_selector_guess": "p.content"},
                        "page_context_used": {"page_pattern": "informational"},
                    }
                ],
                "viewports_tested": ["mobile", "tablet", "desktop"],
            }
        ]

        report = agent._generate_report(mock_results)

        required = [
            "status", "dynamic_analysis", "page_intelligence",
            "issue_analysis", "developer_actionable",
            "executive_summary", "issues", "viewport_comparison",
        ]
        missing = [s for s in required if s not in report]
        if missing:
            print(f"  ❌ Missing sections: {missing}")
            return False

        print(f"  ✅ All {len(required)} required sections present")

        # Spot-check values
        assert report["status"] == "completed"
        assert report["page_intelligence"]["pages_analyzed"] == 1
        assert report["issue_analysis"]["total_issues"] == 1
        assert report["issue_analysis"]["by_severity"]["minor"] == 1
        assert report["executive_summary"]["overall_quality_score"] == 99  # -1 per minor
        assert len(report["developer_actionable"]["quick_wins"]) == 1
        print("  ✅ Spot-check values correct")

        return True

    except Exception as exc:
        print(f"  ❌ Report structure test failed: {exc}")
        import traceback; traceback.print_exc()
        return False


def test_vision_tool_init() -> bool:
    """Verify VisionTool initialises without crashing."""
    print("\n" + "=" * 70)
    print("TEST 3: VisionTool multi-client initialisation")
    print("=" * 70)
    try:
        from tools.vision_tool import VisionTool
        vt = VisionTool()
        print("  ✅ VisionTool initialised")
        print(f"  Gemini   : {'✅' if vt._gemini_configured    else '⚠️  not configured'}")
        print(f"  Anthropic: {'✅' if vt._anthropic_configured else '⚠️  not configured'}")
        print(f"  OpenAI   : {'✅' if vt._openai_configured    else '⚠️  not configured'}")

        if not (vt._gemini_configured or vt._anthropic_configured or vt._openai_configured):
            print("  ❌ No vision model available — add at least GEMINI_API_KEY to .env")
            return False

        return True
    except Exception as exc:
        print(f"  ❌ VisionTool init failed: {exc}")
        return False


def test_page_context_schema() -> bool:
    """Validate Stage 1 output schema without a real API call (mock)."""
    print("\n" + "=" * 70)
    print("TEST 4: detect_visual_bugs() signature + complexity estimator")
    print("=" * 70)
    try:
        from tools.vision_tool import VisionTool

        # Instantiate without calling __init__ clients to avoid API calls
        vt = VisionTool.__new__(VisionTool)
        vt._gemini_configured    = False
        vt._anthropic_configured = False
        vt._openai_configured    = False

        # Test complexity estimator
        assert vt._estimate_bug_detection_complexity(0, "blog_post") == "simple"
        assert vt._estimate_bug_detection_complexity(3, "blog_post") == "medium"
        assert vt._estimate_bug_detection_complexity(6, "blog_post") == "complex"
        assert vt._estimate_bug_detection_complexity(0, "ecommerce_checkout") == "complex"
        print("  ✅ _estimate_bug_detection_complexity() working")

        # Test prompt builder
        ctx = {
            "user_goal": "Purchase product",
            "page_pattern": "checkout",
            "critical_elements": [{"element_description": "Buy button", "why_critical": "CTA"}],
            "business_context": {"conversion_critical": True},
            "recommended_tests": ["Check button visibility"],
        }
        prompt = vt._build_bug_detection_prompt(page_context=ctx, viewport="mobile")
        assert "Purchase product" in prompt
        assert "checkout" in prompt
        assert "mobile" in prompt.lower()
        assert "Buy button" in prompt
        print("  ✅ _build_bug_detection_prompt() outputs correct context")

        return True

    except Exception as exc:
        print(f"  ❌ Schema test failed: {exc}")
        import traceback; traceback.print_exc()
        return False


def test_full_pipeline(url: str = "https://example.com") -> bool:
    """
    Run a real end-to-end test (requires GEMINI_API_KEY + internet access).
    Currently runs only if called explicitly via --full flag.
    """
    print("\n" + "=" * 70)
    print(f"TEST 5: Full pipeline — {url}")
    print("=" * 70)
    try:
        from agents.master_agent import WebSpectorAgent
        agent = WebSpectorAgent()
        report = agent.test_website(url=url, max_pages=1)

        assert report.get("status") == "completed", "Report status not 'completed'"
        assert "page_intelligence" in report
        assert "executive_summary" in report
        score = report["executive_summary"]["overall_quality_score"]
        print(f"  ✅ Full pipeline passed — quality score: {score}/100")
        print(f"  Recommendation: {report['executive_summary']['recommended_action']}")
        return True

    except Exception as exc:
        print(f"  ❌ Full pipeline failed: {exc}")
        import traceback; traceback.print_exc()
        return False


# ── Main ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    full = "--full" in sys.argv

    print("=" * 70)
    print("  WEBSPECTOR COMPLETE SYSTEM TEST")
    print("=" * 70)

    results = [
        ("Module imports",              test_imports()),
        ("Report structure",            test_report_structure()),
        ("VisionTool init",             test_vision_tool_init()),
        ("Schema & complexity helpers", test_page_context_schema()),
    ]

    if full:
        url = sys.argv[sys.argv.index("--full") + 1] if len(sys.argv) > sys.argv.index("--full") + 1 else "https://example.com"
        results.append(("Full pipeline", test_full_pipeline(url)))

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
        print(f"  ✅ ALL {passed} TESTS PASSED")
        sys.exit(0)
    else:
        print(f"  ❌ {failed} TEST(S) FAILED — check output above")
        sys.exit(1)
