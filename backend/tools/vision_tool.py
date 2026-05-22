"""
WebSpector Vision Tool — Multi-Model (Phase 2.5 Ultimate)
===========================================================
Supports Google Gemini (3.1-pro, 3-flash, 2.5-pro, 2.5-flash),
Anthropic Claude (opus-4-6, sonnet-4-6), and legacy OpenAI GPT-4o.

Two-stage agentic pipeline
--------------------------
Stage 1 — understand_page_context():
    TRUE agentic reasoning — no fixed category list.
    AI observes → reasons → identifies critical elements → designs tests.

Stage 2 — detect_visual_bugs():
    Context-aware bug detection driven by Stage 1 output.
    Dynamically tailored prompt per page type and user goal.

Model dispatch
--------------
All calls route through _call_with_fallback() which tries:
  primary model → validate result → fallback chain (if enabled).

Every step emits clear ✅ / ❌ log lines for easy debugging.
"""

from __future__ import annotations

import base64
import json
import os
import re
import time
from pathlib import Path
from typing import Literal, Optional

import PIL.Image

import google.generativeai as genai
from google.generativeai.types import HarmCategory, HarmBlockThreshold

from anthropic import Anthropic
from openai import OpenAI

from config import config
from tools.model_router import router


class VisionTool:
    """
    Multi-model vision analysis with intelligent routing and fallback.

    Initialises all available clients on startup (Gemini, Claude, OpenAI).
    At least one client must successfully initialise for the tool to be usable.
    """

    def __init__(self, provider: str = None) -> None:
        print("\n[VisionTool] Initialising Multi-Model Vision System…")
        self.active_provider = provider or config.ACTIVE_AI_PROVIDER
        print(f"[VisionTool] Active provider: {self.active_provider.upper()}")
        print(f"[VisionTool] Primary model : {config.VISION_MODEL}")

        self.gemini_client:     Optional[genai.GenerativeModel] = None  # set by _init_gemini
        self.anthropic_client:  Optional[Anthropic] = None
        self.openai_client:     Optional[OpenAI]    = None
        self._gemini_configured:    bool = False
        self._anthropic_configured: bool = False
        self._openai_configured:    bool = False

        if config.GEMINI_API_KEY:
            self._init_gemini()

        if config.ANTHROPIC_API_KEY:
            self._init_anthropic()

        if config.OPENAI_API_KEY:
            self._init_openai()

        if not (self._gemini_configured or self._anthropic_configured or self._openai_configured):
            raise ValueError(
                "No vision models available. "
                "Set at least one of GEMINI_API_KEY / ANTHROPIC_API_KEY / OPENAI_API_KEY in .env"
            )

        print("[VisionTool] ✅ Multi-model vision system ready.\n")

    # ------------------------------------------------------------------
    # Client initialisation
    # ------------------------------------------------------------------

    def _init_gemini(self) -> None:
        try:
            print("[VisionTool] 🔄 Configuring Google Gemini…")
            genai.configure(api_key=config.GEMINI_API_KEY)
            # Removed the synchronous test ping to save quota
            print("[VisionTool] ✅ Gemini configured (ready for lazy init).")
            self._gemini_configured = True

        except Exception as exc:
            print(f"[VisionTool] ❌ Gemini init failed: {exc}")
            print("[VisionTool]    Check GEMINI_API_KEY — free key at aistudio.google.com")
            self._gemini_configured = False

    def _init_anthropic(self) -> None:
        try:
            print("[VisionTool] 🔄 Configuring Anthropic Claude…")
            self.anthropic_client = Anthropic(api_key=config.ANTHROPIC_API_KEY)
            # Removed the synchronous test ping to save quota
            print("[VisionTool] ✅ Claude configured (ready for lazy init).")
            self._anthropic_configured = True

        except Exception as exc:
            print(f"[VisionTool] ❌ Claude init failed: {exc}")
            self.anthropic_client = None
            self._anthropic_configured = False

    def _init_openai(self) -> None:
        try:
            print("[VisionTool] 🔄 Configuring OpenAI (legacy)…")
            self.openai_client = OpenAI(api_key=config.OPENAI_API_KEY)
            # Removed the synchronous test ping to save quota
            print("[VisionTool] ✅ OpenAI configured (ready for lazy init).")
            self._openai_configured = True

        except Exception as exc:
            print(f"[VisionTool] ⚠️  OpenAI init failed (not critical): {exc}")
            self.openai_client = None
            self._openai_configured = False

    # ------------------------------------------------------------------
    # Stage 1: True agentic page understanding
    # ------------------------------------------------------------------

    def understand_page_context(
        self,
        screenshot_path: str,
        dom_data: dict,
        viewport: str,
        url: str,
        use_case: Literal["testing", "demo", "production"] = "testing",
    ) -> dict:
        """
        Stage 1: Open-ended page understanding — NO fixed category list.

        The model observes the screenshot and reasons from first principles
        to identify the page type, user goal, critical elements, and a
        custom test strategy for this specific page.

        Args:
            screenshot_path: Path to the PNG screenshot.
            dom_data:        dict with keys: forms, buttons, links, images.
            viewport:        "mobile" | "tablet" | "desktop"
            url:             Page URL for context.
            use_case:        Affects model selection (demo → best model).

        Returns:
            dict: Rich page profile (see new schema below).
        """
        print(f"\n{'='*70}")
        print(f"[VisionTool] STAGE 1: AGENTIC PAGE UNDERSTANDING")
        print(f"[VisionTool] URL:       {url}")
        print(f"[VisionTool] Viewport:  {viewport}")
        print(f"{'='*70}")

        # Verify screenshot
        if not os.path.exists(screenshot_path):
            print(f"[VisionTool] ❌ Screenshot missing: {screenshot_path}")
            return self._get_safe_default("screenshot_missing", "understand_page")

        file_size = os.path.getsize(screenshot_path)
        print(f"[VisionTool] ✅ Screenshot found: {file_size:,} bytes")

        # Estimate complexity for model routing
        n_forms   = len(dom_data.get("forms", []))
        n_buttons = len(dom_data.get("buttons", []))
        complexity = "complex" if (n_forms >= 2 or n_buttons > 10) else \
                     "medium"  if (n_forms == 1 or n_buttons > 3)  else "simple"

        model_id = router.select_model(
            task_type="understand", complexity=complexity, use_case=use_case, provider=self.active_provider
        )
        print(f"[VisionTool] Model: {model_id}  |  Complexity: {complexity}")

        prompt = self._build_agentic_understanding_prompt(dom_data, viewport, url)
        print(f"[VisionTool] Prompt: {len(prompt):,} chars")

        result = self._call_with_fallback(
            model_id=model_id,
            prompt=prompt,
            screenshot_path=screenshot_path,
            task="understand_page",
        )

        # Stamp metadata
        result["_url"]      = url
        result["_viewport"] = viewport

        conf  = result.get("confidence_in_pattern", 0)
        ptype = result.get("page_pattern", "unknown")
        print(f"\n[VisionTool] ✅ STAGE 1 COMPLETE — pattern: {ptype} (confidence: {conf}%)")
        print(f"[VisionTool]    Goal: {result.get('user_goal', '')[:80]}\n")
        return result

    def _build_agentic_understanding_prompt(
        self, dom_data: dict, viewport: str, url: str
    ) -> str:
        """Build the open-ended (no fixed category) Stage 1 prompt."""

        dom_stats = {
            "forms":   len(dom_data.get("forms", [])),
            "buttons": len(dom_data.get("buttons", [])),
            "links":   len(dom_data.get("links", [])),
            "images":  len(dom_data.get("images", [])),
        }
        btn_texts  = [b.get("text", "")[:30] for b in dom_data.get("buttons", [])[:5]]
        link_texts = [l.get("text", "")[:30] for l in dom_data.get("links",   [])[:5]]

        return f"""You are a SENIOR QA ENGINEER performing a thorough analysis of a webpage.

CRITICAL INSTRUCTION: DO NOT fit this page into predefined categories!
Observe and reason like a human QA tester would — from first principles.

═══════════════════════════════════════════════════════════

CONTEXT:
URL:         {url}
Viewport:    {viewport}
Forms:       {dom_stats['forms']}
Buttons:     {dom_stats['buttons']}
Links:       {dom_stats['links']}
Images:      {dom_stats['images']}
Button text samples: {btn_texts}
Link text samples:   {link_texts}

═══════════════════════════════════════════════════════════

YOUR TASK — THINK STEP BY STEP:

PHASE 1 — OBSERVE: What do you actually see?
  Describe prominent text, layout, visual hierarchy, interactive elements.

PHASE 2 — REASON: Why would a user visit this page?
  What is their primary goal? What would break their workflow?

PHASE 3 — IDENTIFY CRITICAL ELEMENTS:
  Which elements are essential to completing that goal?

PHASE 4 — DESIGN TESTS:
  What tests are specific to THIS page, not generic ones?

PHASE 5 — PATTERN (optional):
  If this matches a well-known pattern, name it. Otherwise say "unique".
  Common patterns (don't force-fit): login_page, signup_page,
  ecommerce_product, ecommerce_listing, ecommerce_checkout, blog_article,
  blog_listing, saas_landing, saas_dashboard, contact_form, about_page,
  documentation, search_results, error_page.

═══════════════════════════════════════════════════════════

Return ONLY this JSON (no markdown, no extra text):

{{
  "natural_observation": "<2-3 sentence description of what you see>",
  "user_goal": "<ONE sentence: primary thing user is trying to accomplish>",
  "page_pattern": "<pattern name OR 'unique' OR 'hybrid:<explanation>'>",
  "confidence_in_pattern": <integer 0-100>,
  "critical_elements": [
    {{
      "element_description": "<plain English name>",
      "why_critical": "<reason>",
      "failure_impact": "<what breaks if this doesn't work>",
      "test_priority": "critical | high | medium"
    }}
  ],
  "unique_characteristics": ["<unusual feature 1>", "<unusual feature 2>"],
  "recommended_tests": [
    "<specific test 1 for THIS page>",
    "<specific test 2>",
    "<specific test 3>",
    "<specific test 4>",
    "<specific test 5>"
  ],
  "business_context": {{
    "likely_business_goal": "<business outcome this page drives>",
    "conversion_critical": true | false,
    "user_journey_stage": "discovery | consideration | decision | action | support"
  }},
  "accessibility_concerns_observed": [
    "<specific concern from this screenshot>",
    "<another concern>"
  ],
  "viewport_specific_notes": "<{viewport} viewport impact on usability>"
}}
"""

    # ------------------------------------------------------------------
    # Stage 2: Context-aware bug detection
    # ------------------------------------------------------------------

    def detect_visual_bugs(
        self,
        screenshot_path: str,
        page_context: dict,
        viewport: str,
        expected_elements: Optional[list] = None,
        use_case: Literal["testing", "demo", "production"] = "testing",
    ) -> list[dict]:
        """
        Stage 2: Context-aware visual bug detection with agentic reasoning.

        Uses page understanding from Stage 1 to detect bugs intelligently.

        Args:
            screenshot_path: Path to screenshot.
            page_context:    Output from understand_page_context().
            viewport:        mobile | tablet | desktop.
            expected_elements: Optional list of elements to verify.
            use_case:        testing | demo | production.

        Returns:
            List of detected bugs with confidence scores and fix suggestions.
        """
        print(f"\n{'='*70}")
        print(f"[VisionTool] STAGE 2: CONTEXT-AWARE BUG DETECTION")
        print(f"[VisionTool] Viewport: {viewport}")
        print(f"{'='*70}")

        if not os.path.exists(screenshot_path):
            print(f"[VisionTool] ❌ Screenshot missing for bug detection: {screenshot_path}")
            return []

        # Extract context from Stage 1
        user_goal        = page_context.get("user_goal", "Unknown")
        page_pattern     = page_context.get("page_pattern", "unknown")
        critical_elements = page_context.get("critical_elements", [])

        print(f"[VisionTool] User goal    : {user_goal}")
        print(f"[VisionTool] Page pattern : {page_pattern}")
        print(f"[VisionTool] Critical els : {len(critical_elements)}")

        # Determine complexity for model routing
        complexity = self._estimate_bug_detection_complexity(
            len(critical_elements), page_pattern
        )

        model_id = router.select_model(
            task_type="detect_bugs", complexity=complexity, use_case=use_case, provider=self.active_provider
        )
        print(f"[VisionTool] Model: {model_id}  |  Complexity: {complexity}")

        prompt = self._build_bug_detection_prompt(
            page_context=page_context,
            viewport=viewport,
            expected_elements=expected_elements,
        )

        try:
            t0     = time.time()
            result = self._call_with_fallback(
                model_id=model_id,
                prompt=prompt,
                screenshot_path=screenshot_path,
                task="detect_bugs",
            )
            elapsed = time.time() - t0

            # Unwrap bugs list from result dict
            bugs: list = result.get("bugs", []) if isinstance(result, dict) else []
            if isinstance(result, list):
                bugs = result  # model returned bare array

            # Filter by confidence threshold
            filtered = [b for b in bugs if b.get("confidence", 0) >= 70]

            print(
                f"[VisionTool] Bug detection done ({elapsed:.2f}s) — "
                f"{len(bugs)} found, {len(filtered)} ≥70% confidence"
            )

            # Stamp metadata onto each bug
            for bug in filtered:
                bug["viewport"]            = viewport
                bug["detection_model"]     = model_id
                bug["page_context_used"]   = {
                    "user_goal":    user_goal,
                    "page_pattern": page_pattern,
                }

            return filtered

        except Exception as exc:
            print(f"[VisionTool] Bug detection error [{viewport}]: {exc}")
            return []

    def _estimate_bug_detection_complexity(
        self,
        critical_element_count: int,
        page_pattern: str,
    ) -> Literal["simple", "medium", "complex"]:
        """Estimate complexity for bug detection model routing."""
        complex_patterns = [
            "ecommerce_checkout", "saas_dashboard",
            "data_visualization", "interactive_tool",
        ]
        if page_pattern in complex_patterns or critical_element_count > 5:
            return "complex"
        if critical_element_count > 2:
            return "medium"
        return "simple"

    def _build_bug_detection_prompt(
        self,
        page_context: dict,
        viewport: str,
        expected_elements: Optional[list] = None,
    ) -> str:
        """Build context-aware bug detection prompt from Stage 1 page_context."""

        user_goal         = page_context.get("user_goal", "Unknown")
        page_pattern      = page_context.get("page_pattern", "unknown")
        critical_elements = page_context.get("critical_elements", [])
        business_context  = page_context.get("business_context", {})
        recommended_tests = page_context.get("recommended_tests", [])

        # Format critical elements block
        if critical_elements:
            crit_desc = "\n".join(
                f"- {el.get('element_description', 'Unknown')}: "
                f"{el.get('why_critical', 'Critical for user goal')}"
                for el in critical_elements[:5]
            )
        else:
            crit_desc = "No specific critical elements identified"

        # Recommended tests from Stage 1
        tests_block = "\n".join(
            f"- {t}" for t in recommended_tests[:5]
        ) or "- General visual inspection"

        # Viewport-specific guidance
        if viewport == "mobile":
            vp_note = "Mobile: Touch targets 44px minimum, no horizontal scroll, readable text (14px+)"
        elif viewport == "tablet":
            vp_note = "Tablet: Efficient use of space, proper grid layout, readable at arm's length"
        else:
            vp_note = "Desktop: Proper use of wide screen, no excessive whitespace, readable at distance"

        return f"""You are a SENIOR QA ENGINEER performing visual bug detection on a webpage.

CRITICAL CONTEXT FROM STAGE 1 ANALYSIS:

User Goal: {user_goal}
Page Type: {page_pattern}
Viewport: {viewport}
Business Critical: {business_context.get('conversion_critical', False)}

CRITICAL ELEMENTS IDENTIFIED:
{crit_desc}

RECOMMENDED TESTS FROM STAGE 1:
{tests_block}

═══════════════════════════════════════════════════════════════

YOUR TASK: Detect visual and functional bugs in this screenshot.

IMPORTANT: Focus on issues that would PREVENT the user from achieving their goal:
"{user_goal}"

DETECTION PRIORITIES:

1. CRITICAL BUGS (blocks user goal):
   - Elements from "CRITICAL ELEMENTS" list that are broken/missing
   - UI issues that prevent core interactions
   - Layout problems that hide essential content
   - Accessibility issues that make page unusable

2. MAJOR BUGS (degrades experience):
   - Visual inconsistencies that confuse users
   - Responsive design issues specific to {viewport}
   - Navigation problems

3. MINOR BUGS (cosmetic issues):
   - Styling inconsistencies, alignment, contrast

VIEWPORT-SPECIFIC CHECKS:
{vp_note}

DO NOT REPORT:
✗ Content below fold  ✗ Cookie banners  ✗ Hero images filling viewport
✗ Hamburger menus on mobile  ✗ Carousels showing 1 item on mobile

═══════════════════════════════════════════════════════════════

Return ONLY this JSON (no markdown, no extra text):
{{
  "bugs": [
    {{
      "title": "<Short specific title, max 60 chars>",
      "description": "<Detailed description of what is wrong>",
      "severity": "critical | major | minor",
      "confidence": <0-100 integer>,
      "affected_user_goal": "<How this prevents the user goal>",
      "business_impact": "<Business consequence>",
      "visual_evidence": "<What you see in the screenshot>",
      "location": "<top | middle | bottom | left | right>",
      "technical_details": {{
        "css_selector_guess": "<Best-guess CSS selector>",
        "estimated_coordinates": {{"x": 0, "y": 0, "width": 0, "height": 0}},
        "affected_element_type": "button | text | image | form | layout | other",
        "viewport_specific": true
      }},
      "reproduction_steps": ["<Step 1>", "<Step 2>"],
      "suggested_fix": "<Specific fix with CSS/HTML if possible>",
      "estimated_fix_time": "5min | 30min | 2hr | 1day",
      "accessibility_impact": "<WCAG issues if any>"
    }}
  ],
  "summary": {{
    "total_bugs": <int>,
    "critical_count": <int>,
    "major_count": <int>,
    "minor_count": <int>,
    "viewport_specific_count": <int>,
    "avg_confidence": <float>
  }},
  "viewport_notes": "<Observations specific to {viewport} rendering>"
}}

Only include bugs with confidence ≥ 70. Use empty bugs array if none found.
"""
        """
        Stage 2: Context-aware bug detection.

        Builds a dynamically tailored prompt from the Stage 1 page_context
        (supports both the new schema and the old Phase 2 schema for compat).
        Only returns bugs with confidence ≥ 70.

        Args:
            screenshot_path: PNG screenshot path.
            viewport_type:   "mobile" | "tablet" | "desktop".
            page_type:       Fallback classification when page_context absent.
            page_context:    Stage 1 output (new or old schema).
            expected_elements: Optional override element list.
            use_case:        Affects model selection.

        Returns:
            list[dict]: Filtered, enriched bugs.
        """
        if not os.path.exists(screenshot_path):
            print(f"[VisionTool] ❌ Screenshot missing for bug detection: {screenshot_path}")
            return []

        # ── Normalise context (handle both new and old schema) ────────
        if page_context:
            # New Phase 2.5 schema
            if "user_goal" in page_context:
                user_goal   = page_context.get("user_goal", "use the page")
                page_cat    = page_context.get("page_pattern", "other")
                is_revenue  = page_context.get("business_context", {}).get("conversion_critical", False)
                is_conv     = is_revenue
                user_stage  = page_context.get("business_context", {}).get("user_journey_stage", "")
                crit_els    = self._format_critical_elements_new(
                    page_context.get("critical_elements", [])
                )
                exp_beh     = "\n".join(
                    f"  • {r}" for r in page_context.get("recommended_tests", [])[:3]
                )
            # Old Phase 2 schema
            else:
                user_goal   = page_context.get("primary_user_goal", "use the page")
                page_cat    = page_context.get("page_category", page_type)
                biz         = page_context.get("business_context", {})
                is_revenue  = biz.get("is_revenue_generating", False)
                is_conv     = biz.get("conversion_critical", False)
                user_stage  = biz.get("user_journey_stage", "")
                crit_els    = self._format_critical_elements_old(
                    page_context.get("critical_elements", [])
                )
                exp_beh     = "\n".join(
                    f"  • {b}" for b in page_context.get("expected_behaviors", [])
                )
        else:
            user_goal  = "use this page effectively"
            page_cat   = page_type
            is_revenue = is_conv = False
            user_stage = crit_els = exp_beh = ""

        print(
            f"[VisionTool] Stage 2 — bug detection [{viewport_type}] "
            f"[{page_cat}] (goal: {user_goal[:50]}…)"
        )

        model_id = router.select_model(
            task_type="detect_bugs", complexity="medium", use_case=use_case, provider=self.active_provider
        )

        checklist      = self._get_detailed_checklist(page_cat, viewport_type)
        bug_categories = self._get_bug_categories_for_page_type(page_cat)

        prompt = f"""You are a SENIOR QA ENGINEER performing visual bug detection on a {viewport_type} screenshot.

PAGE CONTEXT:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Page type:  {page_cat}
User goal:  {user_goal}
Viewport:   {viewport_type.upper()}

CRITICAL ELEMENTS:
{crit_els if crit_els else "  (no elements identified — general scan)"}

BUSINESS IMPACT:
  Revenue:    {"HIGH" if is_revenue else "LOW"}
  Conversion: {"YES" if is_conv else "NO"}
  Stage:      {user_stage or "unknown"}

EXPECTED BEHAVIOURS:
{exp_beh if exp_beh else "  (generic scan)"}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

MISSION: Find bugs that specifically interfere with: "{user_goal}"

PAGE-SPECIFIC CHECKLIST:
{checklist}

BUG CATEGORIES:
{bug_categories}

SEVERITY:
  critical : Completely blocks "{user_goal}"
  major    : Significantly degrades experience
  minor    : Cosmetic — does not block core flow

DO NOT REPORT:
✗ Content below fold  ✗ Cookie banners  ✗ Hero images filling viewport
✗ Hamburger menus on mobile  ✗ Carousels showing 1 item on mobile

Return ONLY a JSON array (no markdown, no prose). Each bug must include ALL fields:
[
  {{
    "severity": "critical | major | minor",
    "type": "<bug category>",
    "description": "<precise description>",
    "location": "<exact location on page>",
    "viewport": "{viewport_type}",
    "technical_details": {{
      "css_selector_guess": "<best-guess selector, e.g. button.add-to-cart>",
      "estimated_coordinates": {{"x": 0, "y": 0, "width": 0, "height": 0}},
      "affected_element_type": "button | link | image | text | form | container | nav | other"
    }},
    "user_impact": "<how this affects someone trying to {user_goal}>",
    "business_impact": "<revenue / conversion / retention effect>",
    "confidence": <integer 0-100>,
    "suggested_fix": "<specific CSS or HTML fix>",
    "estimated_fix_time": "5min | 30min | 1-2hr | 3-4hr"
  }}
]

Only include bugs with confidence ≥ 70. Return [] if no bugs found.
"""

        raw = ""
        try:
            t0       = time.time()
            response = self._call_model(model_id, prompt, screenshot_path, "detect_bugs")
            elapsed  = time.time() - t0

            # _call_model returns a dict/list — for bug detection we expect list
            if isinstance(response, dict):
                # model may have wrapped array in a key
                for key in ("bugs", "issues", "results"):
                    if key in response and isinstance(response[key], list):
                        response = response[key]
                        break
                else:
                    response = []

            if not isinstance(response, list):
                response = []

            high_conf = [b for b in response if b.get("confidence", 0) >= 70]
            for b in high_conf:
                b.setdefault("viewport", viewport_type)

            print(
                f"[VisionTool] Bug detection complete ({elapsed:.2f}s) — "
                f"{len(response)} found, {len(high_conf)} above threshold"
            )
            return high_conf

        except Exception as exc:
            print(f"[VisionTool] Bug detection error [{viewport_type}]: {exc}")
            return []

    # ------------------------------------------------------------------
    # Stage 1.5: Responsiveness Checks (Change 5)
    # ------------------------------------------------------------------
    
    def check_responsiveness(self, screenshots: dict) -> dict:
        """
        Analyzes tablet and mobile screenshots for responsiveness bugs.
        """
        result = {
            "tablet": {"issues": [], "is_responsive": None},
            "mobile": {"issues": [], "is_responsive": None}
        }
        
        tablet_path = screenshots.get("tablet")
        mobile_path = screenshots.get("mobile")
        
        if not tablet_path or not os.path.exists(tablet_path):
            print("[VisionTool] Tablet screenshot missing for responsiveness check.")
            return result
        if not mobile_path or not os.path.exists(mobile_path):
            print("[VisionTool] Mobile screenshot missing for responsiveness check.")
            return result
            
        model_id = router.select_model(task_type="detect_bugs", complexity="medium", use_case="testing", provider=self.active_provider)
        
        tablet_prompt = """You are a QA engineer examining a website at tablet viewport (768px wide). Analyze this screenshot and identify any responsiveness issues. Look for: content or elements that overflow beyond the screen edge, text that is too small to read comfortably on a tablet, elements that overlap or collide, navigation menus that appear broken or collapsed incorrectly, images that are distorted or improperly sized, horizontal scrollbars that should not be present, buttons or links that are too small to tap easily, and any layout that looks clearly wrong for this screen size. Be specific about what element looks broken and why.

CRITICAL RULE for is_responsive field:
Set is_responsive: FALSE only when the layout is 
FUNCTIONALLY BROKEN — meaning:
  - Content overflows screen edge making it unreadable
  - Navigation links are truncated/hidden making them
    untappable or unusable
  - Form fields are too narrow to type in
  - Primary content is inaccessible or overlapping
  - Critical buttons are cut off or unreachable

Set is_responsive: TRUE (with issues noted) when:
  - Images are smaller than ideal but still visible
  - Spacing is suboptimal but content is readable
  - Layout looks less polished but is still usable
  - Minor aesthetic improvements are possible

A page that LOOKS slightly off but WORKS correctly
on a viewport = is_responsive: true with warnings.

Return your findings as a JSON object with two keys: "is_responsive" (boolean) and "issues" (list). Each issue should have keys: {"issue_description": "...", "severity": "major|minor", "confidence": 85}."""

        mobile_prompt = """You are a QA engineer examining a website at mobile viewport (375px wide). Analyze this screenshot and identify any responsiveness issues. Look for: content or elements that overflow beyond the screen edge, text that is too small to read on mobile, elements that overlap or collide with each other, navigation menus that appear broken, images that are distorted, horizontal scrollbars, buttons or tap targets smaller than 44px approximate visual size, text that requires horizontal scrolling to read, and any layout that looks clearly wrong for a phone screen. Be specific.

CRITICAL RULE for is_responsive field:
Set is_responsive: FALSE only when the layout is 
FUNCTIONALLY BROKEN — meaning:
  - Content overflows screen edge making it unreadable
  - Navigation links are truncated/hidden making them
    untappable or unusable
  - Form fields are too narrow to type in
  - Primary content is inaccessible or overlapping
  - Critical buttons are cut off or unreachable

Set is_responsive: TRUE (with issues noted) when:
  - Images are smaller than ideal but still visible
  - Spacing is suboptimal but content is readable
  - Layout looks less polished but is still usable
  - Minor aesthetic improvements are possible

A page that LOOKS slightly off but WORKS correctly
on a viewport = is_responsive: true with warnings.

Return your findings as a JSON object with two keys: "is_responsive" (boolean) and "issues" (list). Each issue should have keys: {"issue_description": "...", "severity": "major|minor", "confidence": 85}."""
        
        try:
            tablet_res = self._call_model(model_id, tablet_prompt, tablet_path, "detect_bugs")
            mobile_res = self._call_model(model_id, mobile_prompt, mobile_path, "detect_bugs")
            
            if isinstance(tablet_res, dict):
                result["tablet"]["issues"] = tablet_res.get("issues", [])
                result["tablet"]["is_responsive"] = tablet_res.get("is_responsive", len(result["tablet"]["issues"]) == 0)
            elif isinstance(tablet_res, list):
                result["tablet"]["issues"] = tablet_res
                result["tablet"]["is_responsive"] = len(tablet_res) == 0
                
            if isinstance(mobile_res, dict):
                result["mobile"]["issues"] = mobile_res.get("issues", [])
                result["mobile"]["is_responsive"] = mobile_res.get("is_responsive", len(result["mobile"]["issues"]) == 0)
            elif isinstance(mobile_res, list):
                result["mobile"]["issues"] = mobile_res
                result["mobile"]["is_responsive"] = len(mobile_res) == 0
            
        except Exception as e:
            print(f"[VisionTool] Responsiveness vision call failed due to quota or other error: {e}")
            return {"skipped": True, "reason": "quota_exceeded", "error": str(e)}
            
        return result


    # ------------------------------------------------------------------
    # Model dispatch
    # ------------------------------------------------------------------

    def _call_with_fallback(
        self,
        model_id: str,
        prompt: str,
        screenshot_path: str,
        task: str,
    ) -> dict:
        """Try primary model then fallback chain. Always returns a dict."""

        # Primary attempt
        try:
            result = self._call_model(model_id, prompt, screenshot_path, task)
            if self._is_valid_result(result, task):
                return result
            print(f"[VisionTool] ⚠️  {model_id} returned invalid structure — trying fallback")
        except Exception as exc:
            exc_str = str(exc)
            print(f"[VisionTool] ❌ {model_id} failed: {exc}")
            if not config.ENABLE_FALLBACK:
                if "429" in exc_str or "Quota" in exc_str or "ResourceExhausted" in str(type(exc).__name__):
                    print(f"[VisionTool] ❌ FATAL QUOTA ERROR. Terminating test immediately.")
                    raise RuntimeError("AI Quota Limit Reached")
                return self._get_safe_default(exc_str, task)

        # Fallback chain
        quota_hit = False
        for fb in router.get_fallback_models(model_id, provider=self.active_provider):
            print(f"[VisionTool] 🔄 Fallback: {fb}")
            try:
                result = self._call_model(fb, prompt, screenshot_path, task)
                if self._is_valid_result(result, task):
                    print(f"[VisionTool] ✅ Fallback succeeded with {fb}")
                    return result
            except Exception as exc:
                exc_str = str(exc)
                if "429" in exc_str or "Quota" in exc_str or "ResourceExhausted" in str(type(exc).__name__):
                    quota_hit = True
                print(f"[VisionTool] ❌ Fallback {fb} failed: {exc}")

        if quota_hit:
            print(f"[VisionTool] ❌ FATAL QUOTA ERROR during fallback. Terminating test immediately.")
            raise RuntimeError("AI Quota Limit Reached")

        print("[VisionTool] ❌ All models failed — returning safe default")
        return self._get_safe_default("all_models_failed", task)

    def _call_model(
        self,
        model_id: str,
        prompt: str,
        screenshot_path: str,
        task: str,
    ) -> dict | list:
        """Dispatch to the correct vendor implementation."""
        print(f"[VisionTool] 🔄 Calling {model_id}…")
        t0 = time.time()

        if model_id.startswith("gemini"):
            result = self._call_gemini(model_id, prompt, screenshot_path)
        elif model_id.startswith("claude"):
            result = self._call_claude(model_id, prompt, screenshot_path)
        elif model_id == "gpt-4o":
            result = self._call_openai(prompt, screenshot_path)
        else:
            raise ValueError(f"Unknown model ID: {model_id}")

        print(f"[VisionTool] ✅ {model_id} responded in {time.time() - t0:.2f}s")
        return result

    # ------------------------------------------------------------------
    # Vendor implementations
    # ------------------------------------------------------------------

    def _call_gemini(self, model_id: str, prompt: str, screenshot_path: str) -> dict | list:
        if not self._gemini_configured:
            raise ValueError("Gemini not initialised — check GEMINI_API_KEY")

        # Validate model belongs to Gemini family
        if not model_id.startswith("gemini"):
            raise ValueError(f"Invalid Gemini model ID: '{model_id}' (must start with 'gemini')")

        # Warn when using a preview / experimental model
        from tools.model_router import PREVIEW_MODELS
        if model_id in PREVIEW_MODELS:
            print(f"[VisionTool] ⚠️  PREVIEW model in use: {model_id}")
            print("[VisionTool]    Preview models may have different rate limits or unstable behaviour.")
        else:
            print(f"[VisionTool] ✅ Using stable Gemini model: {model_id}")

        image = PIL.Image.open(screenshot_path)
        print(f"[VisionTool] ✅ Image loaded: {image.size}")

        safety = {
            HarmCategory.HARM_CATEGORY_HATE_SPEECH:       HarmBlockThreshold.BLOCK_NONE,
            HarmCategory.HARM_CATEGORY_HARASSMENT:         HarmBlockThreshold.BLOCK_NONE,
            HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT:  HarmBlockThreshold.BLOCK_NONE,
            HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT:  HarmBlockThreshold.BLOCK_NONE,
        }

        try:
            model = genai.GenerativeModel(model_id)
        except Exception as exc:
            raise ValueError(f"Failed to create Gemini model '{model_id}': {exc}")

        from google.api_core.exceptions import ResourceExhausted

        try:
            response = model.generate_content([prompt, image], safety_settings=safety)
            text = response.text
            print(f"[VisionTool] Gemini response ({len(text)} chars): {text[:200]}…")
            return self._extract_json(text)
        except ResourceExhausted as e:
            print(f"[VisionTool] ❌ Gemini rate limit (429) reached.")
            raise RuntimeError("AI Quota Limit Reached")

    def _call_claude(self, model_id: str, prompt: str, screenshot_path: str) -> dict | list:
        if not self.anthropic_client:
            raise ValueError("Claude not initialised — check ANTHROPIC_API_KEY")

        with open(screenshot_path, "rb") as fh:
            image_data = base64.b64encode(fh.read()).decode()

        media_type = "image/png" if screenshot_path.endswith(".png") else "image/jpeg"

        messages = [{
            "role": "user",
            "content": [
                {
                    "type":   "image",
                    "source": {
                        "type":       "base64",
                        "media_type": media_type,
                        "data":       image_data,
                    },
                },
                {"type": "text", "text": prompt},
            ],
        }]

        response = self.anthropic_client.messages.create(
            model=model_id,
            max_tokens=8000,
            messages=messages,
        )

        # Concatenate text blocks (skip thinking blocks)
        text = "".join(
            block.text for block in response.content
            if hasattr(block, "text") and block.type == "text"
        )

        print(f"[VisionTool] Claude response ({len(text)} chars): {text[:200]}…")
        return self._extract_json(text)

    def _call_openai(self, prompt: str, screenshot_path: str) -> dict | list:
        if not self.openai_client:
            raise ValueError("OpenAI not initialised — check OPENAI_API_KEY")

        with open(screenshot_path, "rb") as fh:
            image_b64 = base64.b64encode(fh.read()).decode()

        response = self.openai_client.chat.completions.create(
            model="gpt-4o",
            messages=[{
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {
                        "type":      "image_url",
                        "image_url": {
                            "url":    f"data:image/png;base64,{image_b64}",
                            "detail": "high",
                        },
                    },
                ],
            }],
            max_tokens=3000,
        )

        text = response.choices[0].message.content
        print(f"[VisionTool] OpenAI response ({len(text)} chars): {text[:200]}…")
        return self._extract_json(text)

    # ------------------------------------------------------------------
    # JSON extraction
    # ------------------------------------------------------------------

    @staticmethod
    def _extract_json(text: str) -> dict | list:
        """
        Extract JSON from model response using 4 strategies (all logged).
        """
        print(f"[VisionTool] Extracting JSON from {len(text)} chars…")

        # Strategy 1: direct parse
        try:
            result = json.loads(text.strip())
            print("[VisionTool] ✅ JSON strategy 1 (direct) ok")
            return result
        except json.JSONDecodeError as e:
            print(f"[VisionTool] Strategy 1 failed: {e}")

        # Strategy 2: markdown fence
        try:
            m = re.search(r"```(?:json)?\s*([\s\S]+?)\s*```", text, re.IGNORECASE)
            if m:
                result = json.loads(m.group(1).strip())
                print("[VisionTool] ✅ JSON strategy 2 (fence) ok")
                return result
        except Exception as e:
            print(f"[VisionTool] Strategy 2 failed: {e}")

        # Strategy 3: first { … last }  OR  first [ … last ]
        for sc, ec in [("{", "}"), ("[", "]")]:
            try:
                s = text.find(sc)
                e = text.rfind(ec)
                if s != -1 and e > s:
                    result = json.loads(text[s:e + 1])
                    print(f"[VisionTool] ✅ JSON strategy 3 (brace '{sc}') ok")
                    return result
            except Exception as ex:
                print(f"[VisionTool] Strategy 3 ('{sc}') failed: {ex}")

        # Strategy 4: repair (trailing commas, JS comments)
        try:
            cleaned = re.sub(r",(\s*[}\]])", r"\1", text)
            cleaned = re.sub(r"//[^\n]*",    "",     cleaned)
            result  = json.loads(cleaned)
            print("[VisionTool] ✅ JSON strategy 4 (repair) ok")
            return result
        except Exception as e:
            print(f"[VisionTool] Strategy 4 failed: {e}")

        print(f"[VisionTool] ❌ All JSON strategies failed. Sample:\n{text[:300]}")
        raise ValueError("Could not extract JSON — all 4 strategies failed")

    # ------------------------------------------------------------------
    # Validation and defaults
    # ------------------------------------------------------------------

    @staticmethod
    def _is_valid_result(result: dict | list, task: str) -> bool:
        if task == "understand_page":
            return (
                isinstance(result, dict)
                and "user_goal" in result
                and "critical_elements" in result
            )
        if task == "detect_bugs":
            if not isinstance(result, dict) or "bugs" not in result:
                return False
            bugs = result.get("bugs", [])
            if not isinstance(bugs, list):
                return False
            if bugs:
                first = bugs[0]
                return all(k in first for k in ("title", "severity", "confidence"))
            return True  # empty bugs array is valid
        return bool(result)

    @staticmethod
    def _get_safe_default(reason: str, task: str) -> dict:
        print(f"[VisionTool] ⚠️  Safe default returned — reason: {reason}")
        if task == "understand_page":
            return {
                "natural_observation": "Unable to analyse page — API error",
                "user_goal": "Unknown",
                "page_pattern": "unknown",
                "confidence_in_pattern": 0,
                "critical_elements": [],
                "unique_characteristics": [],
                "recommended_tests": ["Manual review required"],
                "business_context": {
                    "likely_business_goal":  "Unknown",
                    "conversion_critical":   False,
                    "user_journey_stage":    "unknown",
                },
                "accessibility_concerns_observed": [],
                "viewport_specific_notes": "",
                "error": reason,
            }
        if task == "detect_bugs":
            return {
                "bugs": [],
                "summary": {
                    "total_bugs": 0, "critical_count": 0, "major_count": 0,
                    "minor_count": 0, "viewport_specific_count": 0, "avg_confidence": 0,
                },
                "viewport_notes": f"Bug detection failed: {reason}",
                "error": reason,
            }
        return {"error": reason}

    # ------------------------------------------------------------------
    # Prompt helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _format_critical_elements_new(elements: list) -> str:
        """Format Phase 2.5 critical_elements (new schema)."""
        if not elements:
            return "  None identified"
        return "\n".join(
            f"  {i+1}. {el.get('element_description','?')} "
            f"[{(el.get('test_priority') or '').upper()}] — "
            f"{el.get('why_critical','')}"
            for i, el in enumerate(elements[:5])
        )

    @staticmethod
    def _format_critical_elements_old(elements: list) -> str:
        """Format Phase 2 critical_elements (old schema)."""
        if not elements:
            return "  None identified"
        return "\n".join(
            f"  {i+1}. {el.get('element','?')} "
            f"[{(el.get('importance') or '').upper()}] — "
            f"{el.get('reason','')}"
            for i, el in enumerate(elements[:5])
        )

    def _get_detailed_checklist(self, page_category: str, viewport: str) -> str:
        checklists: dict[str, str] = {
            "ecommerce_product": f"""
1. Price prominent (≥16px), not obscured
2. "Add to Cart" / "Buy Now" visible without scrolling on {viewport}
3. Main product image loaded and sharp
4. Stock/availability status shown
5. Product name clearly visible above fold""",
            "ecommerce_listing": f"""
1. Product grid consistent on {viewport} — no overlapping cards
2. All product images loaded
3. Prices visible on every card
4. Filters/sort accessible
5. Pagination visible""",
            "ecommerce_checkout": f"""
1. All input fields visible on {viewport}
2. Labels associated with inputs
3. Order summary shown
4. "Place Order" button visible without scrolling
5. Payment fields accessible""",
            "blog_article": f"""
1. Body text contrast ≥4.5:1 (WCAG AA)
2. Article title prominent
3. Inline images loaded
4. Author/date visible
5. Text not truncated mid-sentence""",
            "login_page": f"""
1. Username/email field clearly labeled and visible
2. Password field with show/hide toggle
3. Submit button prominent on {viewport}
4. "Forgot password" link visible
5. No field obscured by overlay""",
            "signup_page": f"""
1. All required fields visible
2. Password + confirm fields present
3. Submit button visible without scrolling
4. Terms checkbox accessible
5. No horizontal scroll on {viewport}""",
            "contact_form": f"""
1. All required fields labeled (name, email, message)
2. Submit button visible
3. Form fits without horizontal scroll
4. Privacy policy link accessible""",
            "saas_landing": f"""
1. Headline readable above fold on {viewport}
2. Primary CTA above fold
3. Social proof visible
4. Pricing accessible if present
5. No key CTA buried below confusing content""",
        }
        base = checklists.get(page_category, """
1. No unintentional element overlapping
2. Text readable with good contrast
3. Buttons and links accessible
4. No horizontal scrollbar
5. Content complete (no placeholders)""")

        if viewport == "mobile":
            base += "\n\nMOBILE EXTRA: Touch targets ≥44×44px · Text ≥14px · No horizontal scroll"
        elif viewport == "tablet":
            base += "\n\nTABLET EXTRA: Layout not stretched · Sidebar collapses correctly"
        return base

    @staticmethod
    def _get_bug_categories_for_page_type(page_category: str) -> str:
        cats: dict[str, str] = {
            "ecommerce_product":  "  missing_cta · price_hidden · broken_image · poor_contrast · spacing_issue",
            "ecommerce_listing":  "  broken_image · missing_price · broken_layout · content_cutoff · spacing_issue",
            "ecommerce_checkout": "  missing_field · form_broken · broken_layout · poor_contrast",
            "blog_article":       "  text_unreadable · content_cutoff · broken_image · broken_layout",
            "login_page":         "  form_field_hidden · submit_missing · password_broken · obscured_element · missing_recovery",
            "contact_form":       "  form_field_hidden · submit_missing · broken_layout · poor_contrast",
            "saas_landing":       "  missing_cta · broken_image · text_unreadable · broken_layout",
        }
        return cats.get(page_category, "  broken_functionality · content_inaccessible · poor_usability · minor_cosmetic")

    # ------------------------------------------------------------------
    # Legacy: analyze_page_structure (backward compat shim)
    # ------------------------------------------------------------------

    def analyze_page_structure(
        self,
        screenshot_path: str,
        context: dict,
        viewport_type: str = "desktop",
    ) -> dict:
        """
        Legacy Phase 2 structure analysis. Retained for backward compatibility.
        Prefer ``understand_page_context()`` for new code.
        """
        print(f"[VisionTool] (Legacy) Analysing page structure [{viewport_type}]…")

        if not os.path.exists(screenshot_path):
            return {"error": f"Screenshot not found: {screenshot_path}"}

        model_id = router.select_model("understand", "medium", provider=self.active_provider)
        prompt = f"""Analyse this {viewport_type} webpage screenshot and return STRICT JSON:
{{
  "page_type": "<category>", "site_category": "<category>",
  "primary_purpose": "<sentence>",
  "visual_layout": {{"has_header": true, "has_navigation": true, "has_footer": true, "has_sidebar": false, "layout_type": "<type>"}},
  "visual_issues": [{{"severity": "major", "description": "<desc>", "location": "<loc>"}}],
  "recommended_tests": ["<test1>", "<test2>"]
}}
Context: title={context.get("title")}, links={context.get("links_count")}, forms={context.get("forms_count")}"""

        try:
            return self._call_with_fallback(model_id, prompt, screenshot_path, "legacy_analysis")
        except Exception as exc:
            return {"error": str(exc)}
