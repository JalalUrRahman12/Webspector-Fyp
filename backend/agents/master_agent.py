"""
WebSpector Master Agent
========================
Orchestrates the entire autonomous website QA process by combining
BrowserTool (observation) and VisionTool (understanding) into a
structured pipeline.

Phase 4 — Dual-Mode System:
  fast_visual      (default) — Phase 2.5 visual pipeline, 5-10 pages in ~2 min
  agentic_complete (new)     — 4-stage AI pipeline: observe→plan→execute→analyze

Phase 2.5 features retained:
- Two-stage per-page analysis: understand_page_context() → detect_visual_bugs()
- page_contexts tracked across all pages/viewports for report enrichment
- Issues carry full technical metadata (CSS selectors, coordinates, fix suggestions)
- _enrich_issues() stamps reproduction context onto every bug
- New report sections: page_intelligence, issue_analysis, developer_actionable
"""

from datetime import datetime
from typing import Optional, Literal

from config import config
from tools.browser_tool import BrowserTool
from tools.vision_tool import VisionTool
from agents.agentic_orchestrator import AgenticOrchestrator


class WebSpectorAgent:
    """
    Autonomous QA agent that observes, understands, plans, inspects, and
    reports on a website in one coherent workflow.

    Phase 2.5 pipeline per page:

    1. **Observe**   – Playwright screenshot + DOM at each viewport
    2. **Understand** – ``understand_page_context()`` (Stage 1 GPT-4o)
    3. **Inspect**   – ``detect_visual_bugs(page_context=...)`` (Stage 2 GPT-4o)
    4. **Form test** – smart form interaction with change-detection screenshots
    5. **Report**    – enriched report with page intelligence & developer actions

    Usage::

        agent = WebSpectorAgent()
        report = agent.test_website("https://example.com")
    """

    # Viewport presets
    _VIEWPORTS = {
        "mobile":  (375, 667),
        "tablet":  (768, 1024),
        "desktop": (1920, 1080),
    }

    def __init__(self, provider: str = None) -> None:
        self.browser_tool = BrowserTool(headless=True, screenshots_dir="screenshots")
        self.vision_tool  = VisionTool(provider=provider)
        self.agentic      = AgenticOrchestrator(provider=provider)  # Phase 4: agentic_complete mode

        # Agent memory – reset on each test_website() call
        self.pages_visited: list[dict] = []
        self.tests_executed: list[dict] = []
        self.issues_found: list[dict] = []
        self.page_contexts: list[dict] = []   # Phase 2.5: rich page profiles
        self.form_test_results: list[dict] = []

    # ------------------------------------------------------------------
    # Public entry point
    # ------------------------------------------------------------------

    def test_website(
        self,
        url: str,
        mode: Literal["fast_visual", "agentic_complete"] = "fast_visual",
        max_pages: int = 5,
        max_viewports: int = 3,
        use_case: Literal["testing", "demo", "production"] = "testing",
        update_stage=None,
        job_id: int = None,
        job_service=None,
    ) -> dict:
        """
        Run a complete QA test cycle for *url*.

        Args:
            url:           Website URL to test (must include scheme).
            mode:          'fast_visual'      — Phase 2.5 multi-viewport visual scan
                           'agentic_complete' — AI-driven 4-stage functional + visual QA
            max_pages:     Maximum pages to crawl (fast_visual only).
            max_viewports: Viewports to test 1–3 (fast_visual only).
            use_case:      Model selection hint — testing | demo | production.
            update_stage:  Optional callback for reporting progress back to backend

        Returns:
            dict: Full QA report. Always returned even on partial failures.
        """
        if mode == "agentic_complete":
            print(f"\n[Agent] ═══ AGENTIC COMPLETE MODE ═══")
            print(f"[Agent] Comprehensive AI-driven QA (10–15 min)")
            print(f"[Agent] Testing: {url}\n")
            return self.agentic.test_agentic(
                url, update_stage=update_stage, job_id=job_id, job_service=job_service
            )

        # Default: fast_visual
        return self._test_visual_mode(url, max_pages, max_viewports, use_case)

    def _test_visual_mode(
        self,
        url: str,
        max_pages: int = 5,
        max_viewports: int = 3,
        use_case: Literal["testing", "demo", "production"] = "testing",
    ) -> dict:
        """
        Phase 2.5 fast visual pipeline.
        Screenshots + multi-viewport AI bug detection, ~2 min for 5 pages.
        """
        print(f"\n{'='*60}")
        print(f"[Agent] Starting WebSpector Phase 4 — fast_visual for: {url}")
        print(f"[Agent] Time: {datetime.utcnow().isoformat()} UTC")
        print(f"{'='*60}\n")

        # Reset agent memory
        self.pages_visited    = []
        self.tests_executed   = []
        self.issues_found     = []
        self.page_contexts    = []
        self.form_test_results = []

        test_results: list[dict] = []

        try:
            self.browser_tool.start()

            # ── Phase 0: Discover pages ───────────────────────────────
            print("\n--- PHASE 0: Discover pages ---")
            pages_to_test = self._discover_pages(url, max_pages)
            total_pages = len(pages_to_test)
            print(f"[Agent] Will test {total_pages} page(s): {pages_to_test}")

            # ── Per-page testing ──────────────────────────────────────
            for idx, page_url in enumerate(pages_to_test, start=1):
                print(f"\n{'─'*60}")
                print(f"[Agent] Page {idx}/{total_pages}: {page_url}")
                print(f"{'─'*60}")

                result = self._test_single_page(
                    url=page_url,
                    max_viewports=max_viewports,
                    use_case=use_case,
                )
                test_results.append(result)

                progress = int((idx / total_pages) * 100)
                print(f"\n[Agent] Progress: {progress}% ({idx}/{total_pages} pages)\n")

            # ── Phase 5: Generate report ──────────────────────────────
            print("\n--- PHASE 5: Generate Report ---")
            report = self._generate_report(test_results)

        finally:
            self.browser_tool.stop()

        return report


    # ------------------------------------------------------------------
    # Page discovery
    # ------------------------------------------------------------------

    def _discover_pages(self, base_url: str, max_pages: int) -> list[str]:
        """
        Return a prioritised list of pages to test, starting with *base_url*.
        """
        pages = [base_url]
        try:
            extra = self.browser_tool.extract_internal_links(base_url, max_links=max_pages - 1)
            for link in extra:
                if link not in pages:
                    pages.append(link)
                if len(pages) >= max_pages:
                    break
        except Exception as exc:
            print(f"[Agent] Link discovery failed (homepage only): {exc}")
        return pages

    # ------------------------------------------------------------------
    # Per-page test loop  (Phase 2.5 two-stage pipeline)
    # ------------------------------------------------------------------

    def _test_single_page(
        self,
        url: str,
        max_viewports: int = 3,
        use_case: Literal["testing", "demo", "production"] = "testing",
    ) -> dict:
        """
        Test a single page with the two-stage agentic approach.

        Stage 1: understand_page_context() — once, using desktop screenshot.
        Stage 2: detect_visual_bugs()     — per viewport, context-aware.

        Returns:
            dict with keys: url, observations, page_context, issues, viewports_tested
        """
        print(f"\n{'='*70}")
        print(f"[Agent] Testing page: {url}")
        print(f"[Agent] Use case    : {use_case}")
        print(f"{'='*70}")

        all_observations: dict[str, dict] = {}
        all_issues:       list[dict]      = []
        page_context:     Optional[dict]  = None

        viewports = ["mobile", "tablet", "desktop"][:max_viewports]

        for viewport in viewports:
            print(f"\n[Agent] 🔄 Testing {viewport} viewport…")
            obs = self._observe_page(url, viewport=viewport)
            if "error" in obs:
                print(f"[Agent] ⚠️  Observation failed: {obs['error']}")
                continue
            all_observations[viewport] = obs

            # Stage 1: understand page (only once — on desktop)
            if page_context is None and viewport == "desktop":
                print("[Agent] 🧠 STAGE 1: Understanding page context…")
                try:
                    page_context = self.vision_tool.understand_page_context(
                        screenshot_path=obs["screenshot_path"],
                        dom_data={
                            "forms":   obs.get("forms", []),
                            "buttons": obs.get("buttons", []),
                            "links":   obs.get("links", []),
                            "images":  obs.get("images", []),
                        },
                        viewport=viewport,
                        url=url,
                        use_case=use_case,
                    )

                    if "error" in page_context:
                        print(f"[Agent] ⚠️  Stage 1 partial error: {page_context['error']}")

                    self.page_contexts.append(page_context)

                    print(f"[Agent] ✅ Page understood:")
                    print(f"[Agent]    Pattern : {page_context.get('page_pattern', 'unknown')}")
                    print(f"[Agent]    Goal    : {str(page_context.get('user_goal', ''))[:60]}…")
                    print(f"[Agent]    Crit els: {len(page_context.get('critical_elements', []))}")

                except Exception as exc:
                    print(f"[Agent] ❌ Stage 1 failed: {exc}")
                    page_context = {
                        "user_goal":            "Unknown",
                        "page_pattern":         "unknown",
                        "confidence_in_pattern": 0,
                        "critical_elements":    [],
                        "recommended_tests":    [],
                        "business_context": {
                            "conversion_critical": False,
                            "user_journey_stage":  "unknown",
                        },
                        "error": str(exc),
                        "_url":  url,
                    }
                    self.page_contexts.append(page_context)

            # Stage 2: detect bugs per viewport (needs page_context)
            if page_context:
                print(f"[Agent] 🔍 STAGE 2: Context-aware bug detection ({viewport})…")
                try:
                    bugs = self.vision_tool.detect_visual_bugs(
                        screenshot_path=obs["screenshot_path"],
                        page_context=page_context,
                        viewport=viewport,
                        use_case=use_case,
                    )
                    for bug in bugs:
                        bug["viewport"]     = viewport
                        bug["page_url"]     = url
                        bug["detected_at"]  = obs.get("observed_at", "")
                    all_issues.extend(bugs)
                    self.issues_found.extend(bugs)
                    print(f"[Agent] ✅ {len(bugs)} bug(s) found on {viewport}")

                except Exception as exc:
                    print(f"[Agent] ⚠️  Stage 2 failed for {viewport}: {exc}")

        return {
            "url":              url,
            "observations":     all_observations,
            "page_context":     page_context,
            "issues":           all_issues,
            "viewports_tested": viewports,
        }


    # ------------------------------------------------------------------
    # Pipeline phases
    # ------------------------------------------------------------------

    def _observe_page(self, url: str, viewport: str = "desktop") -> dict:
        """Navigate and capture a full observation at the given viewport."""
        width, height = self._VIEWPORTS.get(viewport, self._VIEWPORTS["desktop"])
        print(f"[Agent] Observing {url} at {viewport} ({width}×{height})…")

        obs = self.browser_tool.navigate_to_url(url, width, height, viewport_name=viewport)

        self.pages_visited.append({
            "url":             url,
            "viewport":        viewport,
            "title":           obs.get("title", ""),
            "status_code":     obs.get("status_code"),
            "screenshot_path": obs.get("screenshot_path", ""),
            "observed_at":     datetime.utcnow().isoformat(),
        })

        return obs

    def _plan_tests(
        self,
        understanding: dict,
        observation: dict,
        page_context: Optional[dict] = None,
    ) -> dict:
        """Build a categorised test plan using understanding + raw observation."""
        test_plan: dict[str, list[str]] = {
            "visual_tests":     [],
            "functional_tests": [],
            "form_tests":       [],
            "navigation_tests": [],
        }

        test_plan["visual_tests"].extend([
            "Multi-viewport visual bug scan (mobile, tablet, desktop)",
            "Responsive layout verification across all 3 viewports",
            "Image load verification",
            "Accessibility: colour contrast and text size check",
        ])

        # Page-specific tests from Stage 1 context
        if page_context:
            for test in page_context.get("page_specific_tests", []):
                test_plan["functional_tests"].append(test)
        else:
            for rec in understanding.get("recommended_tests", []):
                test_plan["functional_tests"].append(rec)

        if observation.get("forms"):
            for form in observation["forms"]:
                fields = [f.get("name") or f.get("type") for f in form.get("fields", [])]
                test_plan["form_tests"].append(
                    f"Form {form['form_index']}: validate required fields {fields}"
                )
            test_plan["form_tests"].append("Empty submit → verify validation messages appear")
            test_plan["form_tests"].append("XSS payload injection → verify not reflected")

        if observation.get("links"):
            test_plan["navigation_tests"].append(
                f"Verify {len(observation['links'])} links are not broken"
            )
            test_plan["navigation_tests"].append(
                "Check external links open in a new tab (target=_blank)"
            )

        if observation.get("buttons"):
            test_plan["functional_tests"].append(
                f"Click each of the {len(observation['buttons'])} interactive buttons"
            )

        total = sum(len(v) for v in test_plan.values())
        print(f"[Agent] Test plan: {total} tests across "
              f"{sum(1 for v in test_plan.values() if v)} categories.")
        return test_plan

    def _inspect_for_issues(
        self,
        observation: dict,
        viewport_type: str = "desktop",
        page_context: Optional[dict] = None,
        page_type: str = "unknown",
    ) -> list:
        """
        Run Stage 2 context-aware bug detection on *observation*'s screenshot.

        Passes *page_context* to ``detect_visual_bugs()`` when available so
        the prompt is fully tailored to the page type and user goal.
        """
        # Resolve page_type from whichever schema is present
        if page_context:
            resolved_type = (
                page_context.get("page_pattern")
                or page_context.get("page_category")
                or page_type
            )
        else:
            resolved_type = page_type

        bugs = self.vision_tool.detect_visual_bugs(
            screenshot_path=observation["screenshot_path"],
            viewport_type=viewport_type,
            page_type=resolved_type,
            page_context=page_context,
        )

        # Stamp page URL and screenshot file onto each bug
        for bug in bugs:
            bug.setdefault("viewport", viewport_type)
            bug["page_url"] = observation.get("url", "")
            bug["screenshot_file"] = observation.get("screenshot_path", "")

        self.issues_found.extend(bugs)

        if bugs:
            print(f"[Agent] {len(bugs)} issue(s) detected on {viewport_type}.")
        else:
            print(f"[Agent] No bugs detected on {viewport_type}.")

        return bugs

    def _run_form_tests(self, url: str) -> None:
        """Run smart form tests (with change detection) and store results."""
        try:
            results = self.browser_tool.test_form_validation(url)
            self.form_test_results.extend(results)
            if results:
                passed = sum(1 for r in results if r.get("passed"))
                print(f"[Agent] Form tests: {passed}/{len(results)} passed.")
        except Exception as exc:
            print(f"[Agent] Form testing error: {exc}")

    # ------------------------------------------------------------------
    # Report generation  (Phase 2.5 extended)
    # ------------------------------------------------------------------

    def _generate_report(self, test_results: list[dict]) -> dict:
        """
        Compile test results into a comprehensive QA report.

        Args:
            test_results: List of per-page result dicts from _test_single_page().

        Returns:
            dict: Full QA report with all Phase 2.5 fields.
        """
        print("\n[Agent] 📝 Generating comprehensive report…")

        all_issues: list[dict]  = []
        all_pages:  list[dict]  = []

        for result in test_results:
            all_issues.extend(result.get("issues", []))
            all_pages.append({
                "url":             result["url"],
                "page_context":    result.get("page_context"),
                "viewports_tested": result.get("viewports_tested", []),
                "observations":    result.get("observations", {}),
            })

        # Page intelligence
        page_intelligence = {
            "pages_analyzed": len(test_results),
            "adaptive_testing": True,
            "agentic_mode": "two_stage",
            "page_profiles": [
                {
                    "url":              p["url"],
                    "type":             (p.get("page_context") or {}).get("page_pattern", "unknown"),
                    "confidence":       (p.get("page_context") or {}).get("confidence_in_pattern", 0),
                    "primary_goal":     (p.get("page_context") or {}).get("user_goal", "Unknown"),
                    "business_critical": (p.get("page_context") or {}).get("business_context", {}).get("conversion_critical", False),
                    "user_journey":     (p.get("page_context") or {}).get("business_context", {}).get("user_journey_stage", "unknown"),
                    "critical_elements_count": len((p.get("page_context") or {}).get("critical_elements", [])),
                }
                for p in all_pages if p.get("page_context")
            ],
        }

        issue_analysis       = self._analyze_issues(all_issues)
        developer_actionable = self._generate_developer_actions(all_issues)
        executive_summary    = self._generate_executive_summary(all_issues, len(test_results), page_intelligence)
        viewport_comparison  = self._compare_viewports(all_issues)

        report = {
            "status":       "completed",
            "url":          test_results[0]["url"] if test_results else "",
            "generated_at": datetime.utcnow().isoformat(),

            "dynamic_analysis": {
                "context_based_prompts": True,
                "adaptive_testing":      True,
                "stage1_understand":     True,
                "stage2_detect":         True,
                "confidence_filtering":  "≥70%",
                "agentic_mode":          "open_ended",
                "primary_model":         config.VISION_MODEL,
                "model_routing":         config.MODEL_ROUTING,
                "page_types_detected":   list({p["type"] for p in page_intelligence["page_profiles"]}),
            },

            "page_intelligence":   page_intelligence,
            "issue_analysis":      issue_analysis,
            "developer_actionable": developer_actionable,
            "executive_summary":   executive_summary,

            "issues": {
                "critical": [i for i in all_issues if i.get("severity") == "critical"],
                "major":    [i for i in all_issues if i.get("severity") == "major"],
                "minor":    [i for i in all_issues if i.get("severity") == "minor"],
            },

            "viewport_comparison": viewport_comparison,
            "pages_visited":       self._build_pages_visited(all_pages),
            "form_test_results":   self._extract_form_results(test_results),
        }

        print(f"[Agent] ✅ Report generated")
        print(f"[Agent]    Pages   : {len(test_results)}")
        print(f"[Agent]    Issues  : {len(all_issues)}")
        print(f"[Agent]    Critical: {issue_analysis['by_severity']['critical']}")
        return report

    # ── Report helper methods ─────────────────────────────────────────

    def _analyze_issues(self, issues: list[dict]) -> dict:
        """Return statistical breakdown of all detected issues."""
        by_severity = {
            "critical": len([i for i in issues if i.get("severity") == "critical"]),
            "major":    len([i for i in issues if i.get("severity") == "major"]),
            "minor":    len([i for i in issues if i.get("severity") == "minor"]),
        }
        by_viewport = {
            "mobile":  len([i for i in issues if i.get("viewport") == "mobile"]),
            "tablet":  len([i for i in issues if i.get("viewport") == "tablet"]),
            "desktop": len([i for i in issues if i.get("viewport") == "desktop"]),
        }
        by_page_type: dict[str, int] = {}
        for issue in issues:
            pt = issue.get("page_context_used", {}).get("page_pattern", "unknown")
            by_page_type[pt] = by_page_type.get(pt, 0) + 1

        confs = [i.get("confidence", 0) for i in issues if "confidence" in i]
        avg_conf = sum(confs) / len(confs) if confs else 0

        return {
            "total_issues":   len(issues),
            "by_severity":    by_severity,
            "by_viewport":    by_viewport,
            "by_page_type":   by_page_type,
            "avg_confidence": round(avg_conf, 1),
        }

    def _generate_developer_actions(self, issues: list[dict]) -> dict:
        """Extract quick wins and estimate total fix time."""
        time_map = {"5min": 5, "30min": 30, "2hr": 120, "1day": 480}
        priority_order = {"critical": 0, "major": 1, "minor": 2}

        quick_wins = sorted(
            [
                {
                    "issue":    i.get("title", i.get("description", "Unknown")),
                    "fix":      i.get("suggested_fix", "See description"),
                    "time":     i.get("estimated_fix_time", ""),
                    "priority": i.get("severity", "minor"),
                    "selector": i.get("technical_details", {}).get("css_selector_guess", "unknown"),
                }
                for i in issues
                if i.get("estimated_fix_time") in ("5min", "30min")
            ],
            key=lambda x: priority_order.get(x["priority"], 3),
        )[:10]

        total_min = sum(time_map.get(i.get("estimated_fix_time", ""), 30) for i in issues)
        return {
            "quick_wins":               quick_wins,
            "estimated_total_fix_time": f"~{total_min / 60:.1f} hours",
        }

    def _generate_executive_summary(
        self, issues: list[dict], pages_count: int, page_intelligence: dict
    ) -> dict:
        """Generate stakeholder-facing executive summary."""
        crit  = len([i for i in issues if i.get("severity") == "critical"])
        major = len([i for i in issues if i.get("severity") == "major"])
        minor = len([i for i in issues if i.get("severity") == "minor"])

        score = max(0, 100 - crit * 20 - major * 5 - minor * 1)

        if crit > 0:
            action = "🚫 BLOCK RELEASE — Critical issues must be fixed"
        elif major > 3:
            action = "⚠️  REQUIRES ATTENTION — Multiple major issues detected"
        elif major > 0:
            action = "⚠️  REVIEW RECOMMENDED — Some issues need addressing"
        else:
            action = "✅ READY TO SHIP — Minor issues only"

        return {
            "overall_quality_score":            score,
            "critical_issues_blocking_release": crit,
            "major_issues":                     major,
            "minor_issues":                     minor,
            "recommended_action":               action,
            "testing_coverage":                 f"{len(page_intelligence['page_profiles'])} page(s) × 3 viewports",
            "pages_analyzed":                   pages_count,
        }

    def _compare_viewports(self, issues: list[dict]) -> dict:
        """Break down issues by viewport and find viewport-specific ones."""
        by_vp = {vp: [i for i in issues if i.get("viewport") == vp]
                 for vp in ("mobile", "tablet", "desktop")}

        def vp_specific(vp: str) -> list[str]:
            return [
                i.get("title", "") for i in by_vp[vp]
                if i.get("technical_details", {}).get("viewport_specific")
            ]

        return {
            "issues_by_viewport":  {vp: len(lst) for vp, lst in by_vp.items()},
            "mobile_only_issues":  vp_specific("mobile"),
            "tablet_only_issues":  vp_specific("tablet"),
            "desktop_only_issues": vp_specific("desktop"),
        }

    def _build_pages_visited(self, pages: list[dict]) -> list[dict]:
        """Flatten pages+observations into a list of visited-page records."""
        visited = []
        for page in pages:
            for vp, obs in page.get("observations", {}).items():
                visited.append({
                    "url":             page["url"],
                    "viewport":        vp,
                    "title":           obs.get("title", ""),
                    "status_code":     obs.get("status_code", 200),
                    "screenshot_path": obs.get("screenshot_path", ""),
                    "observed_at":     obs.get("observed_at", ""),
                })
        return visited

    def _extract_form_results(self, test_results: list[dict]) -> list[dict]:
        """Extract form test results from per-page observation data."""
        form_results: list[dict] = []
        for result in test_results:
            for obs in result.get("observations", {}).values():
                form_results.extend(obs.get("forms_tested", []))
        return form_results

    # ------------------------------------------------------------------
    # Issue enrichment  (Phase 2.5 — retained for backward compat)
    # ------------------------------------------------------------------


    def _enrich_issues(self, issues: list) -> dict:
        """
        Categorise issues by severity and stamp reproduction context onto each.

        Returns:
            dict: {"critical": [...], "major": [...], "minor": [...]}
        """
        categorised: dict[str, list] = {"critical": [], "major": [], "minor": []}

        for issue in issues:
            severity = issue.get("severity", "minor")

            # Stamp reproduction context
            issue["reproduction_context"] = {
                "viewport":        issue.get("viewport", "desktop"),
                "page_url":        issue.get("page_url", ""),
                "screenshot_file": issue.get("screenshot_file", ""),
                "timestamp":       datetime.utcnow().isoformat(),
            }

            if severity in categorised:
                categorised[severity].append(issue)
            else:
                categorised["minor"].append(issue)

        return categorised

    # ------------------------------------------------------------------
    # Issue grouping helpers
    # ------------------------------------------------------------------

    def _group_issues_by_page_type(self, issues: list) -> dict:
        """Return issue counts grouped by the page_category of their origin page."""
        groups: dict[str, int] = {}
        url_to_type: dict[str, str] = {
            ctx.get("_url", ""): ctx.get("page_category", "other")
            for ctx in self.page_contexts
        }
        for issue in issues:
            page_url  = issue.get("page_url", "")
            page_type = url_to_type.get(page_url, "other")
            groups[page_type] = groups.get(page_type, 0) + 1
        return groups

    def _calculate_total_fix_time(self, issues: list) -> str:
        """Estimate total developer time to fix all discovered issues."""
        _minutes: dict[str, int] = {
            "5min":  5,
            "30min": 30,
            "1-2hr": 90,
            "3-4hr": 210,
        }
        total = sum(_minutes.get(i.get("estimated_fix_time", ""), 30) for i in issues)
        if total < 60:
            return f"~{total} minutes"
        hours = total / 60
        return f"~{hours:.1f} hours"

    # ------------------------------------------------------------------
    # Recommendation builder  (Phase 2, retained + enhanced)
    # ------------------------------------------------------------------

    def _build_recommendations(
        self,
        critical: list[dict],
        major: list[dict],
        minor: list[dict],
    ) -> list[dict]:
        """
        Build a prioritised, actionable recommendations list.

        Phase 2.5: uses ``suggested_fix`` and ``estimated_fix_time`` from
        the enriched bug object (from GPT-4o) when available, falling back
        to static lookup tables.
        """
        _effort_fallback: dict[str, str] = {
            "broken_image":       "15 minutes",
            "overlap":            "30 minutes",
            "clipped_content":    "20 minutes",
            "misalignment":       "20 minutes",
            "low_contrast":       "10 minutes",
            "overflow":           "30 minutes",
            "broken_layout":      "45 minutes",
            "typography":         "10 minutes",
            "responsive_failure": "1–2 hours",
            "missing_element":    "30 minutes",
            "missing_cta":        "20 minutes",
            "price_hidden":       "15 minutes",
        }

        _fix_fallback: dict[str, str] = {
            "broken_image":       "Verify image src paths; add fallback alt text.",
            "overlap":            "Check z-index; add `position: relative` to parent.",
            "clipped_content":    "Use `overflow: visible`; adjust container min-height.",
            "misalignment":       "Use flexbox/grid gap; audit margin/padding.",
            "low_contrast":       "Raise text-to-background contrast ≥4.5:1 (WCAG AA).",
            "overflow":           "Add `overflow-x: hidden`; check hard-coded widths.",
            "broken_layout":      "Fix CSS grid/flex; verify media-query breakpoints.",
            "typography":         "Set minimum `font-size: 12px`; fix @font-face.",
            "responsive_failure": "Add/correct CSS media queries; test with DevTools.",
            "missing_element":    "Check `visibility`, `display`, `opacity` in CSS.",
            "missing_cta":        "Ensure CTA above fold; check sticky-header z-index.",
            "price_hidden":       "Verify price element not covered; check `z-index`.",
        }

        def _make_rec(issue: dict, priority: str) -> dict:
            bug_type = issue.get("type", "unknown")
            # Prefer GPT-4o provided values, fall back to static tables
            fix  = issue.get("suggested_fix") or _fix_fallback.get(bug_type, "Inspect in browser DevTools.")
            time = issue.get("estimated_fix_time") or _effort_fallback.get(bug_type, "Unknown")

            return {
                "priority":         priority,
                "issue":            issue.get("description", "Issue detected"),
                "viewport":         issue.get("viewport", "unknown"),
                "location":         issue.get("location", ""),
                "impact":           issue.get("user_impact") or issue.get("impact", ""),
                "business_impact":  issue.get("business_impact", ""),
                "suggested_fix":    fix,
                "estimated_effort": time,
                "css_selector":     issue.get("technical_details", {}).get("css_selector_guess", ""),
                "confidence":       issue.get("confidence", 0),
            }

        recs: list[dict] = []
        for issue in critical:
            recs.append(_make_rec(issue, "CRITICAL"))
        for issue in major:
            recs.append(_make_rec(issue, "HIGH"))
        for issue in minor:
            recs.append(_make_rec(issue, "MEDIUM"))

        return recs

    # ------------------------------------------------------------------
    # Multi-Page Website Discovery and Testing
    # ------------------------------------------------------------------

    def test_website_multi(self, url: str, max_pages: int = 5, update_stage=None, job_id: int = None, job_service=None) -> dict:
        """
        Test multiple pages of a website.
        Generic — discovers pages dynamically, no hardcoding.
        """
        all_page_reports = []
        tested_urls = set()
        urls_to_test = [url]
        
        while urls_to_test and len(tested_urls) < max_pages:
            current_url = urls_to_test.pop(0)
            
            if current_url in tested_urls:
                continue
            
            print(f"\n[MultiPage] Testing page {len(tested_urls)+1}/{max_pages}: {current_url}")
            
            try:
                # Run existing agentic pipeline on this page
                page_report = self.agentic.test_agentic(
                    current_url, update_stage=update_stage, job_id=job_id, job_service=job_service
                )
                
                # If Stage 4 returned empty but Stage 1 found issues,
                # add heuristic bugs directly
                if not page_report.get("bugs_found"):
                    heuristic_bugs = self._extract_heuristic_bugs(
                        page_report.get("page_understanding", {})
                    )
                    
                    from agents.agentic_orchestrator import ReportBug
                    validated_heuristic = []
                    for h_bug in heuristic_bugs:
                        h_bug = self.agentic._strip_internal_test_ids(h_bug)
                        try:
                            validated = ReportBug(**h_bug).model_dump()
                            validated_heuristic.append(validated)
                        except Exception:
                            h_bug["category"] = "General"
                            validated_heuristic.append(h_bug)
                            
                    page_report["bugs_found"] = validated_heuristic
                
                page_report["page_url"] = current_url
                page_report["page_number"] = len(tested_urls) + 1
                all_page_reports.append(page_report)
                tested_urls.add(current_url)
                
                # If this is the main page, discover more URLs
                if current_url == url and len(tested_urls) < max_pages:
                    discovered = self._discover_internal_pages(
                        current_url, page_report, tested_urls, limit=max_pages - 1
                    )
                    urls_to_test.extend(discovered)
                    
            except Exception as e:
                print(f"[MultiPage] Page failed: {current_url} — {e}")
                tested_urls.add(current_url)  # Mark as done even if failed
                continue
        
        # Merge all page reports into master report
        return self._merge_page_reports(all_page_reports, url)

    def _extract_heuristic_bugs(self, page_understanding: dict) -> list:
        """
        Extract definite bugs from Stage 1 data without LLM.
        These are 100% certain bugs needing no AI interpretation.
        Generic — works on any website.
        """
        bugs = []
        
        # Broken images
        for issue in page_understanding.get(
            "image_analysis", {}
        ).get("broken_images", []):
            bugs.append({
                "bug_id": f"h{len(bugs)+1}",
                "title": f"Broken image: {issue['image_src'][:60]}",
                "description": issue["description"],
                "severity": "critical",
                "confidence": 100,
                "test_that_found_it": "image_validator",
                "evidence": issue["description"],
                "suggested_fix": issue.get("fix", "Fix or replace broken image.")
            })
        
        # Missing alt text
        for issue in page_understanding.get(
            "image_analysis", {}
        ).get("missing_alt_text", []):
            bugs.append({
                "bug_id": f"h{len(bugs)+1}",
                "title": f"Missing alt text: {issue['image_src'][:60]}",
                "description": issue["description"],
                "severity": "major",
                "confidence": 100,
                "test_that_found_it": "image_validator",
                "evidence": issue["description"],
                "suggested_fix": issue.get("fix", "Add missing alt text to image.")
            })
        
        # Broken links
        for link in page_understanding.get(
            "link_analysis", {}
        ).get("broken_links", []):
            bugs.append({
                "bug_id": f"h{len(bugs)+1}",
                "title": f"Broken link: {link.get('text', link.get('href',''))}",
                "description": f"Link returns {link.get('status_code')} error",
                "severity": "major",
                "confidence": 100,
                "test_that_found_it": "link_checker",
                "evidence": f"HTTP {link.get('status_code')} for {link.get('href')}",
                "suggested_fix": "Fix or remove the broken link"
            })
        
        return bugs

    def _discover_internal_pages(self, base_url: str, page_report: dict, already_tested: set, limit: int = 4) -> list:
        """
        Extract internal links from page report.
        Generic — uses link_analysis collected by Stage 1.
        Only returns same-domain pages not yet tested.
        Max `limit` additional pages returned.
        """
        from urllib.parse import urlparse
        base_domain = urlparse(base_url).netloc
        
        discovered = []
        link_results = (
            page_report
            .get("page_understanding", {})
            .get("link_analysis", {})
            .get("results", [])
        )
        
        for link in link_results:
            href = link.get("href", "")
            status = link.get("status", "")
            protocol = link.get("protocol", "")
            
            # Only internal, working, https/http links
            if status != "ok":
                continue
            if protocol not in ("https", "http"):
                continue
            if href in already_tested:
                continue
            
            # Must be same domain
            try:
                link_domain = urlparse(href).netloc
                if link_domain != base_domain:
                    continue
            except Exception:
                continue
            
            # Skip obvious non-page resources
            skip_extensions = (
                ".pdf", ".jpg", ".jpeg", ".png", ".gif",
                ".css", ".js", ".ico", ".svg", ".xml",
                ".zip", ".doc", ".docx"
            )
            if any(href.lower().endswith(ext) for ext in skip_extensions):
                continue
            
            # Skip anchor-only links (same page sections)
            parsed = urlparse(href)
            if parsed.path == urlparse(base_url).path:
                continue
            
            # Add unique
            if href not in discovered:
                discovered.append(href)
            
            # Strict enforcement BEFORE test calls
            if len(discovered) >= limit:
                break
        
        print(f"[MultiPage] Discovered {len(discovered)} internal pages")
        return discovered

    def _merge_page_reports(self, page_reports: list[dict], base_url: str) -> dict:
        """
        Combine multiple page reports into one master report.
        """
        if not page_reports:
            return {"error": "No pages tested", "bugs_found": []}
        
        if len(page_reports) == 1:
            report = page_reports[0]
            report["multi_page"] = False
            report["pages_tested"] = 1
            return report
        
        # Collect all bugs with page attribution
        all_bugs = []
        bug_counter = 1
        total_tests = 0
        
        for page_report in page_reports:
            page_url = page_report.get("page_url", base_url)
            page_bugs = page_report.get("bugs_found", [])
            
            for bug in page_bugs:
                bug["bug_id"] = f"b{bug_counter}"
                bug["found_on_page"] = page_url
                bug["page_number"] = page_report.get("page_number", 1)
                # Add page URL to reproduction steps
                if bug.get("reproduction_steps"):
                    bug["reproduction_steps"] = [
                        f"Navigate to: {page_url}",
                        *bug["reproduction_steps"][1:]
                    ]
                all_bugs.append(bug)
                bug_counter += 1
            
            total_tests += page_report.get(
                "summary", {}
            ).get("total_tests_run", 0)
        
        critical = sum(1 for b in all_bugs if b.get("severity") == "critical")
        major = sum(1 for b in all_bugs if b.get("severity") == "major")
        minor = sum(1 for b in all_bugs if b.get("severity") == "minor")
        
        return {
            "multi_page": True,
            "pages_tested": len(page_reports),
            "pages_urls": [r.get("page_url") for r in page_reports],
            "bugs_found": all_bugs,
            "summary": {
                "total_pages_tested": len(page_reports),
                "total_tests_run": total_tests,
                "bugs_found": len(all_bugs),
                "critical_bugs": critical,
                "major_bugs": major,
                "minor_bugs": minor,
            },
            "issue_analysis": {
                "by_severity": {
                    "critical": critical,
                    "major": major,
                    "minor": minor,
                },
                "most_bugs_on_page": max(
                    page_reports,
                    key=lambda r: len(r.get("bugs_found", []))
                ).get("page_url", base_url)
            },
            "status": "completed",
            "url": base_url,
            "mode": "multi_page",
            "generated_at": page_reports[-1].get("generated_at", ""),
        }
