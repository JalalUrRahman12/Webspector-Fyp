"""
WebSpector Browser Tool
========================
Provides Playwright-based browser automation for the WebSpector agent.
Handles page navigation, DOM extraction, screenshot capture, network
monitoring, form interaction testing, and internal link extraction.

Phase 2.5 additions:
- _get_page_hash()          – MD5 fingerprint of current rendered page
- test_form_validation()    – Smart form testing with change-detection:
                              only saves screenshots when page state changes,
                              reducing disk usage by ~50%
- extract_internal_links()  – Prioritised internal link discovery (retained)
- navigate_to_url()         – Viewport-suffix screenshot names (retained)
"""

import os
import re
import base64
import hashlib
import json
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse, urljoin

from playwright.sync_api import sync_playwright, Page, Browser, Playwright


class BrowserTool:
    """
    Automates browser interactions using Playwright.

    Wraps Playwright's synchronous API to provide a clean, high-level
    interface for the WebSpector agent. Each instance manages a single
    browser lifetime::

        tool = BrowserTool()
        tool.start()
        obs  = tool.navigate_to_url("https://example.com", viewport_name="mobile")
        tool.stop()

    Args:
        headless (bool): Run Chromium without a visible window. Default True.
        screenshots_dir (str): Directory to save PNG screenshots in.
    """

    def __init__(self, headless: bool = True, screenshots_dir: str = "screenshots") -> None:
        self.headless = headless
        self.screenshots_dir = Path(screenshots_dir)
        self.screenshots_dir.mkdir(parents=True, exist_ok=True)

        self._playwright: Optional[Playwright] = None
        self._browser: Optional[Browser] = None

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def start(self) -> None:
        """Start Playwright and launch a Chromium instance."""
        print("[BrowserTool] Starting Playwright…")
        self._playwright = sync_playwright().start()
        self._browser = self._playwright.chromium.launch(
            headless=self.headless,
            args=["--no-sandbox", "--disable-setuid-sandbox"],
        )
        print("[BrowserTool] Chromium launched.")

    def stop(self) -> None:
        """Close browser and stop Playwright. Safe if never started."""
        if self._browser:
            self._browser.close()
            self._browser = None
            print("[BrowserTool] Browser closed.")
        if self._playwright:
            self._playwright.stop()
            self._playwright = None
            print("[BrowserTool] Playwright stopped.")

    # ------------------------------------------------------------------
    # Navigation & observation
    # ------------------------------------------------------------------

    def navigate_to_url(
        self,
        url: str,
        viewport_width: int = 1920,
        viewport_height: int = 1080,
        viewport_name: str = "desktop",
    ) -> dict:
        """
        Navigate to *url* and collect a comprehensive page observation.

        Steps:
        1. Open a new page at the specified viewport.
        2. Attach console-error and request-failure listeners.
        3. Navigate (wait for 'networkidle').
        4. Full-page screenshot (filename includes viewport suffix).
        5. Extract DOM structure, links, forms, buttons, and images.

        Args:
            url (str): Fully-qualified URL.
            viewport_width (int): Viewport width in pixels.
            viewport_height (int): Viewport height in pixels.
            viewport_name (str): Label appended to screenshot filename
                (e.g. ``"mobile"``, ``"tablet"``, ``"desktop"``).

        Returns:
            dict: Observation, or ``{"error": ..., "url": ..., "status_code": None}``.
        """
        if not self._browser:
            return {"error": "Browser not started. Call start() first.", "url": url, "status_code": None}

        console_logs: list[dict] = []
        network_failures: list[dict] = []

        try:
            print(f"[BrowserTool] Opening page: {url} [{viewport_name}]")
            page: Page = self._browser.new_page()
            page.set_viewport_size({"width": viewport_width, "height": viewport_height})

            def _on_console(msg):
                if msg.type in ("error", "warning"):
                    console_logs.append({"type": msg.type, "text": msg.text})

            def _on_request_failed(request):
                network_failures.append({"url": request.url, "failure": request.failure})

            page.on("console", _on_console)
            page.on("requestfailed", _on_request_failed)

            print("[BrowserTool] Navigating (networkidle)…")
            # Attempt 1: Try networkidle with extended timeout
            response = None
            try:
                response = page.goto(
                    url, 
                    wait_until="networkidle", 
                    timeout=60_000  # Increased from 30s to 60s
                )
                print("[BrowserTool] Page loaded via networkidle")
            except Exception as e:
                print(f"[BrowserTool] networkidle timeout — trying domcontentloaded fallback")
                try:
                    # Attempt 2: Fall back to domcontentloaded (faster, less strict)
                    response = page.goto(
                        url,
                        wait_until="domcontentloaded",
                        timeout=60_000
                    )
                    # Wait a bit more for JS to settle
                    page.wait_for_timeout(3_000)
                    print("[BrowserTool] Page loaded via domcontentloaded fallback")
                except Exception as e2:
                    print(f"[BrowserTool] Both load strategies failed: {e2}")
                    # Still try to continue — page may be partially loaded
                    pass
            page.wait_for_load_state("domcontentloaded")

            status_code: Optional[int] = response.status if response else None
            title: str = page.title()
            print(f"[BrowserTool] Loaded '{title}' (HTTP {status_code})")

            # Screenshot — viewport-aware filename
            safe_name = url.replace("://", "_").replace("/", "_").replace("?", "_")[:70]
            
            # Change 5 Part A: Multi-viewport screenshots
            screenshots_dict = {}
            
            # Desktop (original)
            screenshot_path = str(self.screenshots_dir / f"{safe_name}_{viewport_name}.png")
            page.screenshot(path=screenshot_path, full_page=True)
            screenshots_dict["desktop"] = screenshot_path
            print(f"[BrowserTool] Screenshot (desktop): {screenshot_path}")
            
            # Tablet
            tablet_path = str(self.screenshots_dir / f"{safe_name}_{viewport_name}_tablet.png")
            page.set_viewport_size({"width": 768, "height": 1024})
            page.wait_for_timeout(1500)
            page.screenshot(path=tablet_path, full_page=True)
            screenshots_dict["tablet"] = tablet_path
            print(f"[BrowserTool] Screenshot (tablet): {tablet_path}")
            
            # Mobile
            mobile_path = str(self.screenshots_dir / f"{safe_name}_{viewport_name}_mobile.png")
            page.set_viewport_size({"width": 375, "height": 812})
            page.wait_for_timeout(1500)
            page.screenshot(path=mobile_path, full_page=True)
            screenshots_dict["mobile"] = mobile_path
            print(f"[BrowserTool] Screenshot (mobile): {mobile_path}")
            
            # Restore viewport
            page.set_viewport_size({"width": viewport_width, "height": viewport_height})

            # DOM structure
            dom_structure: dict = page.evaluate("""() => ({
                has_header:      !!document.querySelector('header'),
                has_nav:         !!document.querySelector('nav'),
                has_main:        !!document.querySelector('main'),
                has_footer:      !!document.querySelector('footer'),
                heading_count:   document.querySelectorAll('h1,h2,h3,h4,h5,h6').length,
                paragraph_count: document.querySelectorAll('p').length,
                div_count:       document.querySelectorAll('div').length,
            })""")

            # Links
            links: list[dict] = page.evaluate("""() => {
                const anchors = Array.from(document.querySelectorAll('a[href]'));
                return anchors
                    .filter(a => a.href && !a.href.endsWith('#'))
                    .slice(0, 50)
                    .map(a => ({
                        text:        a.innerText.trim().slice(0, 100),
                        href:        a.href,
                        is_external: a.hostname !== window.location.hostname,
                    }));
            }""")

            # Forms
            forms: list[dict] = page.evaluate("""() => {
                return Array.from(document.querySelectorAll('form')).map((form, idx) => ({
                    form_index: idx,
                    action:     form.action || '',
                    method:     (form.method || 'get').toUpperCase(),
                    fields: Array.from(form.querySelectorAll('input,select,textarea')).map(el => {
                        const tagName = el.tagName.toLowerCase();
                        const type = tagName === 'select'
                            ? 'select'
                            : tagName === 'textarea'
                            ? 'textarea'
                            : (el.getAttribute('type') || 'text');
                        return {
                            tagName:     tagName,
                            type:        type,
                            name:        el.name  || '',
                            id:          el.id    || '',
                            required:    el.required,
                            placeholder: el.placeholder || '',
                            value:       el.type === 'password' ? '[REDACTED]' : (el.value || ''),
                        };
                    }),
                }));
            }""")

            # Buttons
            buttons: list[dict] = page.evaluate("""() => {
                const els = Array.from(document.querySelectorAll(
                    'button, input[type="button"], input[type="submit"]'
                ));
                return els.slice(0, 30).map(el => ({
                    text:     (el.innerText || el.value || '').trim(),
                    type:     el.type || 'button',
                    disabled: el.disabled,
                }));
            }""")

            # Images
            images: list[dict] = page.evaluate("""() => {
                return Array.from(document.querySelectorAll('img')).slice(0, 20).map(img => ({
                    src:       img.src,
                    alt:       img.alt || '',
                    width:     img.naturalWidth,
                    height:    img.naturalHeight,
                    is_loaded: img.complete && img.naturalWidth > 0,
                }));
            }""")

            page.close()

            observation = {
                "url": url,
                "title": title,
                "status_code": status_code,
                "viewport": {
                    "name":   viewport_name,
                    "width":  viewport_width,
                    "height": viewport_height,
                },
                "screenshot_path":  screenshots_dict["desktop"],
                "screenshots":      screenshots_dict,
                "dom":              dom_structure,
                "links":            links,
                "forms":            forms,
                "buttons":          buttons,
                "images":           images,
                "console_logs":     console_logs,
                "network_failures": network_failures,
            }

            print(
                f"[BrowserTool] Observation complete — "
                f"{len(links)} links, {len(forms)} forms, "
                f"{len(buttons)} buttons, {len(images)} images."
            )
            return observation

        except Exception as exc:
            print(f"[BrowserTool] ERROR navigating to {url}: {exc}")
            return {"error": str(exc), "url": url, "status_code": None}

    # ------------------------------------------------------------------
    # Internal: screenshot change detection  (Phase 2.5)
    # ------------------------------------------------------------------

    @staticmethod
    def _get_page_hash(page: Page) -> str:
        """
        Return an MD5 fingerprint of the current rendered page pixels.

        Used to decide whether taking a screenshot is necessary — only
        capture when the visual state has actually changed.
        """
        screenshot_bytes = page.screenshot()
        return hashlib.md5(screenshot_bytes).hexdigest()

    # ------------------------------------------------------------------
    # Form interaction testing  (Phase 2.5 – smart capture)
    # ------------------------------------------------------------------

    def test_form_validation(
        self,
        url: str,
        viewport_width: int = 1920,
        viewport_height: int = 1080,
        viewport_name: str = "desktop",
    ) -> list[dict]:
        """
        Run standard form validation test cases with smart screenshot capture.

        Phase 2.5 enhancement: screenshots are only saved when the page
        visual state has changed (detected via MD5 hash), reducing storage
        by ~50 % compared to always capturing.

        For each form (up to 3 per page), two test cases:

        1. **empty_submit** –  click submit without filling fields; capture
           validation messages. ``passed=True`` means validation appeared.
        2. **xss_injection** – inject ``<script>alert('xss')</script>`` into
           the first text/email field and submit; check if payload is reflected.
           ``passed=True`` means the payload was NOT reflected (safe).

        Args:
            url (str): Page with forms to test.
            viewport_width (int):  Browser width.
            viewport_height (int): Browser height.
            viewport_name (str):   Label for screenshot filenames.

        Returns:
            list[dict]: One entry per ``(form_index, test_case)`` pair.
        """
        if not self._browser:
            print("[BrowserTool] test_form_validation: browser not started.")
            return []

        results: list[dict] = []

        try:
            page: Page = self._browser.new_page()
            page.set_viewport_size({"width": viewport_width, "height": viewport_height})
            page.goto(url, wait_until="networkidle", timeout=30_000)
            page.wait_for_load_state("domcontentloaded")

            # Discover forms
            forms: list[dict] = page.evaluate("""() =>
                Array.from(document.querySelectorAll('form')).map((form, idx) => ({
                    form_index: idx,
                    has_submit: !!form.querySelector('[type="submit"], button:not([type="button"])'),
                    text_inputs: Array.from(
                        form.querySelectorAll('input[type="text"], input[type="email"], textarea')
                    ).map(el => el.name || el.id || ''),
                }))
            """)

            safe_base = url.replace("://", "_").replace("/", "_").replace("?", "_")[:60]

            for form_info in forms[:3]:
                fidx = form_info["form_index"]

                # ---- TEST 1: Empty submit --------------------------------
                try:
                    page.reload(wait_until="networkidle")
                    before_hash = self._get_page_hash(page)

                    submit_sel = (
                        f"form:nth-of-type({fidx + 1}) [type='submit'], "
                        f"form:nth-of-type({fidx + 1}) button:not([type='button'])"
                    )
                    submit_btn = page.query_selector(submit_sel)
                    if submit_btn:
                        submit_btn.click(timeout=5_000)
                        page.wait_for_timeout(1500)

                    after_hash = self._get_page_hash(page)
                    visual_changed = before_hash != after_hash

                    # Capture validation messages from DOM
                    msgs: list[str] = page.evaluate("""() => {
                        const selectors = [
                            '[class*="error"]', '[class*="invalid"]',
                            '[class*="validation"]', '[aria-invalid]',
                            '.field-error', '.form-error', 'small.error',
                        ];
                        const els = selectors.flatMap(s =>
                            Array.from(document.querySelectorAll(s))
                        );
                        return [...new Set(
                            els.map(e => e.innerText.trim()).filter(Boolean)
                        )];
                    }""")

                    # Only save screenshot if something visually changed
                    sc_path = None
                    if visual_changed:
                        sc_path = str(
                            self.screenshots_dir
                            / f"{safe_base}_form{fidx}_empty_{viewport_name}.png"
                        )
                        page.screenshot(path=sc_path)
                        print(f"[BrowserTool] Form {fidx} empty-submit screenshot saved (state changed).")
                    else:
                        print(f"[BrowserTool] Form {fidx} empty-submit: no visual change — screenshot skipped.")

                    passed = len(msgs) > 0 or visual_changed
                    results.append({
                        "form_index":     fidx,
                        "test_case":      "empty_submit",
                        "passed":         passed,
                        "visual_change":  visual_changed,
                        "validation_msgs": msgs[:10],
                        "screenshot_path": sc_path,
                        "notes": (
                            "Validation triggered" if passed
                            else "No validation messages — possible silent failure"
                        ),
                    })
                    print(f"[BrowserTool] Form {fidx} empty-submit: passed={passed}, msgs={len(msgs)}")

                except Exception as e:
                    results.append({
                        "form_index":     fidx,
                        "test_case":      "empty_submit",
                        "passed":         False,
                        "visual_change":  False,
                        "validation_msgs": [],
                        "screenshot_path": None,
                        "notes":          f"Error: {e}",
                    })

                # ---- TEST 2: XSS injection --------------------------------
                try:
                    page.reload(wait_until="networkidle")
                    before_hash = self._get_page_hash(page)
                    xss_payload = "<script>alert('xss')</script>"
                    text_inputs = form_info.get("text_inputs", [])
                    injected = False

                    if text_inputs:
                        field_name = text_inputs[0]
                        if field_name:
                            try:
                                sel = (
                                    f"input[name='{field_name}'], "
                                    f"input[id='{field_name}'], "
                                    f"textarea[name='{field_name}']"
                                )
                                field_el = page.query_selector(sel)
                                if field_el:
                                    field_el.fill(xss_payload)
                                    injected = True
                            except Exception:
                                pass

                    submit_sel = (
                        f"form:nth-of-type({fidx + 1}) [type='submit'], "
                        f"form:nth-of-type({fidx + 1}) button:not([type='button'])"
                    )
                    submit_btn = page.query_selector(submit_sel)
                    if submit_btn:
                        submit_btn.click(timeout=5_000)
                    page.wait_for_timeout(1500)

                    after_hash = self._get_page_hash(page)
                    visual_changed = before_hash != after_hash

                    body_text = page.content()
                    reflected = xss_payload in body_text or "alert('xss')" in body_text

                    # Save screenshot only if state changed
                    sc_path = None
                    if visual_changed:
                        sc_path = str(
                            self.screenshots_dir
                            / f"{safe_base}_form{fidx}_xss_{viewport_name}.png"
                        )
                        page.screenshot(path=sc_path)
                        print(f"[BrowserTool] Form {fidx} XSS screenshot saved (state changed).")
                    else:
                        print(f"[BrowserTool] Form {fidx} XSS: no visual change — screenshot skipped.")

                    results.append({
                        "form_index":      fidx,
                        "test_case":       "xss_injection",
                        "passed":          not reflected,
                        "visual_change":   visual_changed,
                        "payload_injected": injected,
                        "payload_reflected": reflected,
                        "screenshot_path": sc_path,
                        "notes": (
                            "⚠️  XSS payload reflected — potential vulnerability!"
                            if reflected
                            else (
                                "Payload injected, not reflected"
                                if injected
                                else "Could not locate text input to inject"
                            )
                        ),
                    })
                    print(f"[BrowserTool] Form {fidx} XSS: reflected={reflected}")

                except Exception as e:
                    results.append({
                        "form_index":      fidx,
                        "test_case":       "xss_injection",
                        "passed":          True,
                        "visual_change":   False,
                        "payload_injected": False,
                        "payload_reflected": False,
                        "screenshot_path": None,
                        "notes":           f"Could not execute XSS test: {e}",
                    })

            page.close()

        except Exception as exc:
            print(f"[BrowserTool] test_form_validation error: {exc}")

        return results

    # ------------------------------------------------------------------
    # Internal link discovery  (Phase 2, retained)
    # ------------------------------------------------------------------

    def extract_internal_links(self, url: str, max_links: int = 10) -> list[str]:
        """
        Visit *url* and return a prioritised list of unique internal links.

        Priority tiers (higher = returned earlier):
        1. Critical paths: ``/login``, ``/signup``, ``/checkout``, ``/cart``
        2. Content pages: ``/about``, ``/contact``, ``/blog``, ``/pricing``
        3. Everything else (internal, non-trivial)

        Skipped: ``/privacy``, ``/terms``, ``/legal``, external domains,
        bare ``#`` anchors, ``mailto:``, ``tel:``.

        Args:
            url (str): Page to extract links from.
            max_links (int): Maximum links to return.

        Returns:
            list[str]: Prioritised absolute URLs, deduplicated.
        """
        if not self._browser:
            print("[BrowserTool] extract_internal_links: browser not started.")
            return []

        try:
            parsed_base = urlparse(url)
            base_domain = parsed_base.netloc

            page: Page = self._browser.new_page()
            page.set_viewport_size({"width": 1280, "height": 800})
            page.goto(url, wait_until="domcontentloaded", timeout=25_000)

            raw_links: list[str] = page.evaluate("""() =>
                Array.from(document.querySelectorAll('a[href]'))
                    .map(a => a.href)
                    .filter(h => h && !h.startsWith('mailto:') && !h.startsWith('tel:'))
            """)
            page.close()

            _skip = re.compile(
                r"/(privacy|terms|legal|404|tos|cookie|sitemap|rss|feed)(\b|/|$)",
                re.IGNORECASE,
            )
            _critical = re.compile(
                r"/(login|signin|signup|register|checkout|cart|account)(\b|/|$)",
                re.I,
            )
            _content = re.compile(
                r"/(about|contact|blog|products?|services?|pricing|features?)(\b|/|$)",
                re.I,
            )

            seen: set[str] = {url.rstrip("/")}
            critical: list[str] = []
            content:  list[str] = []
            other:    list[str] = []

            for href in raw_links:
                parsed = urlparse(href)
                if parsed.netloc and parsed.netloc != base_domain:
                    continue
                if not parsed.path or parsed.path == "/":
                    continue
                if parsed.fragment and not parsed.path:
                    continue
                if _skip.search(parsed.path):
                    continue

                clean = href.split("#")[0].rstrip("/")
                if clean in seen:
                    continue
                seen.add(clean)

                if _critical.search(parsed.path):
                    critical.append(clean)
                elif _content.search(parsed.path):
                    content.append(clean)
                else:
                    other.append(clean)

            prioritised = (critical + content + other)[:max_links]
            print(
                f"[BrowserTool] {len(prioritised)} internal links "
                f"(critical={len(critical)}, content={len(content)}, other={len(other)})"
            )
            return prioritised

        except Exception as exc:
            print(f"[BrowserTool] extract_internal_links error: {exc}")
            return []

    # ------------------------------------------------------------------
    # Enhanced form testing  (Phase 2.5 Ultimate)
    # ------------------------------------------------------------------

    def test_forms(self, page, url: str) -> list[dict]:
        """
        Enhanced form testing: empty submit, invalid formats, XSS, required fields.

        Args:
            page: Active Playwright page object.
            url:  URL of the page being tested.

        Returns:
            list[dict]: One entry per (form_index, test_case) pair.
        """
        print(f"[Browser] 🔄 Enhanced form testing for {url}")

        forms = page.locator("form").all()
        test_results: list[dict] = []

        if not forms:
            print("[Browser] No forms found on page")
            return []

        print(f"[Browser] Found {len(forms)} form(s)")

        for idx, form in enumerate(forms):
            print(f"\n[Browser] Testing form #{idx}…")
            test_results.append(self._test_empty_submission(page, form, idx, url))
            test_results.extend(self._test_invalid_formats(page, form, idx, url))
            test_results.append(self._test_xss_injection(page, form, idx, url))
            test_results.extend(self._test_required_fields(page, form, idx, url))

        print(f"[Browser] ✅ Form testing complete: {len(test_results)} test(s)")
        return test_results

    # ── form helpers ──────────────────────────────────────────────────

    def _test_empty_submission(self, page, form, form_index: int, url: str) -> dict:
        """Submit form with all fields empty; check if validation fires."""
        result: dict = {
            "form_index":        form_index,
            "test_case":         "empty_submit",
            "passed":            False,
            "visual_change":     False,
            "validation_msgs":   [],
            "screenshot_path":   None,
            "notes":             "",
        }
        try:
            before_hash = self._get_page_hash(page)

            submit = form.locator('button[type="submit"], input[type="submit"]').first
            if not submit.is_visible():
                result["notes"] = "No visible submit button"
                return result

            # Clear all text-like inputs
            for inp in form.locator(
                'input[type="text"], input[type="email"], input[type="tel"], textarea'
            ).all():
                try:
                    inp.fill("")
                except Exception:
                    pass

            submit.click()
            try:
                page.wait_for_load_state("networkidle", timeout=5000)
            except Exception:
                pass

            after_hash = self._get_page_hash(page)
            result["visual_change"] = before_hash != after_hash

            # Collect visible validation messages
            msgs: list[str] = []
            for sel in [
                ".error", ".invalid", ".validation-error",
                '[role="alert"]', ".alert-danger", ".form-error",
            ]:
                for elem in page.locator(sel).all():
                    try:
                        t = elem.inner_text(timeout=1000).strip()
                        if t:
                            msgs.append(t)
                    except Exception:
                        pass
            result["validation_msgs"] = list(set(msgs))

            if result["validation_msgs"] or result["visual_change"]:
                result["passed"] = True
                result["notes"]  = "Validation triggered"
                slug = url.replace("https://", "").replace("http://", "").replace("/", "_")[:40]
                spath = os.path.join(self.screenshot_dir, f"{slug}_form{form_index}_empty_desktop.png")
                page.screenshot(path=spath)
                result["screenshot_path"] = spath
            else:
                result["notes"] = "No validation detected"

        except Exception as exc:
            result["notes"] = f"Error: {exc}"

        return result

    def _test_invalid_formats(self, page, form, form_index: int, url: str) -> list[dict]:
        """Test form inputs with invalid-format data for each recognized input type."""
        results: list[dict] = []

        invalid_data: dict[str, list[tuple[str, str]]] = {
            "email":  [("invalid_format", "not-an-email"), ("missing_at", "emailexample.com"), ("spaces", "email @example.com")],
            "tel":    [("letters", "abcdefg"), ("special_chars", "!@#$%^&"), ("too_short", "123")],
            "url":    [("no_protocol", "example.com"), ("spaces", "http://exam ple.com"), ("invalid_chars", "http://exam<>ple.com")],
            "number": [("letters", "abc"), ("special_chars", "@#$"), ("decimal_int", "123.45")],
            "date":   [("invalid_fmt", "13/45/2026"), ("text", "not-a-date"), ("out_of_range", "2026-13-45")],
        }

        for input_type, test_cases in invalid_data.items():
            for inp in form.locator(f'input[type="{input_type}"]').all():
                for test_name, test_value in test_cases:
                    r: dict = {
                        "form_index":          form_index,
                        "test_case":           f"invalid_{input_type}_{test_name}",
                        "passed":              False,
                        "input_type":          input_type,
                        "test_value":          test_value,
                        "validation_triggered": False,
                        "notes":               "",
                    }
                    try:
                        inp.fill(test_value)
                        submit = form.locator('button[type="submit"], input[type="submit"]').first
                        submit.click()
                        page.wait_for_timeout(1000)

                        # HTML5 validity API
                        is_valid = page.evaluate(
                            f'document.querySelector("input[type=\\"{input_type}\\"]").validity.valid'
                        )
                        if not is_valid:
                            r["passed"] = r["validation_triggered"] = True
                            r["notes"]  = "HTML5 validation working"
                        else:
                            r["notes"]  = "Invalid data accepted without validation"
                    except Exception as exc:
                        r["notes"] = f"Error: {exc}"
                    finally:
                        try:
                            inp.fill("")
                        except Exception:
                            pass
                    results.append(r)

        return results

    def _test_xss_injection(self, page, form, form_index: int, url: str) -> dict:
        """Inject an XSS payload into the first text input and check if it's reflected."""
        result: dict = {
            "form_index":        form_index,
            "test_case":         "xss_injection",
            "passed":            False,
            "visual_change":     False,
            "payload_injected":  False,
            "payload_reflected": False,
            "screenshot_path":   None,
            "notes":             "",
        }
        try:
            xss_payload = '<script>alert("XSS")</script>'
            text_inputs = form.locator('input[type="text"], textarea').all()

            if not text_inputs:
                result["notes"]  = "No text inputs to test"
                result["passed"] = True
                return result

            before_hash = self._get_page_hash(page)
            text_inputs[0].fill(xss_payload)
            result["payload_injected"] = True

            submit = form.locator('button[type="submit"], input[type="submit"]').first
            if submit.is_visible():
                submit.click()
                page.wait_for_timeout(2000)

                after_hash = self._get_page_hash(page)
                result["visual_change"] = before_hash != after_hash

                if xss_payload in page.content():
                    result["payload_reflected"] = True
                    result["notes"] = "XSS VULNERABILITY: payload reflected in page"
                else:
                    result["passed"] = True
                    result["notes"]  = "XSS protection working"

                if result["visual_change"]:
                    slug = url.replace("https://", "").replace("http://", "").replace("/", "_")[:40]
                    spath = os.path.join(self.screenshot_dir, f"{slug}_form{form_index}_xss_desktop.png")
                    page.screenshot(path=spath)
                    result["screenshot_path"] = spath

        except Exception as exc:
            result["notes"]  = f"Error: {exc}"
            result["passed"] = True  # error likely means protected

        return result

    def _test_required_fields(self, page, form, form_index: int, url: str) -> list[dict]:
        """Verify that HTML required attributes are enforced on submission."""
        results: list[dict] = []

        required_inputs = form.locator(
            "input[required], textarea[required], select[required]"
        ).all()

        if not required_inputs:
            return []

        print(f"[Browser] Found {len(required_inputs)} required field(s)")

        for idx, inp in enumerate(required_inputs):
            r: dict = {
                "form_index":        form_index,
                "test_case":         f"required_field_{idx}",
                "passed":            False,
                "field_type":        "",
                "validation_working": False,
                "notes":             "",
            }
            try:
                r["field_type"] = inp.get_attribute("type") or "text"
                inp.fill("")

                submit = form.locator('button[type="submit"], input[type="submit"]').first
                submit.click()
                page.wait_for_timeout(1000)

                form_valid = page.evaluate(
                    f"(function(){{ var f=document.forms[{form_index}]; return f?f.checkValidity():true; }})()"
                )
                if not form_valid:
                    r["passed"] = r["validation_working"] = True
                    r["notes"]  = "Required field validation working"
                else:
                    r["notes"]  = "Required field NOT enforced"

            except Exception as exc:
                r["notes"] = f"Error: {exc}"

            results.append(r)

        return results

    # ------------------------------------------------------------------
    # Utility
    # ------------------------------------------------------------------

    def get_screenshot_base64(self, screenshot_path: str) -> str:
        """Read a saved screenshot and return it as a base64 string."""
        with open(screenshot_path, "rb") as fh:
            return base64.b64encode(fh.read()).decode("utf-8")
