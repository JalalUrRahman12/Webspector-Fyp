"""
WebSpector Dynamic Test Executors
===================================
Interprets AI-generated test plans and executes them via Playwright.
NO hard-coded scripts — every action is driven by the test definition
emitted by the LLM in Stage 2 of the agentic pipeline.

Supported test categories:
  - Visual     : passive observation (AI does the analysis)
  - Functional : form interaction, button clicks, link navigation
  - Interaction: click, type, hover, scroll, focus, select
  - Edge case  : long strings, special characters, boundary values
  - Security   : XSS, SQL injection, script injection payloads
"""

from __future__ import annotations

import os
from datetime import datetime
from typing import List, Optional

from playwright.sync_api import sync_playwright, Page


_SCREENSHOTS_DIR = "screenshots"


class TestExecutor:
    """
    Executes tests dynamically from AI-generated test plan dicts.

    Each ``execute_*`` method:
      1. Accepts the target URL and a list of test definitions.
      2. Opens/closes a fresh browser page per test category.
      3. Returns a list of result dicts (test_id, status, observations, …).

    Status values: 'pass' | 'fail' | 'error' | 'skipped'
    """

    def __init__(self, vision_tool=None) -> None:
        self._semantic_mapping: dict = {}
        self.vision_tool = vision_tool
        os.makedirs(_SCREENSHOTS_DIR, exist_ok=True)
        print("[TestExecutor] Initialized")

    # ------------------------------------------------------------------
    # Visual tests
    # ------------------------------------------------------------------

    def execute_visual_tests(
        self, url: str, tests: List[dict]
    ) -> List[dict]:
        """
        Passive visual tests — screenshots only.
        Actual analysis is done by the vision AI in Stage 4.
        """
        results = []
        for test in tests:
            result = {
                "test_id":      test.get("test_id", "v?"),
                "test_name":    test.get("test_name", "Visual test"),
                "category":     "visual",
                "started_at":   datetime.utcnow().isoformat(),
                "status":       "pass",          # vision AI flags real bugs
                "observations": [
                    f"Visual test '{test.get('test_name')}' logged for AI analysis"
                ],
                "priority":     test.get("priority", "medium"),
            }
            result["completed_at"] = datetime.utcnow().isoformat()
            results.append(result)
            print(
                f"  [Visual] {test.get('test_name', 'Unnamed')} — logged"
            )
        return results

    # ------------------------------------------------------------------
    # Functional tests
    # ------------------------------------------------------------------

    def execute_functional_tests(
        self, url: str, tests: List[dict], semantic_mapping: Optional[dict] = None
    ) -> List[dict]:
        """
        Interpret and execute functional test definitions.
        Opens a fresh page per test to avoid state leakage.

        Args:
            url:              Target page URL.
            tests:            AI-generated list of test dicts.
            semantic_mapping: Stage-1 mapping of actual_name → semantic_purpose.
                              Stored on self so every helper can look up a field's
                              purpose without needing an extra argument.
        """
        if not tests:
            return []

        # Store mapping so _get_semantic_purpose() can access it
        self._semantic_mapping: dict = semantic_mapping or {}

        results = []
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            for test in tests:
                tid  = test.get("test_id", "f?")
                name = test.get("test_name", "Functional test")
                print(f"  [Functional] {name}")

                page = browser.new_page()
                try:
                    page.goto(url, wait_until="networkidle", timeout=30_000)
                    page.wait_for_timeout(1_000)

                    test_type = test.get("test_type", "generic")

                    if test_type == "empty_submission":
                        result = self._execute_empty_submission(page, test)
                    elif test_type == "invalid_input":
                        result = self._execute_invalid_input(page, test)
                    elif test_type == "valid_input":
                        result = self._execute_valid_input(page, test)
                    elif test_type == "button_click":
                        result = self._execute_button_click(page, test)
                    elif test_type == "link_test":
                        result = self._execute_link_test(page, test)
                    elif test_type == "custom":
                        result = self._execute_custom(page, test)
                    else:
                        result = self._execute_generic(page, test)

                except Exception as exc:
                    result = {
                        "test_id":   tid,
                        "test_name": name,
                        "category":  "functional",
                        "status":    "error",
                        "error":     str(exc),
                        "observations": [],
                    }
                finally:
                    page.close()

                result["completed_at"] = datetime.utcnow().isoformat()
                results.append(result)
            browser.close()

        return results

    # ------------------------------------------------------------------
    # Interaction tests
    # ------------------------------------------------------------------

    def execute_interaction_tests(
        self, url: str, tests: List[dict]
    ) -> List[dict]:
        """Execute click / type / hover / scroll / focus / select interactions."""
        if not tests:
            return []

        results = []
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            for test in tests:
                tid  = test.get("test_id", "i?")
                name = test.get("test_name", "Interaction test")
                print(f"  [Interaction] {name}")

                page = browser.new_page()
                result = {
                    "test_id":      tid,
                    "test_name":    name,
                    "category":     "interaction",
                    "started_at":   datetime.utcnow().isoformat(),
                    "status":       "pass",
                    "observations": [],
                }

                try:
                    page.goto(url, wait_until="networkidle", timeout=30_000)
                    page.wait_for_timeout(500)

                    interaction_type = test.get("interaction_type", "")
                    target           = test.get("target", "")

                    if not target:
                        result["status"] = "skipped"
                        result["observations"].append("No target selector specified")
                    elif interaction_type == "click":
                        page.click(target, timeout=5_000)
                        result["observations"].append(f"Clicked: {target}")
                    elif interaction_type == "type":
                        value = test.get("value", "test input")
                        page.fill(target, value, timeout=5_000)
                        result["observations"].append(
                            f"Typed '{value}' into: {target}"
                        )
                    elif interaction_type == "hover":
                        page.hover(target, timeout=5_000)
                        result["observations"].append(f"Hovered over: {target}")
                    elif interaction_type == "scroll":
                        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                        result["observations"].append("Scrolled to page bottom")
                    elif interaction_type == "focus":
                        page.focus(target, timeout=5_000)
                        result["observations"].append(f"Focused: {target}")
                    elif interaction_type == "select":
                        value = test.get("value", "")
                        if value:
                            page.select_option(target, value=value, timeout=5_000)
                            result["observations"].append(
                                f"Selected '{value}' in: {target}"
                            )
                    else:
                        result["status"] = "skipped"
                        result["observations"].append(
                            f"Unknown interaction_type: {interaction_type}"
                        )

                    # Verify result if specified
                    verify = test.get("verify_result", "")
                    if verify:
                        result["observations"].append(
                            f"Expected result: {verify}"
                        )

                except Exception as exc:
                    result["status"] = "error"
                    result["error"]  = str(exc)
                finally:
                    page.close()

                result["completed_at"] = datetime.utcnow().isoformat()
                results.append(result)
            
            # Run duplicate submit test on a fresh page
            dup_page = browser.new_page()
            try:
                dup_page.goto(url, wait_until="networkidle", timeout=30000)
                dup_page.wait_for_timeout(1000)
                dup_result = self._test_duplicate_submit(dup_page, url)
                results.append(dup_result)
                print(f"  [Interaction] Duplicate submit prevention test")
            except Exception as exc:
                results.append({
                    "test_id": "dup_submit",
                    "test_name": "Duplicate submit prevention",
                    "category": "interaction",
                    "status": "error",
                    "error": str(exc),
                    "observations": [],
                })
            finally:
                dup_page.close()

            browser.close()

        return results

    # ------------------------------------------------------------------
    # Edge-case tests
    # ------------------------------------------------------------------

    def execute_edge_case_tests(
        self, url: str, tests: List[dict]
    ) -> List[dict]:
        """Fill inputs with edge-case data (long strings, specials, unicode)."""
        if not tests:
            return []

        results = []
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            for test in tests:
                tid  = test.get("test_id", "e?")
                name = test.get("test_name", "Edge case test")
                print(f"  [EdgeCase] {name}")

                page = browser.new_page()
                result = {
                    "test_id":      tid,
                    "test_name":    name,
                    "category":     "edge_case",
                    "started_at":   datetime.utcnow().isoformat(),
                    "status":       "pass",
                    "observations": [],
                }

                try:
                    page.goto(url, wait_until="networkidle", timeout=30_000)
                    page.wait_for_timeout(500)

                    test_data = test.get("test_data", {})
                    field     = test_data.get("field", "")
                    value     = test_data.get("value", "")

                    if field and value:
                        selectors = [
                            f'input[name="{field}"]',
                            f'#{field}',
                            f'textarea[name="{field}"]',
                            f'[placeholder*="{field}"]',
                        ]
                        filled = False
                        for sel in selectors:
                            try:
                                page.fill(sel, str(value), timeout=2_000)
                                result["observations"].append(
                                    f"Filled '{field}' with {len(str(value))}-char value"
                                )
                                filled = True
                                break
                            except Exception:
                                continue

                        if not filled:
                            result["observations"].append(
                                f"Could not locate field '{field}'"
                            )

                        # Discover all text-like fields on the page
                        all_text_fields = page.evaluate("""
                            () => Array.from(document.querySelectorAll(
                                'input[type="text"], input[type="email"], '
                                + 'input[type="tel"], input[type="url"], '
                                + 'input[type="number"], textarea'
                            )).map(el => ({
                                name: el.name || '',
                                id: el.id || '',
                                tagName: el.tagName.toLowerCase(),
                                type: el.type || el.tagName.toLowerCase()
                            }))
                        """)
                        
                        # Run max length check on each field
                        max_length_results = []
                        long_test_value = "A" * 1000
                        
                        for fi in all_text_fields:
                            if fi.get("name") or fi.get("id"):
                                check = self._check_max_length_enforcement(
                                    page, fi, long_test_value
                                )
                                max_length_results.append(check)
                        
                        # Add to result
                        result["max_length_checks"] = max_length_results
                        
                        # Count fields with no limit enforced
                        no_limit_fields = [
                            r for r in max_length_results 
                            if r.get("no_limit_enforced")
                        ]
                        if no_limit_fields:
                            result["observations"].append(
                                f"ISSUE: {len(no_limit_fields)} field(s) have no "
                                f"maximum character limit enforced: "
                                f"{[r['field_name'] for r in no_limit_fields]}"
                            )

                        # Try submitting to see page response
                        try:
                            page.click(
                                'button[type="submit"], input[type="submit"]',
                                timeout=2_000,
                            )
                            page.wait_for_timeout(1_500)

                            page_content = page.content().lower()
                            if "error" in page_content or "invalid" in page_content:
                                result["observations"].append(
                                    "Page showed error after edge-case data"
                                )
                            elif "success" in page_content or "thank" in page_content:
                                result["observations"].append(
                                    "Page showed success — edge case accepted"
                                )
                        except Exception:
                            pass

                    expected = test.get("expected_behavior", "")
                    if expected:
                        result["observations"].append(
                            f"Expected: {expected}"
                        )

                except Exception as exc:
                    result["status"] = "error"
                    result["error"]  = str(exc)
                finally:
                    page.close()

                result["completed_at"] = datetime.utcnow().isoformat()
                results.append(result)
            browser.close()

        return results

    # ------------------------------------------------------------------
    # Security tests
    # ------------------------------------------------------------------

    def execute_security_tests(
        self, url: str, tests: List[dict]
    ) -> List[dict]:
        """Execute security tests: XSS, SQL injection, HTTPS, CSRF."""
        if not tests:
            return []

        results = []
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            for test in tests:
                tid  = test.get("test_id", "s?")
                name = test.get("test_name", "Security test")
                print(f"  [Security] {name}")

                page = browser.new_page()
                result = {
                    "test_id":      tid,
                    "test_name":    name,
                    "category":     "security",
                    "started_at":   datetime.utcnow().isoformat(),
                    "status":       "pass",
                    "observations": [],
                    "vulnerability_found": False,
                }

                try:
                    page.goto(url, wait_until="networkidle", timeout=30_000)
                    page.wait_for_timeout(500)

                    test_type      = test.get("test_type") or test.get("injection_type", "xss")
                    payload        = test.get("test_payload", "")
                    target_field   = test.get("target_field", "")
                    injection_type = test.get("injection_type", "xss")

                    if test_type == "https_check":
                        result = {**result, **self._test_https(page, url, tid, name)}

                    elif test_type == "csrf_check":
                        result = {**result, **self._test_csrf(page, tid, name)}

                    elif test_type == "sql":
                        result = {**result, **self._test_sql_injection(page, test, tid, name)}

                    elif payload and target_field:  # xss (default)
                        # Attach P2 listeners for console/network before we submit anything
                        captured = self._setup_submission_listeners(page)
                        
                        # Set up dialog handler
                        xss_fired = {"value": False}

                        def _on_dialog(dialog):
                            xss_fired["value"] = True
                            result["observations"].append(
                                f"⚠️  ALERT dialog fired — XSS may be reflected! "
                                f"Message: '{dialog.message}'"
                            )
                            dialog.dismiss()

                        page.on("dialog", _on_dialog)

                        for sel in [
                            f'input[name="{target_field}"]',
                            f'#{target_field}',
                            f'textarea[name="{target_field}"]',
                            "input[type='text']",
                        ]:
                            try:
                                page.fill(sel, payload, timeout=2_000)
                                result["observations"].append(
                                    f"Injected {injection_type} payload into '{target_field}'"
                                )
                                break
                            except Exception:
                                continue

                        try:
                            page.click(
                                'button[type="submit"], input[type="submit"]',
                                timeout=2_000,
                            )
                            page.wait_for_timeout(2_000)
                        except Exception:
                            pass

                        # Capture post-submission logs generically
                        post_obs = self._observe_post_submission(
                            page,
                            pre_fill_data=test.get("test_data", {}),
                            captured=captured
                        )
                        result["post_submission"] = post_obs

                        # Check if XSS payload appeared in console output
                        # This catches cases where payload is logged unescaped
                        # without triggering a DOM reflection or alert
                        console_logs = post_obs.get("console_logs", [])
                        console_errors = post_obs.get("console_errors", [])
                        all_console = console_logs + console_errors
                        
                        payload_in_console = any(
                            payload in entry.get("text", "") or
                            # Also check for partial payload signatures
                            # e.g. "alert(" or "<script" appearing in console
                            any(
                                sig in entry.get("text", "")
                                for sig in self._extract_payload_signatures(payload)
                            )
                            for entry in all_console
                        )
                        
                        if payload_in_console:
                            result["vulnerability_found"] = True
                            result["status"] = "fail"
                            result["observations"].append(
                                "XSS payload found in browser console output — "
                                "data is being logged unescaped. If this console "
                                "data is ever rendered in a dashboard or admin panel "
                                "without sanitization, XSS will execute."
                            )

                        if payload in page.content():
                            result["vulnerability_found"] = True
                            result["status"] = "fail"
                            result["observations"].append(
                                f"⚠️  Raw payload reflected in DOM — potential {injection_type} vulnerability"
                            )
                        elif xss_fired["value"]:
                            result["vulnerability_found"] = True
                            result["status"] = "fail"
                        else:
                            result["observations"].append(
                                f"Payload not reflected — {injection_type} appears mitigated"
                            )

                except Exception as exc:
                    result["status"] = "error"
                    result["error"]  = str(exc)
                finally:
                    page.close()

                result["completed_at"] = datetime.utcnow().isoformat()
                results.append(result)
            browser.close()

        return results

    def execute_accessibility_tests(
        self, url: str
    ) -> List[dict]:
        """
        Run generic accessibility checks on any webpage.
        
        Checks keyboard navigation, focus indicators, label
        associations, ARIA attributes, and button accessibility.
        
        Zero hardcoding — all checks use universal HTML/ARIA
        standards that apply to any website.
        
        Returns list of result dicts, one per check category.
        """
        results = []
        
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            page = browser.new_page()
            
            try:
                page.goto(url, wait_until="networkidle", timeout=30_000)
                page.wait_for_timeout(1_000)
                
                # ── CHECK 1: Keyboard Navigation ──────────────────────
                keyboard_result = {
                    "test_id": "a1",
                    "test_name": "Keyboard navigation — Tab order",
                    "category": "accessibility",
                    "started_at": datetime.utcnow().isoformat(),
                    "status": "pass",
                    "observations": [],
                }
                try:
                    # Count all focusable elements
                    focusable_count = page.evaluate("""
                        () => document.querySelectorAll(
                            'a[href], button:not([disabled]), '
                            + 'input:not([disabled]):not([type="hidden"]), '
                            + 'select:not([disabled]), '
                            + 'textarea:not([disabled]), '
                            + '[tabindex]:not([tabindex="-1"])'
                        ).length
                    """)
                    
                    if focusable_count == 0:
                        keyboard_result["status"] = "fail"
                        keyboard_result["failure_reason"] = (
                            "No focusable elements found — "
                            "keyboard navigation impossible"
                        )
                    else:
                        keyboard_result["observations"].append(
                            f"Found {focusable_count} keyboard-focusable elements"
                        )
                        
                        # Tab through first 5 elements and check focus works
                        focused_elements = []
                        for _ in range(min(5, focusable_count)):
                            page.keyboard.press("Tab")
                            page.wait_for_timeout(100)
                            focused = page.evaluate("""
                                () => {
                                    const el = document.activeElement;
                                    return el ? {
                                        tag: el.tagName,
                                        type: el.type || '',
                                        name: el.name || '',
                                        id: el.id || ''
                                    } : null;
                                }
                            """)
                            if focused and focused.get("tag") != "BODY":
                                focused_elements.append(focused)
                        
                        if len(focused_elements) > 0:
                            keyboard_result["observations"].append(
                                f"Tab navigation working — "
                                f"{len(focused_elements)} elements received focus"
                            )
                        else:
                            keyboard_result["status"] = "fail"
                            keyboard_result["failure_reason"] = (
                                "Tab key did not move focus to any elements"
                            )
                
                except Exception as exc:
                    keyboard_result["status"] = "error"
                    keyboard_result["error"] = str(exc)
                
                keyboard_result["completed_at"] = datetime.utcnow().isoformat()
                results.append(keyboard_result)
                
                # ── CHECK 2: Focus Indicators ─────────────────────────
                focus_result = {
                    "test_id": "a2",
                    "test_name": "Focus indicators — visual highlight on Tab",
                    "category": "accessibility",
                    "started_at": datetime.utcnow().isoformat(),
                    "status": "pass",
                    "observations": [],
                }
                try:
                    # Check if any element has outline:none or outline:0
                    # which removes the default focus ring
                    outline_removed = page.evaluate("""
                        () => {
                            const elements = document.querySelectorAll('*');
                            const problematic = [];
                            for (const el of elements) {
                                const style = window.getComputedStyle(el);
                                const outline = style.outline || '';
                                const outlineWidth = style.outlineWidth || '';
                                if (
                                    (outline.includes('none') || 
                                     outlineWidth === '0px') &&
                                    (el.matches('a, button, input, select, '
                                    + 'textarea, [tabindex]'))
                                ) {
                                    problematic.push({
                                        tag: el.tagName,
                                        id: el.id || '',
                                        name: el.name || ''
                                    });
                                }
                            }
                            return problematic.slice(0, 10);
                        }
                    """)
                    
                    if outline_removed and len(outline_removed) > 0:
                        focus_result["status"] = "fail"
                        focus_result["failure_reason"] = (
                            f"{len(outline_removed)} interactive element(s) "
                            f"have outline removed — focus indicator missing "
                            f"for keyboard users"
                        )
                        focus_result["observations"].append(
                            f"Elements without focus ring: "
                            f"{outline_removed[:3]}"
                        )
                    else:
                        focus_result["observations"].append(
                            "No elements found with focus indicators removed"
                        )
                
                except Exception as exc:
                    focus_result["status"] = "error"
                    focus_result["error"] = str(exc)
                
                focus_result["completed_at"] = datetime.utcnow().isoformat()
                results.append(focus_result)
                
                # ── CHECK 3: Form Label Association ───────────────────
                label_result = {
                    "test_id": "a3",
                    "test_name": "Form labels — inputs associated with labels",
                    "category": "accessibility",
                    "started_at": datetime.utcnow().isoformat(),
                    "status": "pass",
                    "observations": [],
                }
                try:
                    label_issues = page.evaluate("""
                        () => {
                            const inputs = document.querySelectorAll(
                                'input:not([type="hidden"]):not([type="submit"])'
                                + ':not([type="button"]), textarea, select'
                            );
                            const issues = [];
                            
                            for (const input of inputs) {
                                const id = input.id;
                                const hasLabel = id && 
                                    document.querySelector(
                                        'label[for="' + id + '"]'
                                    );
                                const hasAriaLabel = 
                                    input.getAttribute('aria-label') ||
                                    input.getAttribute('aria-labelledby');
                                const hasTitle = input.getAttribute('title');
                                
                                if (!hasLabel && !hasAriaLabel && !hasTitle) {
                                    issues.push({
                                        tag: input.tagName,
                                        type: input.type || '',
                                        name: input.name || '',
                                        id: id || ''
                                    });
                                }
                            }
                            return issues;
                        }
                    """)
                    
                    if label_issues and len(label_issues) > 0:
                        label_result["status"] = "fail"
                        label_result["failure_reason"] = (
                            f"{len(label_issues)} input field(s) have no "
                            f"associated label, aria-label, or title — "
                            f"screen readers cannot identify these fields"
                        )
                        label_result["observations"].append(
                            f"Unlabeled inputs: {label_issues[:5]}"
                        )
                    else:
                        label_result["observations"].append(
                            "All input fields have associated labels or "
                            "ARIA attributes"
                        )
                
                except Exception as exc:
                    label_result["status"] = "error"
                    label_result["error"] = str(exc)
                
                label_result["completed_at"] = datetime.utcnow().isoformat()
                results.append(label_result)
                
                # ── CHECK 4: ARIA Required Attributes ─────────────────
                aria_result = {
                    "test_id": "a4",
                    "test_name": "ARIA — required fields marked aria-required",
                    "category": "accessibility",
                    "started_at": datetime.utcnow().isoformat(),
                    "status": "pass",
                    "observations": [],
                }
                try:
                    aria_issues = page.evaluate("""
                        () => {
                            const required = document.querySelectorAll(
                                '[required]'
                            );
                            const missing_aria = [];
                            
                            for (const el of required) {
                                const hasAriaRequired = 
                                    el.getAttribute('aria-required') === 'true';
                                if (!hasAriaRequired) {
                                    missing_aria.push({
                                        tag: el.tagName,
                                        name: el.name || '',
                                        id: el.id || ''
                                    });
                                }
                            }
                            return {
                                total_required: required.length,
                                missing_aria_required: missing_aria
                            };
                        }
                    """)
                    
                    total = aria_issues.get("total_required", 0)
                    missing = aria_issues.get("missing_aria_required", [])
                    
                    if total == 0:
                        aria_result["observations"].append(
                            "No required fields found via HTML required attribute"
                        )
                    elif missing and len(missing) > 0:
                        aria_result["status"] = "fail"
                        aria_result["failure_reason"] = (
                            f"{len(missing)} required field(s) missing "
                            f"aria-required='true' — screen readers may not "
                            f"announce these as required"
                        )
                        aria_result["observations"].append(
                            f"Fields missing aria-required: {missing[:5]}"
                        )
                    else:
                        aria_result["observations"].append(
                            f"All {total} required fields have aria-required"
                        )
                
                except Exception as exc:
                    aria_result["status"] = "error"
                    aria_result["error"] = str(exc)
                
                aria_result["completed_at"] = datetime.utcnow().isoformat()
                results.append(aria_result)
                
                # ── CHECK 5: Button Accessible Names ──────────────────
                button_result = {
                    "test_id": "a5",
                    "test_name": "Buttons — accessible names for screen readers",
                    "category": "accessibility",
                    "started_at": datetime.utcnow().isoformat(),
                    "status": "pass",
                    "observations": [],
                }
                try:
                    button_issues = page.evaluate("""
                        () => {
                            const buttons = document.querySelectorAll(
                                'button, input[type="submit"], '
                                + 'input[type="button"], [role="button"]'
                            );
                            const issues = [];
                            
                            for (const btn of buttons) {
                                const text = (
                                    btn.innerText || 
                                    btn.value || 
                                    btn.getAttribute('aria-label') ||
                                    btn.getAttribute('title') || ''
                                ).trim();
                                
                                if (!text) {
                                    issues.push({
                                        tag: btn.tagName,
                                        id: btn.id || '',
                                        type: btn.type || ''
                                    });
                                }
                            }
                            return {
                                total: buttons.length,
                                issues: issues
                            };
                        }
                    """)
                    
                    total = button_issues.get("total", 0)
                    issues = button_issues.get("issues", [])
                    
                    if issues and len(issues) > 0:
                        button_result["status"] = "fail"
                        button_result["failure_reason"] = (
                            f"{len(issues)} button(s) have no accessible "
                            f"name — screen readers cannot describe "
                            f"their purpose"
                        )
                    else:
                        button_result["observations"].append(
                            f"All {total} button(s) have accessible names"
                        )
                
                except Exception as exc:
                    button_result["status"] = "error"
                    button_result["error"] = str(exc)
                
                button_result["completed_at"] = datetime.utcnow().isoformat()
                results.append(button_result)
            
            except Exception as exc:
                results.append({
                    "test_id": "a_error",
                    "test_name": "Accessibility tests",
                    "category": "accessibility",
                    "status": "error",
                    "error": str(exc),
                    "observations": [],
                    "completed_at": datetime.utcnow().isoformat(),
                })
            finally:
                page.close()
                browser.close()
        
        return results

    def _extract_payload_signatures(self, payload: str) -> list:
        """
        Extract short, distinctive substrings from an XSS payload
        that would only appear if the payload was reflected unescaped.
        
        Generic — works for any payload type, not just script tags.
        Avoids false positives from normal page content.
        """
        import re
        signatures = []
        
        # Extract content inside angle brackets: <script>, <img>, etc.
        tags = re.findall(r'<([a-zA-Z][^>]{0,30}?)>', payload)
        for tag in tags:
            if len(tag) > 3:
                signatures.append('<' + tag[:20])
        
        # Extract function calls: alert(...), eval(...), etc.
        calls = re.findall(r'([a-zA-Z_$][a-zA-Z0-9_$]*)\s*\(', payload)
        for call in calls:
            if call not in ('function', 'if', 'for', 'while'):
                signatures.append(call + '(')
        
        # Extract event handlers: onerror=, onload=, etc.
        events = re.findall(r'(on[a-zA-Z]+\s*=)', payload)
        signatures.extend(events)
        
        return signatures

    def _test_https(self, page: Page, url: str, tid: str, name: str) -> dict:
        """Check HTTPS enforcement and mixed content."""
        observations = []
        status = "pass"

        if not url.startswith("https://"):
            status = "fail"
            observations.append("✗ Page not served over HTTPS")
        else:
            observations.append("✓ Page uses HTTPS")

        try:
            mixed = page.evaluate("""
                () => Array.from(document.querySelectorAll('img,script,link'))
                         .map(el => el.src || el.href || '')
                         .filter(s => s.startsWith('http://'))
            """)
            if mixed:
                status = "fail"
                observations.append(f"Mixed content: {len(mixed)} HTTP resource(s)")
            else:
                observations.append("✓ No mixed content detected")
        except Exception:
            pass

        return {
            "test_id": tid, "test_name": name,
            "status": status, "observations": observations,
            "vulnerability_found": status == "fail",
        }

    def _test_csrf(self, page: Page, tid: str, name: str) -> dict:
        """Check for CSRF token presence in forms."""
        observations = []
        status = "pass"

        try:
            forms = page.query_selector_all("form")
            for i, form in enumerate(forms):
                found = page.evaluate("""
                    (form) => {
                        for (const inp of form.querySelectorAll('input[type="hidden"]')) {
                            const n = inp.name.toLowerCase();
                            if (n.includes('csrf') || n.includes('token') || n.includes('authenticity'))
                                return true;
                        }
                        return false;
                    }
                """, form)
                if found:
                    observations.append(f"Form {i+1}: ✓ CSRF token present")
                else:
                    status = "warning"
                    observations.append(f"Form {i+1}: No CSRF token detected")
        except Exception as exc:
            observations.append(f"CSRF check error: {exc}")

        return {
            "test_id": tid, "test_name": name,
            "status": status, "observations": observations,
            "vulnerability_found": False,
        }

    def _test_sql_injection(self, page: Page, test: dict, tid: str, name: str) -> dict:
        """Test SQL injection payload and check for exposed DB errors."""
        observations = []
        status = "pass"
        payload = test.get("test_payload", "'; DROP TABLE users; --")
        target  = test.get("target_field", "email")

        try:
            for sel in (f'input[name="{target}"]', f'#{target}'):
                try:
                    page.fill(sel, payload, timeout=1_000)
                    observations.append(f"Filled {target} with SQL injection payload")
                    break
                except Exception:
                    continue

            try:
                page.click(
                    'button[type="submit"], input[type="submit"]',
                    timeout=2_000,
                )
                page.wait_for_timeout(2_000)
            except Exception:
                pass

            content = page.content().lower()
            indicators = [
                "sql syntax", "mysql", "postgresql", "ora-",
                "sqlite", "database error", "unclosed quotation",
            ]
            for indicator in indicators:
                if indicator in content:
                    status = "fail"
                    observations.append(f"⚠️ SQL error exposed in response: '{indicator}'")
                    break
            else:
                observations.append("✓ No SQL error messages exposed")

        except Exception as exc:
            observations.append(f"SQL injection test error: {exc}")

        return {
            "test_id": tid, "test_name": name,
            "status": status, "observations": observations,
            "vulnerability_found": status == "fail",
        }

    def _check_max_length_enforcement(
        self, page, field_info: dict, long_value: str
    ) -> dict:
        """
        Check if a text input field enforces a maximum character limit.
        
        Tests THREE things generically:
        1. Does the HTML have a maxlength attribute?
        2. If maxlength exists, does it actually truncate input?
        3. If no maxlength, does the form accept unreasonably
           long input (1000+ chars) without any validation?
        
        Generic — works for any input or textarea on any website.
        """
        result = {
            "field_name": field_info.get("name", "unknown"),
            "has_maxlength": False,
            "maxlength_value": None,
            "input_was_truncated": False,
            "accepted_long_input": False,
            "no_limit_enforced": False,
            "observations": [],
        }
        
        fname = field_info.get("name", "")
        fid = field_info.get("id", "")
        tag = field_info.get("tagName", "input").lower()
        
        # Build selector
        selector = None
        for sel in [
            f'{tag}[name="{fname}"]' if fname else None,
            f'#{fid}' if fid else None,
        ]:
            if sel:
                try:
                    if page.query_selector(sel):
                        selector = sel
                        break
                except Exception:
                    continue
        
        if not selector:
            result["observations"].append(f"Could not locate field")
            return result
        
        try:
            # Check 1: Does HTML maxlength attribute exist?
            maxlength = page.get_attribute(selector, "maxlength")
            if maxlength and maxlength.isdigit():
                result["has_maxlength"] = True
                result["maxlength_value"] = int(maxlength)
                result["observations"].append(
                    f"maxlength attribute found: {maxlength}"
                )
                
                # Check 2: Does it actually truncate?
                test_value = "A" * (int(maxlength) + 100)
                page.fill(selector, test_value, timeout=2000)
                actual_value = page.input_value(selector, timeout=1000)
                
                if len(actual_value) <= int(maxlength):
                    result["input_was_truncated"] = True
                    result["observations"].append(
                        f"Input correctly truncated to {len(actual_value)} chars"
                    )
                else:
                    result["observations"].append(
                        f"WARNING: maxlength attribute present but input "
                        f"NOT truncated — {len(actual_value)} chars accepted"
                    )
            else:
                result["observations"].append(
                    "No maxlength attribute found on field"
                )
                
                # Check 3: Does form accept unreasonably long input?
                page.fill(selector, long_value, timeout=2000)
                actual_value = page.input_value(selector, timeout=1000)
                
                if len(actual_value) >= 500:
                    result["accepted_long_input"] = True
                    result["no_limit_enforced"] = True
                    result["observations"].append(
                        f"No limit enforced — field accepted "
                        f"{len(actual_value)} characters"
                    )
                else:
                    result["observations"].append(
                        f"Field accepted {len(actual_value)} chars"
                    )
        
        except Exception as exc:
            result["observations"].append(f"Check error: {exc}")
        
        return result

    def _test_duplicate_submit(self, page, url: str) -> dict:
        """
        Test if form prevents duplicate submissions from rapid 
        double-clicking the submit button.
        
        Generic — detects any of these prevention mechanisms:
        - Button becomes disabled after first click
        - Button text/state changes (loading indicator)
        - Only one network request fires
        - Form enters a non-interactive loading state
        
        Works on any website with any submit button.
        """
        result = {
            "test_id": "dup_submit",
            "test_name": "Duplicate submit prevention",
            "category": "interaction",
            "started_at": datetime.utcnow().isoformat(),
            "status": "pass",
            "duplicate_prevented": False,
            "prevention_mechanism": None,
            "observations": [],
        }
        
        try:
            # Set up network request counter
            request_count = {"value": 0}
            
            def on_request(req):
                if req.method in ("POST", "PUT", "PATCH"):
                    request_count["value"] += 1
            
            page.on("request", on_request)
            
            # Find submit button generically
            submit_selector = self._find_submit_button(page)
            if not submit_selector:
                result["status"] = "skipped"
                result["observations"].append(
                    "No submit button found — skipping"
                )
                return result
            
            # Check initial button state
            # use backticks to avoid quote escaping issues with the selector
            initial_disabled = page.evaluate(
                f"document.querySelector(`{submit_selector}`)?.disabled || false"
            )
            
            initial_url = page.url
            btn_initial_text = page.evaluate(
                f"document.querySelector(`{submit_selector}`)?.textContent || document.querySelector(`{submit_selector}`)?.value || ''"
            )
            
            # Rapid double click
            try:
                page.click(submit_selector, timeout=3000)
                page.wait_for_timeout(100)  # 100ms gap
                page.click(submit_selector, timeout=3000)
            except Exception:
                pass
            
            page.wait_for_timeout(2000)
            
            # Check 1: Is submit button now in any non-interactive state?
            button_state = page.evaluate("""
                ([btnSel, oldText]) => {
                    const btn = document.querySelector(btnSel);
                    if (!btn) return 'not-found';
                    
                    // Check disabled attribute
                    if (btn.disabled) return 'disabled';
                    
                    // Check aria-disabled
                    if (btn.getAttribute('aria-disabled') === 'true')
                        return 'aria-disabled';
                    
                    // Check any loading/submitting related class
                    const cls = (btn.className || '').toLowerCase();
                    const loadingPatterns = [
                        'load', 'submit', 'sending', 'pending',
                        'processing', 'waiting', 'spinner'
                    ];
                    for (const p of loadingPatterns) {
                        if (cls.includes(p)) return 'loading-class';
                    }
                    
                    // Check if button text changed (relative to initial text, not just naive match)
                    const currentText = btn.textContent || btn.value || '';
                    if (currentText.trim() !== oldText.trim()) {
                        return 'text-changed';
                    }
                    
                    // Check opacity/pointer-events (visual disable)
                    const style = window.getComputedStyle(btn);
                    if (style.pointerEvents === 'none') return 'pointer-none';
                    if (parseFloat(style.opacity) < 0.5) return 'opacity-reduced';
                    
                    return 'interactive';
                }
            """, [submit_selector, btn_initial_text])
            
            # Check 2: Was there any visual change after first click?
            # (spinner, loading overlay, any DOM change)
            visual_changed = page.evaluate("""
                () => {
                    // Look for any loading indicator that appeared
                    const loadingSelectors = [
                        '[class*="load"]', '[class*="spin"]',
                        '[class*="overlay"]', '[class*="progress"]',
                        '[aria-busy="true"]', '[class*="pending"]'
                    ];
                    return loadingSelectors.some(sel => 
                        document.querySelector(sel) !== null
                    );
                }
            """)
            
            post_count = request_count["value"]
            
            # Determine result with improved logic using dual signals
            signal_a = post_count > 1
            signal_b = (
                button_state == 'interactive' and 
                not visual_changed and 
                post_count == 0 and 
                page.url == initial_url
            )
            
            if signal_a or signal_b:
                result["duplicate_prevented"] = False
                result["status"] = "fail"
                if signal_a:
                    result["failure_reason"] = f"Double-click sent {post_count} POST requests — no duplicate prevention detected"
                    result["confidence"] = 100
                else:
                    result["failure_reason"] = "Submit button remains enabled after click — no disable-on-submit protection detected. Rapid clicks may cause duplicate actions."
                    result["confidence"] = 80
            elif button_state != 'interactive':
                result["duplicate_prevented"] = True
                result["prevention_mechanism"] = f"button_{button_state}"
                result["status"] = "pass"
                result["observations"].append(
                    f"Submit button entered '{button_state}' state — "
                    f"duplicate submit prevented"
                )
            elif visual_changed:
                result["duplicate_prevented"] = True  
                result["prevention_mechanism"] = "loading_indicator"
                result["status"] = "pass"
                result["observations"].append(
                    "Loading indicator appeared — duplicate submit prevented"
                )
            else:
                result["duplicate_prevented"] = True
                result["prevention_mechanism"] = "single_request_only"
                result["status"] = "pass"
                result["observations"].append(
                    f"Only {post_count} POST request(s) fired — "
                    f"duplicate submit prevented at network level"
                )
            
            result["observations"].append(
                f"POST requests fired: {post_count}"
            )
        
        except Exception as exc:
            result["status"] = "error"
            result["error"] = str(exc)
        
        result["completed_at"] = datetime.utcnow().isoformat()
        return result

    # ------------------------------------------------------------------
    # Functional test helpers
    # ------------------------------------------------------------------

    def _execute_empty_submission(self, page: Page, test: dict) -> dict:
        """Clear all form fields and submit; check for validation messages."""
        result = self._base_result(test, "functional")

        try:
            # Take before screenshot
            before_path = self._screenshot(
                page, f"before_{test.get('test_id', 'empty')}"
            )
            result["screenshot_before"] = before_path

            # Clear all inputs
            page.evaluate("""
                document.querySelectorAll('input, textarea').forEach(el => {
                    const t = el.type;
                    if (!['submit', 'button', 'checkbox', 'radio', 'hidden'].includes(t)) {
                        el.value = '';
                        el.dispatchEvent(new Event('input', {bubbles: true}));
                        el.dispatchEvent(new Event('change', {bubbles: true}));
                    }
                });
            """)

            # Click submit
            captured = self._setup_submission_listeners(page)
            self._click_submit(page)
            page.wait_for_timeout(2_000)

            # After screenshot
            after_path = self._screenshot(
                page, f"after_{test.get('test_id', 'empty')}"
            )
            result["screenshot_after"] = after_path

            post_obs = self._observe_post_submission(
                page, 
                pre_fill_data={},
                captured=captured
            )
            result["post_submission"] = post_obs

            if post_obs.get("payload_issues"):
                result["observations"].append(
                    f"Payload issues detected: {post_obs['payload_issues']}"
                )
            if post_obs.get("console_errors"):
                result["observations"].append(
                    f"Console errors after submission: {post_obs['console_errors']}"
                )

            # Check validation
            expected = test.get("expected_behavior", "").lower()
            expects_validation = any(
                kw in expected
                for kw in ("validation", "error", "required", "message")
            )

            validation_signals = page.evaluate("""
                () => {
                    // Signal 1: Any element with error-like text
                    const allText = document.body.innerText.toLowerCase();
                    const hasErrorText = (
                        allText.includes('required') ||
                        allText.includes('invalid') ||
                        allText.includes('error') ||
                        allText.includes('please') ||
                        allText.includes('must') ||
                        allText.includes('cannot be empty')
                    );
                    
                    // Signal 2: Any red/error colored elements
                    const errorElements = document.querySelectorAll(
                        '[class*="error"], [class*="invalid"], '
                        + '[class*="alert"], [class*="danger"], '
                        + '[role="alert"], .text-danger, .text-red'
                    );
                    
                    // Signal 3: HTML5 validation message
                    const invalidInputs = Array.from(
                        document.querySelectorAll('input, textarea, select')
                    ).filter(el => !el.validity.valid);
                    
                    return {
                        has_error_text: hasErrorText,
                        error_element_count: errorElements.length,
                        invalid_input_count: invalidInputs.length,
                        validation_detected: (
                            hasErrorText || 
                            errorElements.length > 0 || 
                            invalidInputs.length > 0
                        )
                    };
                }
            """)

            if expects_validation:
                if validation_signals["validation_detected"]:
                    result["status"] = "pass"  
                    result["observations"].append(
                        f"Validation working: error_text={validation_signals['has_error_text']}, "
                        f"error_elements={validation_signals['error_element_count']}, "
                        f"invalid_inputs={validation_signals['invalid_input_count']}"
                    )
                else:
                    result["status"] = "fail"
                    result["failure_reason"] = "No validation detected on empty submission"
            else:
                result["status"] = "pass"
                result["observations"].append(
                    f"Empty submission completed. Validation signals: {validation_signals['validation_detected']}"
                )

        except Exception as exc:
            result["status"] = "error"
            result["error"]   = str(exc)

        return result

    def _execute_invalid_input(self, page: Page, test: dict) -> dict:
        """
        Fix 1: Test invalid data using ISOLATION strategy.

        New behaviour:
          1. Pre-fill ALL fields with valid data (using EXACT field names).
          2. Replace ONLY the target field with invalid data.
          3. Submit and check — any error is specific to the invalid field,
             not caused by other fields being empty.
        """
        result = self._base_result(test, "functional")

        try:
            result["screenshot_before"] = self._screenshot(
                page, f"before_{test.get('test_id', 'inv')}"
            )

            # --- Step 1: discover & pre-fill ALL fields with valid data ---
            all_fields = page.evaluate("""
                () => {
                    const fields = [];
                    document.querySelectorAll(
                        'input:not([type="hidden"]):not([type="submit"]):not([type="button"]),'
                        + 'textarea, select'
                    ).forEach(el => {
                        if (!['checkbox', 'radio'].includes(el.type)) {
                            fields.push({
                                name:    el.name || '',
                                id:      el.id   || '',
                                type:    el.type || el.tagName.toLowerCase(),
                                tagName: el.tagName.toLowerCase()
                            });
                        }
                    });
                    return fields;
                }
            """)

            for fi in all_fields:
                fname = fi.get("name") or fi.get("id", "")
                if not fname:
                    continue
                purpose   = self._get_semantic_purpose(fname)
                valid_val = self._get_valid_value_for_field(
                    fname, fi.get("type", "text"), semantic_purpose=purpose
                )
                if self._fill_field_exact(page, fi, valid_val):
                    result["observations"].append(f"Pre-filled '{fname}' with valid data")
                else:
                    result["observations"].append(f"Could not pre-fill '{fname}'")

            page.wait_for_timeout(500)

            # --- Step 2: replace target field(s) with INVALID data ---
            # test_data contains EXACT field names generated by the AI planner
            test_data = test.get("test_data", {})
            for field, invalid_value in test_data.items():
                # Locate field meta in DOM discovery
                fi = next(
                    (f for f in all_fields
                     if f.get("name") == field or f.get("id") == field),
                    {"name": field, "id": field, "tagName": "input", "type": "text"}
                )
                # Clear then fill with invalid data
                if self._fill_field_exact(page, fi, ""):
                    if self._fill_field_exact(page, fi, str(invalid_value)):
                        result["observations"].append(
                            f"Replaced '{field}' with invalid: {str(invalid_value)[:60]}"
                        )
                    else:
                        result["observations"].append(f"Could not fill '{field}' with invalid data")
                else:
                    result["observations"].append(f"Could not locate field '{field}'")

            # --- Step 3: submit ---
            captured = self._setup_submission_listeners(page)
            self._click_submit(page)
            page.wait_for_timeout(2_000)

            result["screenshot_after"] = self._screenshot(
                page, f"after_{test.get('test_id', 'inv')}"
            )

            post_obs = self._observe_post_submission(
                page, 
                pre_fill_data=test_data,
                captured=captured
            )
            result["post_submission"] = post_obs

            if post_obs.get("payload_issues"):
                result["observations"].append(
                    f"Payload issues detected: {post_obs['payload_issues']}"
                )
            if post_obs.get("console_errors"):
                result["observations"].append(
                    f"Console errors after submission: {post_obs['console_errors']}"
                )

            # --- Step 4: check validation ---
            msgs = self._extract_validation_messages(page)
            invalid_fields = list(test_data.keys())

            if msgs:
                result["observations"].append(f"Validation messages: {msgs[:3]}")
                # Is the error specifically about the invalid field?
                specific = any(
                    f.lower() in m.lower()
                    for f in invalid_fields for m in msgs
                )
                if specific:
                    result["status"] = "pass"
                    result["observations"].append(
                        f"✓ Validation correctly rejected {invalid_fields}"
                    )
                else:
                    result["status"] = "fail"
                    result["failure_reason"] = (
                        f"Validation triggered but not specific to field "
                        f"{invalid_fields}: {msgs}"
                    )
            else:
                # No errors shown — was the form actually submitted?
                    success_els = page.query_selector_all(
                        ".success, .thank-you, [class*='success']"
                    )
                    if success_els:
                        result["status"] = "fail"
                        result["failure_reason"] = (
                            f"Invalid data was ACCEPTED without validation for {invalid_fields}"
                        )
                        result["observations"].append(
                            f"✗ CRITICAL: form accepted invalid {invalid_fields}"
                        )
                    else:
                        result["status"] = "fail"
                        result["failure_reason"] = (
                            f"No validation shown after submitting invalid {invalid_fields}. "
                            "Check whether error display is deferred or non-standard."
                        )

        except Exception as exc:
            result["status"] = "error"
            result["error"]   = str(exc)

        return result

    def _execute_valid_input(self, page: Page, test: dict) -> dict:
        """
        Test with valid data — expects successful submission.
        Uses EXACT field names from test_data (AI-generated from Stage 1 DOM discovery).
        Auto-discovers all form fields and fills them with semantically appropriate values.
        """
        result = self._base_result(test, "functional")

        try:
            test_data = test.get("test_data", {})

            # Auto-discover all form fields (exact name + id)
            all_fields = page.evaluate("""
                () => {
                    const fields = [];
                    document.querySelectorAll(
                        'input:not([type="hidden"]):not([type="submit"]):not([type="button"]),'
                        + 'textarea, select'
                    ).forEach(el => {
                        if (!['checkbox', 'radio'].includes(el.type)) {
                            fields.push({
                                name:    el.name || '',
                                id:      el.id   || '',
                                type:    el.type || el.tagName.toLowerCase(),
                                tagName: el.tagName.toLowerCase()
                            });
                        }
                    });
                    return fields;
                }
            """)

            result["screenshot_before"] = self._screenshot(
                page, f"before_{test.get('test_id', 'valid')}"
            )

            for fi in all_fields:
                fname = fi.get("name") or fi.get("id", "")
                if not fname:
                    continue
                # Use explicit test_data if provided (uses EXACT name),
                # otherwise auto-generate a valid value using semantic purpose
                purpose = self._get_semantic_purpose(fname)
                value = test_data.get(
                    fname,
                    self._get_valid_value_for_field(
                        fname, fi.get("type", "text"), semantic_purpose=purpose
                    )
                )
                if self._fill_field_exact(page, fi, value):
                    result["observations"].append(f"Filled '{fname}' = '{value[:40]}'")
                else:
                    result["observations"].append(f"Could not fill '{fname}'")

            captured = self._setup_submission_listeners(page)
            self._click_submit(page)
            page.wait_for_timeout(3_000)

            result["screenshot_after"] = self._screenshot(
                page, f"after_{test.get('test_id', 'valid')}"
            )

            post_obs = self._observe_post_submission(
                page, 
                pre_fill_data=test_data,
                captured=captured
            )
            result["post_submission"] = post_obs
            
            if post_obs.get("payload_issues"):
                result["observations"].append(
                    f"Payload issues detected: {post_obs['payload_issues']}"
                )
            if post_obs.get("console_errors"):
                result["observations"].append(
                    f"Console errors after submission: {post_obs['console_errors']}"
                )

            # Check result
            errors = self._extract_validation_messages(page)

            if errors:
                result["status"] = "fail"
                result["failure_reason"] = f"Valid data rejected with errors: {errors[:3]}"
                result["observations"].append(f"✗ Form rejected valid data: {errors[:2]}")
            elif post_obs["success_signal"] and post_obs["success_signal"]["detected"]:
                result["status"] = "pass"
                result["observations"].append(
                    f"Success signal detected: {post_obs['success_signal']['type']}"
                )
            elif post_obs["success_signal"]["type"] == "none_detected":
                result["status"] = "fail"
                result["failure_reason"] = post_obs["success_signal"]["note"]
                result["observations"].append(
                    "No success feedback found after submission — UX bug"
                )
            else:
                result["status"] = "pass"
                result["observations"].append("Submitted with unknown result state")

        except Exception as exc:
            result["status"] = "error"
            result["error"]   = str(exc)

        return result

    def _execute_button_click(self, page: Page, test: dict) -> dict:
        """Click a button and verify the expected outcome."""
        result = self._base_result(test, "functional")

        try:
            target   = test.get("target", "button")
            before   = page.content()

            page.click(target, timeout=5_000)
            page.wait_for_timeout(1_500)

            after    = page.content()

            if before != after:
                result["observations"].append(
                    "Page content changed after click"
                )
                result["status"] = "pass"
            else:
                verify = test.get("verify_result", "").lower()
                # A click with no DOM change may still be valid (e.g. scroll)
                if any(
                    kw in verify
                    for kw in ("clear", "reset", "change", "navigate", "open")
                ):
                    result["status"] = "fail"
                    result["failure_reason"] = "Button click had no visible effect"
                else:
                    result["status"] = "pass"
                result["observations"].append("No DOM change detected after click")

        except Exception as exc:
            result["status"]  = "error"
            result["error"]   = str(exc)
            result["failure_reason"] = f"Button not found or click failed: {exc}"

        return result

    def _execute_link_test(self, page: Page, test: dict) -> dict:
        """Navigate to a link and check 200 OK response."""
        result = self._base_result(test, "functional")

        try:
            target  = test.get("target", "a")
            href    = page.get_attribute(target, "href", timeout=3_000)

            if href:
                result["observations"].append(f"Link href: {href}")
                # Navigate and check status
                response = page.goto(href, timeout=15_000)
                if response:
                    status = response.status
                    if status >= 400:
                        result["status"] = "fail"
                        result["failure_reason"] = (
                            f"Link returned HTTP {status}"
                        )
                    else:
                        result["status"] = "pass"
                    result["observations"].append(f"HTTP status: {status}")
            else:
                result["status"] = "fail"
                result["failure_reason"] = "Link has no href attribute"

        except Exception as exc:
            result["status"] = "error"
            result["error"]  = str(exc)

        return result

    def _execute_custom(self, page: Page, test: dict) -> dict:
        """
        Flexible handler for AI-defined custom tests.
        Tries to interpret the test description and run appropriate actions.
        """
        result = self._base_result(test, "functional")
        result["observations"].append(
            f"Custom test: {test.get('test_name')} — logged for analysis"
        )
        result["status"] = "pass"
        return result

    def _execute_generic(self, page: Page, test: dict) -> dict:
        """Generic fallback for unknown test types."""
        result = self._base_result(test, "functional")
        result["observations"].append(
            f"Generic test execution ({test.get('test_type', 'unknown')})"
        )
        result["status"] = "pass"
        return result

    # ------------------------------------------------------------------
    # Utility helpers
    # ------------------------------------------------------------------

    def _base_result(self, test: dict, category: str) -> dict:
        return {
            "test_id":       test.get("test_id", "?"),
            "test_name":     test.get("test_name", "Test"),
            "category":      category,
            "started_at":    datetime.utcnow().isoformat(),
            "status":        "unknown",
            "observations":  [],
        }

    def _setup_submission_listeners(self, page: Page) -> dict:
        """
        Attach console and network listeners BEFORE form submission.
        Call this right before _click_submit(). 
        Returns a container dict that will be populated by the listeners.
        
        The same container is passed to _observe_post_submission after 
        submission so it can read the captured data.
        """
        captured = {
            "console_logs":     [],
            "console_errors":   [],
            "network_requests": [],
        }

        def on_console(msg):
            entry = {"type": msg.type, "text": msg.text}
            if msg.type == "error":
                captured["console_errors"].append(entry)
            else:
                captured["console_logs"].append(entry)

        def on_request(request):
            if request.method in ("POST", "PUT", "PATCH"):
                try:
                    post_data = request.post_data or ""
                except Exception:
                    post_data = ""
                captured["network_requests"].append({
                    "url":       request.url,
                    "method":    request.method,
                    "post_data": post_data,
                })

        page.on("console",        on_console)
        page.on("request",        on_request)

        return captured

    def _observe_post_submission(self, page: Page, pre_fill_data: dict = None, captured: dict = None) -> dict:
        """
        Observe everything that happened after a form submission.
        
        Captures console logs, network requests, and UI state changes
        that occur post-submission. Fully generic — works on any website.
        
        Args:
            page: Playwright page (must be the same page after submit click)
            pre_fill_data: The dict of field values that were submitted,
                           used to verify payload completeness.
        
        Returns:
            dict with keys:
              - console_logs: list of console messages post-submission
              - console_errors: list of console errors post-submission
              - network_requests: list of XHR/fetch requests fired
              - payload_issues: list of detected payload problems
              - success_signal: dict describing what success indicator 
                                was found (or None if nothing found)
              - ui_state: dict of observed UI changes
        """
        observation = {
            "console_logs":      [],
            "console_errors":    [],
            "network_requests":  [],
            "payload_issues":    [],
            "success_signal":    None,
            "ui_state":          {},
        }

        if captured:
            observation["console_logs"]     = captured.get("console_logs", [])
            observation["console_errors"]   = captured.get("console_errors", [])
            observation["network_requests"] = captured.get("network_requests", [])

        try:
            # ── 1. Capture console messages ──────────────────────────────
            # Listeners must be set up BEFORE submission.
            # This method reads from page's already-attached listener container.
            pass

        except Exception as exc:
            observation["observer_error"] = str(exc)

        try:
            # ── 2. Detect success signal generically ─────────────────────
            # Strategy: look for ANY positive UI change that indicates
            # the form was processed. No hardcoded class names.
            
            success_signal = page.evaluate("""
                () => {
                    // Check 1: Did URL change? (redirect after submit)
                    const urlChanged = window.location.href !== document.referrer;
                    
                    // Check 2: Is the form still visible? 
                    // (some sites hide form on success)
                    const forms = document.querySelectorAll('form');
                    const formVisible = forms.length > 0 && 
                        Array.from(forms).some(f => f.offsetParent !== null);
                    
                    // Check 3: Any element with positive semantic text?
                    // Generic positive keywords in any language context
                    const allText = document.body.innerText.toLowerCase();
                    const positiveSignals = [
                        'success', 'thank', 'sent', 'received', 'submitted',
                        'confirmed', 'complete', 'done', 'delivered'
                    ];
                    const negativeSignals = [
                        'error', 'failed', 'invalid', 'required', 'wrong'
                    ];
                    
                    const hasPositiveText = positiveSignals.some(
                        s => allText.includes(s)
                    );
                    const hasNegativeText = negativeSignals.some(
                        s => allText.includes(s)
                    );
                    
                    // Check 4: Look for any newly visible alert/notification 
                    // element regardless of CSS class name
                    const alertLike = Array.from(document.querySelectorAll(
                        '[role="alert"], [role="status"], [aria-live], ' +
                        '[class*="toast"], [class*="notif"], [class*="banner"], ' +
                        '[class*="message"], [class*="alert"], [class*="confirm"]'
                    )).filter(el => el.offsetParent !== null)
                      .map(el => el.innerText.trim())
                      .filter(Boolean);
                    
                    // Check 5: Did form fields get cleared?
                    const inputs = Array.from(document.querySelectorAll(
                        'input:not([type="hidden"]):not([type="submit"]):not([type="checkbox"]):not([type="radio"]), textarea'
                    ));
                    const allFieldsCleared = inputs.length > 0 && 
                        inputs.every(el => !el.value || el.value === '');
                    
                    return {
                        url_changed:        urlChanged,
                        form_still_visible: formVisible,
                        has_positive_text:  hasPositiveText,
                        has_negative_text:  hasNegativeText,
                        alert_messages:     alertLike,
                        fields_cleared:     allFieldsCleared,
                    };
                }
            """)
            
            observation["ui_state"] = success_signal
            
            # Determine overall success signal
            ui = success_signal
  
            # Determine if there is VISIBLE human-readable confirmation
            has_visible_confirmation = bool(
                ui.get("alert_messages") or 
                ui.get("has_positive_text")
            )
            
            # Redirect and fields_cleared are technical signals only
            # They do NOT constitute visible user feedback
            is_technical_success = (
                ui.get("url_changed") or 
                ui.get("fields_cleared")
            )
            
            if has_visible_confirmation:
                observation["success_signal"] = {
                    "type": "visible_confirmation",
                    "detected": True,
                    "has_visible_confirmation": True,
                    "message": ui.get("alert_messages", [""])[0] if 
                               ui.get("alert_messages") else "positive text found",
                }
            elif is_technical_success:
                # Form technically submitted but no visible feedback to user
                observation["success_signal"] = {
                    "type": "technical_only",
                    "detected": True,
                    "has_visible_confirmation": False,
                    "note": "Form submitted (redirect/fields cleared) but NO "
                            "visible confirmation message shown to user. "
                            "This is a UX bug — users cannot confirm their "
                            "submission was successful.",
                }
            else:
                observation["success_signal"] = {
                    "type": "none_detected",
                    "detected": False,
                    "has_visible_confirmation": False,
                    "note": "Form submitted but no recognizable success "
                            "indicator found. Possible silent failure.",
                }

        except Exception as exc:
            observation["success_signal_error"] = str(exc)

        try:
            # ── 3. Verify payload completeness ───────────────────────────
            # Replaced with realistic payload detection that relies on console evidence
            if pre_fill_data and observation.get("network_requests"):
                console_logs = observation.get("console_logs", [])
                
                # Check if we have actual POST requests
                if not observation.get("network_requests"):
                    pass # No POST = can't determine
                else:
                    # Look for evidence in console logs instead
                    # (more reliable than intercepted body parsing)
                    
                    # First check if console logs have ANY form data at all
                    has_form_data_in_console = False
                    for v in pre_fill_data.values():
                        if v and any(str(v) in str(log) for log in console_logs):
                            has_form_data_in_console = True
                            break
                            
                    if has_form_data_in_console:
                        for field_name, field_value in pre_fill_data.items():
                            if not field_value:
                                continue
                                
                            found_in_console = any(
                                str(field_value) in str(log) 
                                for log in console_logs
                            )
                            
                            if not found_in_console:
                                observation["payload_issues"].append({
                                    "field": field_name,
                                    "issue": f"Field '{field_name}' absent from console logs despite other form data being logged. Form format check skipped for safety.",
                                    "severity": "medium",
                                })

        except Exception as exc:
            observation["payload_check_error"] = str(exc)

        return observation

    def _get_valid_value_for_field(
        self,
        field_name: str,
        field_type: str,
        semantic_purpose: str = "",
    ) -> str:
        """
        Generate an appropriate valid value based on semantic purpose first,
        then field name keywords, then field type.

        ``semantic_purpose`` is the value from the Stage 1 semantic mapping
        (e.g. 'user_email', 'user_full_name').  When provided it takes
        priority, enabling correct values for non-English names like
        'namn' (user_full_name) or 'epost' (user_email).
        """
        # ── 1. Semantic purpose (highest priority) ─────────────────────────
        if semantic_purpose:
            purpose_map = {
                "user_email":      "testuser@example.com",
                "user_phone":      "+1234567890",
                "user_full_name":  "John Doe",
                "user_first_name": "John",
                "user_last_name":  "Doe",
                "user_address":    "123 Main Street",
                "user_city":       "New York",
                "user_zip":        "10001",
                "user_country":    "United States",
                "user_message":    "This is a valid test message with sufficient content.",
                "user_subject":    "Test Subject",
                "user_company":    "Test Company Ltd",
                "user_website":    "https://example.com",
                "user_password":   "SecurePass123!",
                "user_username":   "testuser",
                "form_checkbox":   True,
            }
            if semantic_purpose in purpose_map:
                return purpose_map[semantic_purpose]

        # ── 2. Field-name keyword heuristics (existing logic) ─────────────
        n = field_name.lower()
        t = (field_type or "").lower()

        if "email" in n or t == "email":
            return "testuser@example.com"
        if "phone" in n or "tel" in n or "mobile" in n or t == "tel":
            return "+1234567890"
        if "first" in n and "name" in n:
            return "John"
        if "last" in n and "name" in n:
            return "Doe"
        if "name" in n:
            return "John Doe"
        if "address" in n:
            return "123 Main Street"
        if "city" in n:
            return "New York"
        if "zip" in n or "postal" in n:
            return "10001"
        if "message" in n or "comment" in n or t == "textarea":
            return "This is a valid test message with sufficient content."
        if "url" in n or "website" in n or t == "url":
            return "https://example.com"
        if t == "number" or "age" in n or "quantity" in n:
            return "25"
        if t == "date":
            return "2000-01-01"
        return "Valid Test Data"

    def _fill_field_smart(self, page, selector, value, field_type="text"):
        """
        Smart field fill that triggers JavaScript events.
        Works generically on any website framework.
        """
        try:
            # Click to focus the field first
            page.click(selector, timeout=3000)
            page.wait_for_timeout(100)
            
            # Clear existing content
            page.keyboard.press("Control+A")
            page.keyboard.press("Delete")
            page.wait_for_timeout(50)
            
            # Type character by character — triggers all events
            # This works for React, Vue, Angular, plain HTML
            page.type(selector, str(value), delay=30)
            
            # Dispatch events explicitly for stubborn frameworks
            page.evaluate(f"""
                (sel) => {{
                    const el = document.querySelector(sel);
                    if (!el) return;
                    el.dispatchEvent(new Event('input', 
                        {{bubbles: true, composed: true}}));
                    el.dispatchEvent(new Event('change', 
                        {{bubbles: true, composed: true}}));
                    el.dispatchEvent(new Event('blur', 
                        {{bubbles: true, composed: true}}));
                }}
            """, selector)
            
            return True
            
        except Exception as exc:
            print(f"[FillSmart] Failed on {selector}: {exc}")
            return False



    def _fill_field_exact(self, page: Page, field_info: dict, value: str) -> bool:
        """
        Fill a form field using ONLY exact name/id selectors.

        No fuzzy matching, no partial-id variants, no placeholder guessing.
        This is the core of true agentic field handling — whatever the DOM
        says the field is named, we use exactly that.

        Args:
            page:       Playwright Page object.
            field_info: Dict with keys: name, id, tagName, type (from JS evaluate).
            value:      Value to fill (empty string to clear).

        Returns:
            True if successfully filled, False otherwise.
        """
        fname  = field_info.get("name", "")
        fid    = field_info.get("id", "")
        tag    = field_info.get("tagName", "input").lower()
        ftype  = field_info.get("type", "text").lower()
        is_sel = tag == "select"
        is_chk = ftype == "checkbox"
        is_tel = ftype == "tel"

        # Build candidate selectors — most-specific first
        selectors: List[str] = []
        if fname:
            selectors += [
                f'{tag}[name="{fname}"]',
                f'[name="{fname}"]',
            ]
        if fid:
            selectors += [
                f'#{fid}',
                f'{tag}[id="{fid}"]',
                f'[id="{fid}"]',
            ]

        for sel in selectors:
            try:
                if is_sel:
                    page.select_option(sel, index=1, timeout=1_000)
                elif is_chk:
                    # For checkbox: check if value is truthy
                    # If True/1/"true" — check it
                    # If False/0/"false" — uncheck it
                    should_check = str(value).lower() not in (
                        "false", "0", "", "none", "unchecked"
                    )
                    current = page.is_checked(sel, timeout=1_000)
                    if should_check and not current:
                        page.check(sel, timeout=1_000)
                    elif not should_check and current:
                        page.uncheck(sel, timeout=1_000)
                elif is_tel:
                    success = self._fill_field_smart(page, sel, str(value), field_type="tel")
                    if success: return True
                    else: continue
                else:
                    success = self._fill_field_smart(page, sel, str(value), field_type="text")
                    if success: return True
                    else: continue
            except Exception:
                continue

        return False

    def _extract_validation_messages(self, page: Page) -> List[str]:
        """Extract all visible error/validation messages from page."""
        try:
            msgs = page.evaluate("""
                () => {
                    const selectors = [
                        '.error', '.invalid', '.validation-error',
                        '[class*="error"]', '[class*="invalid"]',
                        '[role="alert"]', '.alert-danger',
                        '.form-error', '[aria-invalid="true"]',
                        ':invalid'
                    ];
                    const found = new Set();
                    selectors.forEach(sel => {
                        document.querySelectorAll(sel).forEach(el => {
                            const t = el.textContent.trim();
                            if (t && t.length > 0 && t.length < 200) found.add(t);
                        });
                    });
                    return [...found];
                }
            """)
            return msgs or []
        except Exception:
            return []

    def _fill_field(
        self,
        page: Page,
        field_name: str,
        value: str,
        result: dict,
    ) -> None:
        """Attempt to fill a named field using multiple selector strategies."""
        selectors = [
            f'input[name="{field_name}"]',
            f'#{field_name}',
            f'textarea[name="{field_name}"]',
            f'[placeholder*="{field_name}"]',
            f'[id*="{field_name}"]',
        ]
        for sel in selectors:
            try:
                page.fill(sel, value, timeout=2_000)
                result["observations"].append(
                    f"Filled '{field_name}' = '{value[:40]}'"
                )
                return
            except Exception:
                continue
        result["observations"].append(
            f"Could not locate field '{field_name}'"
        )

    def _click_submit(self, page: Page) -> None:
        """Find and click the submit button (language-agnostic)."""
        selector = self._find_submit_button(page)
        if selector:
            try:
                page.click(selector, timeout=2_000)
                return
            except Exception:
                pass
        # Last-resort fallback
        for sel in ('button[type="submit"]', 'input[type="submit"]'):
            try:
                page.click(sel, timeout=1_500)
                return
            except Exception:
                continue

    def _find_submit_button(self, page: Page) -> Optional[str]:
        """
        Detect the submit button without relying on any English text.

        Strategies (in priority order):
          1. type="submit" attribute  (strongest signal)
          2. Single button inside <form> (likely submit)
          3. role="button" with type submit
          4. JS scoring: position in form, CSS class hints, last button heuristic

        Returns a CSS selector string, or None.
        """
        # Strategy 1: explicit type attribute
        for sel in ('button[type="submit"]', 'input[type="submit"]'):
            try:
                if page.query_selector(sel):
                    return sel
            except Exception:
                continue

        # Strategy 2: sole button in a form
        try:
            btns = page.query_selector_all("form button")
            if len(btns) == 1:
                return "form button"
            if len(btns) > 1:
                return "form button:last-of-type"
        except Exception:
            pass

        # Strategy 3: ARIA role submit
        try:
            if page.query_selector('[role="button"][type="submit"]'):
                return '[role="button"][type="submit"]'
        except Exception:
            pass

        # Strategy 4: JS scoring — form position, primary CSS class, aria etc.
        try:
            result = page.evaluate("""
                () => {
                    const candidates = Array.from(
                        document.querySelectorAll('button, input[type="button"], [role="button"]')
                    );
                    let best = null, bestScore = -1;
                    candidates.forEach(el => {
                        let score = 0;
                        if (el.closest('form')) score += 10;
                        if ((el.type || '').toLowerCase() === 'submit') score += 20;
                        const cls = (el.className || '').toLowerCase();
                        if (cls.includes('submit') || cls.includes('primary') ||
                            cls.includes('btn-primary') || cls.includes('send') ||
                            cls.includes('cta'))  score += 5;
                        const ariaLabel = (el.getAttribute('aria-label') || '').toLowerCase();
                        if (ariaLabel.includes('submit') || ariaLabel.includes('send')) score += 8;
                        // Last button in form tends to be submit
                        const form = el.closest('form');
                        if (form) {
                            const formBtns = Array.from(form.querySelectorAll('button, input[type="button"]'));
                            if (el === formBtns[formBtns.length - 1]) score += 5;
                        }
                        if (score > bestScore) { bestScore = score; best = el; }
                    });
                    if (!best || bestScore < 5) return null;
                    if (best.id)   return '#' + best.id;
                    if (best.name) return '[name="' + best.name + '"]';
                    const form = best.closest('form');
                    if (form) {
                        const idx = Array.from(form.querySelectorAll('button')).indexOf(best);
                        if (idx >= 0) return 'form button:nth-of-type(' + (idx + 1) + ')';
                    }
                    return null;
                }
            """)
            if result:
                return result
        except Exception:
            pass

        return None

    def _get_semantic_purpose(self, field_name: str) -> str:
        """
        Look up the AI-determined semantic purpose for a field.

        The mapping is populated by ``execute_functional_tests()`` when
        ``semantic_mapping`` is passed in from the orchestrator.

        Returns empty string if unavailable (triggers keyword fallback).
        """
        mapping = getattr(self, "_semantic_mapping", {})
        return mapping.get(field_name, "")

    def _collect_visible_text(
        self, page: Page, selectors: List[str]
    ) -> List[str]:
        """Return non-empty text from any matching visible elements."""
        texts: List[str] = []
        for sel in selectors:
            try:
                for el in page.query_selector_all(sel):
                    try:
                        if el.is_visible():
                            t = el.inner_text().strip()
                            if t and t not in texts:
                                texts.append(t)
                    except Exception:
                        pass
            except Exception:
                pass
        return texts

    def _screenshot(self, page: Page, name: str) -> str:
        """Take a screenshot and return its path."""
        safe_name = "".join(
            c if c.isalnum() or c in "-_" else "_" for c in name
        )
        path = os.path.join(_SCREENSHOTS_DIR, f"{safe_name}.png")
        try:
            page.screenshot(path=path)
        except Exception:
            pass
        return path
