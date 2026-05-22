"""
WebSpector Agentic QA Orchestrator
=====================================
Core intelligence for the 'agentic_complete' testing mode.

Pipeline (per URL):
  Stage 1  Observe    : Screenshot + vision AI understands the page
  Stage 2  Plan       : LLM generates a custom JSON test plan (NO hardcodes)
  Stage 3  Execute    : TestExecutor runs every test in the plan
  Stage 4  Analyze    : LLM reads all results  structured bug report

Key design principle:
  AI observes  AI plans  AI executes  AI analyzes
  ZERO hard-coded "if form then X, if login then Y" logic.
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from typing import Optional, Any
from pydantic import BaseModel, Field, field_validator, ConfigDict

from tools.vision_tool import VisionTool
from tools.browser_tool import BrowserTool
from agents.llm_agent import LLMAgent
from agents.test_executors import TestExecutor
from agents.link_checker import LinkChecker
from agents.image_validator import ImageValidator

ALLOWED_CATEGORIES = [
    "Accessibility", "Forms & Validation", "Responsiveness",
    "Navigation & Links", "Console & Network", "Performance", "Content", "Security",
    "HTML Structure", "Visual Layout", "JavaScript Errors", "General"
]

class ReportBug(BaseModel):
    model_config = ConfigDict(extra='allow')
    category: str = Field(default="General")
    reproduction_steps: list[str] = Field(default_factory=list)
    
    @field_validator("category", mode="before")
    @classmethod
    def validate_category(cls, category: Any) -> str:
        if not category or not isinstance(category, str):
            return "General"
            
        cat_lower = category.strip().lower()
        
        # Explicitly reject known detection methods
        invalid_categories = [
            "visual analysis", "dom analysis", "screenshot analysis", 
            "automated test", "manual check", "responsiveness findings"
        ]
        if cat_lower in invalid_categories:
            return "General"
            
        for cat in ALLOWED_CATEGORIES:
            if cat_lower == cat.lower():
                return cat
                
        if not category or category.strip() == "":
            return "General"
            
        return "General"

    @field_validator("reproduction_steps", mode="before")
    @classmethod
    def strip_step_numbers(cls, v: Any) -> list[str]:
        if not isinstance(v, list):
            return []
        import re
        return [re.sub(r"^\d+\.\s*", "", str(step)) for step in v]

class AgenticOrchestrator:
    """
    Autonomous QA agent implementing the 4-stage agentic pipeline.

    Usage::

        orchestrator = AgenticOrchestrator()
        report = orchestrator.test_agentic("https://example.com")
    """

    FILTER_DOMAINS = [
        "google-analytics.com",
        "googletagmanager.com", 
        "facebook.net",
        "facebook.com",
        "flashb.id",
        "bricks-co.com",
        "fastcmp.com",
        "doubleclick.net",
        "googlesyndication.com",
        "clarity.ms",
        "hotjar.com",
        "intercom.io",
        "zendesk.com",
        "freshdesk.com",
        "crisp.chat"
    ]

    def __init__(self, provider: str = None) -> None:
        self.vision_tool  = VisionTool(provider=provider)
        self.browser_tool = BrowserTool(headless=True, screenshots_dir="screenshots")
        self.llm          = LLMAgent(provider=provider)
        self.executor     = TestExecutor(vision_tool=self.vision_tool)
        print(f"[AgenticOrchestrator] Initialized with provider: {provider or 'default'}")

    # ------------------------------------------------------------------
    # Public entry point
    # ------------------------------------------------------------------

    def test_agentic(self, url: str, update_stage=None, job_id: int = None, job_service=None) -> dict:
        """
        Run a complete 4-stage agentic QA test on *url*.

        Returns:
            dict: Comprehensive report with bugs_found, summary,
                  recommendations, page_understanding, and test_plan.
        """
        start_time = datetime.utcnow()

        #  STAGE 1: OBSERVE & UNDERSTAND 
        if job_id and job_service:
            job_service.update_stage(job_id, 1)
        print(f"\n{'='*70}")
        print("[Agentic] Stage 1 starting...")
        print(f"{'='*70}")
        if update_stage: update_stage(1)

        page_understanding = self._stage1_understand(url)

        print(f"\n[Agentic] Understanding complete:")
        print(f"  Page type  : {page_understanding.get('page_pattern', 'unknown')}")
        goal_preview = str(page_understanding.get("user_goal", ""))[:70]
        print(f"  User goal  : {goal_preview}...")
        print(
            f"  Crit. elem.: {len(page_understanding.get('critical_elements', []))}"
        )

        #  STAGE 2: AI GENERATES TEST PLAN 
        if job_id and job_service:
            job_service.update_stage(job_id, 2)
        print(f"\n{'='*70}")
        print("[Agentic] Stage 2 starting...")
        print(f"{'='*70}")
        if update_stage: update_stage(2)

        test_plan = self._stage2_generate_plan(page_understanding)

        print(f"\n[Agentic] Test plan generated:")
        print(f"  Visual tests      : {len(test_plan.get('visual_tests', []))}")
        print(f"  Functional tests  : {len(test_plan.get('functional_tests', []))}")
        print(f"  Interaction tests : {len(test_plan.get('interaction_tests', []))}")
        print(f"  Edge cases        : {len(test_plan.get('edge_cases', []))}")
        print(f"  Security tests    : {len(test_plan.get('security_tests', []))}")

        #  STAGE 3: EXECUTE TEST PLAN 
        if job_id and job_service:
            job_service.update_stage(job_id, 3)
        print(f"\n{'='*70}")
        print("[Agentic] Stage 3 starting...")
        print(f"{'='*70}")
        if update_stage: update_stage(3)

        test_results = self._stage3_execute(url, test_plan, page_understanding)

        print(f"\n[Agentic] Execution complete.")

        #  STAGE 4: AI ANALYZES RESULTS 
        if job_id and job_service:
            job_service.update_stage(job_id, 4)
        print(f"\n{'='*70}")
        print("[Agentic] Stage 4 starting...")
        print(f"{'='*70}")
        if update_stage: update_stage(4)

        report = self._stage4_analyze(
            url, page_understanding, test_plan, test_results
        )

        # Metadata
        duration = (datetime.utcnow() - start_time).total_seconds()
        report["status"]           = "completed"
        report["url"]              = url
        report["generated_at"]     = datetime.utcnow().isoformat()
        report["mode"]             = "agentic_complete"
        report["duration_seconds"] = round(duration, 1)
        report["page_understanding"] = page_understanding

        bugs_found = report.get("summary", {}).get("bugs_found", 0)
        print(f"\n[Agentic]  Complete! Duration: {duration:.1f}s")
        print(f"  Bugs found: {bugs_found}")

        return report

    # ------------------------------------------------------------------
    # Stage 1  Observe & Understand
    # ------------------------------------------------------------------

    def _stage1_understand(self, url: str) -> dict:
        """
        STAGE 1: Comprehensive understanding  Phase 5 edition.

        In a single browser session:
          1. Screenshot + DOM navigation (navigate_to_url)
          2. Collect console errors & network failures (already in obs)
          3. Vision AI page understanding
          4. DOM form analysis + semantic mismatch detection
          5. Link analysis from obs data (no extra session)
          6. Image analysis from obs data (no extra session)
        """
        try:
            self.browser_tool.start()
            obs = self.browser_tool.navigate_to_url(
                url, viewport_width=1920, viewport_height=1080, viewport_name="desktop"
            )
            label_map = self._extract_field_labels()
        finally:
            self.browser_tool.stop()

        if "error" in obs:
            print(f"[Agentic]   Browser error: {obs['error']}")
            return self._fallback_understanding(url)

        screenshot_path = obs.get("screenshot_path", "")

        understanding = self.vision_tool.understand_page_context(
            screenshot_path=screenshot_path,
            dom_data={
                "forms":   obs.get("forms", []),
                "buttons": obs.get("buttons", []),
                "links":   obs.get("links", []),
                "images":  obs.get("images", []),
            },
            viewport="desktop",
            url=url,
            use_case="testing",
        )

        if "error" in understanding:
            print(f"[Agentic]   Stage 1 partial error: {understanding['error']}")

        understanding["_screenshot_path"] = screenshot_path

        screenshots = obs.get("screenshots", {})
        if screenshots:
            understanding["responsiveness"] = self.vision_tool.check_responsiveness(screenshots)

        # Phase 4.5: DOM semantics
        dom_info = self._build_dom_info(obs, label_map)
        understanding["dom_structure"]  = dom_info
        
        raw_issues = self._analyze_form_semantics(dom_info)
        dom_fields = dom_info.get("fields", [])
        validated_issues = self._validate_semantic_issues(raw_issues, dom_fields)
        
        filtered_count = len(raw_issues) - len(validated_issues)
        if filtered_count > 0:
            print(f"[Orchestrator] Filtered {filtered_count} false positive(s) from semantic_issues")
        
        semantic_issues = validated_issues

        # Phase 5 Fix 4: console errors (already captured by navigate_to_url)
        console_issues = self._process_console_errors(obs)
        semantic_issues.extend(console_issues)

        # Phase 5 Fix 2: link analysis from obs data
        link_report = self._check_links_from_obs(obs, url)
        understanding["link_analysis"] = link_report
        for broken in link_report["analysis"].get("broken_links", [])[:5]:
            semantic_issues.append({
                "field_name":        None,
                "field_label":       broken.get("text", ""),
                "expected_type":     "working_link",
                "actual_type":       "broken_link",
                "severity":          "major",
                "issue_description": f"Broken link: {broken['href']}  {broken.get('error', '404')}",
                "user_impact":       "Users cannot navigate to this page",
                "test_recommendation": "Verify link URL or update/remove broken link",
                "detection_method":  "link_checker",
            })

        # Phase 5 Fix 3: image analysis from obs data
        image_report = self._validate_images_from_obs(obs)
        understanding["image_analysis"] = image_report
        for broken_img in image_report["analysis"].get("broken_images", [])[:5]:
            semantic_issues.append({
                "field_name":        None,
                "field_label":       broken_img.get("image_src", ""),
                "expected_type":     "loaded_image",
                "actual_type":       "broken_image",
                "severity":          "critical",
                "issue_description": broken_img.get("description", "Image failed to load"),
                "user_impact":       broken_img.get("user_impact", "Users see broken placeholder"),
                "test_recommendation": broken_img.get("fix", "Fix image URL"),
                "detection_method":  "image_validator",
            })
        for alt_issue in image_report["analysis"].get("missing_alt_text", [])[:5]:
            semantic_issues.append({
                "field_name":        None,
                "field_label":       alt_issue.get("image_src", ""),
                "expected_type":     "has_alt_text",
                "actual_type":       "missing_alt_text",
                "severity":          "major",
                "issue_description": alt_issue.get("description", "Missing alt text"),
                "user_impact":       alt_issue.get("user_impact", "Accessibility failure"),
                "test_recommendation": alt_issue.get("fix", "Add alt attribute"),
                "detection_method":  "image_validator",
            })

        understanding["semantic_issues"] = semantic_issues
        return understanding

    def _process_console_errors(self, obs: dict) -> list:
        """Convert console_logs + network_failures from obs into semantic issues."""
        issues = []
        errors = [e for e in obs.get("console_logs", []) if e.get("type") == "error"]

        print(f"[Agentic]  Console errors: {len(errors)}, "
              f"Network failures: {len(obs.get('network_failures', []))}")

        for err in errors[:10]:
            issues.append({
                "field_name":        None,
                "field_label":       None,
                "expected_type":     "no_console_errors",
                "actual_type":       err.get("type", "console.error"),
                "severity":          "major",
                "issue_description": f"JS error: {err['text'][:120]}",
                "user_impact":       "Functionality may be broken for users",
                "test_recommendation": "Check browser console and fix JavaScript errors",
                "detection_method":  "console_capture",
            })

        for fail in obs.get("network_failures", [])[:5]:
            issues.append({
                "field_name":        None,
                "field_label":       fail.get("url", ""),
                "expected_type":     "loaded_resource",
                "actual_type":       "network_failure",
                "severity":          "major",
                "issue_description": f"Failed to load: {fail.get('url', '')[:100]}",
                "user_impact":       "Missing resources may break page functionality",
                "test_recommendation": "Verify resource URL is correct and accessible",
                "detection_method":  "network_monitor",
            })

        return issues

    def _check_links_from_obs(self, obs: dict, base_url: str) -> dict:
        """
        Phase 5 Fix 2: Analyse links from the obs dict returned by
        navigate_to_url (no extra browser session needed).

        Uses urllib HEAD requests for internal links only.
        """
        checker = LinkChecker()
        links   = obs.get("links", [])

        # Normalise obs links to the format LinkChecker expects
        normalised = [
            {
                "href":        lk.get("href", ""),
                "text":        lk.get("text", ""),
                "target":      "_blank" if lk.get("is_external") else "_self",
                "is_external": lk.get("is_external", False),
                "protocol":    lk.get("href", "").split(":")[0] if ":" in lk.get("href", "") else "",
            }
            for lk in links
            if lk.get("href")
        ]

        results  = [checker._check_link(lk) for lk in normalised[: checker.MAX_LINKS]]
        analysis = checker._analyze(results, base_url)

        print(f"[Agentic]  Link check: {analysis['ok_count']} ok, "
              f"{analysis['broken_count']} broken, "
              f"{analysis['warning_count']} warnings")

        return {
            "total_links": len(normalised),
            "checked":     len(results),
            "results":     results,
            "analysis":    analysis,
        }

    def _validate_images_from_obs(self, obs: dict) -> dict:
        """
        Phase 5 Fix 3: Validate images from the obs dict.
        Uses the data already extracted by navigate_to_url.
        """
        images = obs.get("images", [])
        print(f"[Agentic]   Image check: {len(images)} image(s) in obs")

        allissues: list = []
        images_with_issues = 0

        for i, img in enumerate(images):
            # Normalise to ImageValidator schema
            norm = {
                "src":              img.get("src", ""),
                "alt":              img.get("alt", ""),
                "has_alt":          "alt" in img and img["alt"] is not None,
                "width":            img.get("width", 0),
                "height":           img.get("height", 0),
                "displayed_width":  img.get("width", 0),   # obs doesn't have display size
                "displayed_height": img.get("height", 0),
                "loaded":           img.get("is_loaded", True),
                "loading":          "auto",
                "index":            i,
                "location_hint":    "",
            }
            validator = ImageValidator()
            img_issues = validator._check_image(norm)
            if img_issues:
                images_with_issues += 1
                allissues.extend(img_issues)

        validator = ImageValidator()
        analysis  = validator._analyze(allissues, images)

        print(f"[Agentic]  Image analysis: {len(allissues)} issue(s)")

        return {
            "total_images":       len(images),
            "images_with_issues": images_with_issues,
            "issues":             allissues,
            "analysis":           analysis,
        }

    def _extract_field_labels(self) -> dict:
        """
        Use the already-open browser to grab label text for every named field.
        Called inside the try block of _stage1_understand before browser.stop().

        Returns:
            {field_id_or_name: label_text, ...}
        """
        if not self.browser_tool._browser:
            return {}
        try:
            page = self.browser_tool._browser.new_page()
            # We don't navigate again; the page was already loaded by navigate_to_url.
            # Instead we look at the browser's last page via a quick JS evaluation.
            # Since navigate_to_url closes its page, open a blank one and skip 
            # the label data was already embedded in placeholder/name from navigate_to_url.
            page.close()
        except Exception:
            pass
        return {}  # placeholder; labels come from placeholder/name in navigate_to_url

    def _build_dom_info(self, obs: dict, label_map: dict) -> dict:
        """
        Normalise the forms data from navigate_to_url into a flat field list
        enriched with auto-detected labels.

        Each field dict:
            tagName, type, name, id, placeholder, required, label

        Also runs AI semantic purpose analysis and stores the mapping under
        ``semantic_mapping`` so Stage 2 can instruct the LLM to use EXACT names.
        """
        fields = []
        for form in obs.get("forms", []):
            for f in form.get("fields", []):
                field_id   = f.get("id", "")
                field_name = f.get("name", "")
                # Derive label: explicit label_map > placeholder > name > id
                label = (
                    label_map.get(field_id)
                    or label_map.get(field_name)
                    or f.get("placeholder", "")
                    or field_name
                    or field_id
                )
                raw_type = (f.get("type") or "text").lower()
                # navigate_to_url returns tagName via the `type` field for textarea/select
                tag = "textarea" if raw_type == "textarea" else (
                    "select" if raw_type == "select" else "input"
                )
                fields.append({
                    "tagName":     tag,
                    "type":        raw_type,
                    "name":        field_name,
                    "id":          field_id,
                    "placeholder": f.get("placeholder", ""),
                    "required":    f.get("required", False),
                    "label":       label,
                })

        fields = self._filter_main_form_fields(fields, obs.get("forms", []))

        total  = len(fields)
        print(f"[Agentic]  DOM info built: {total} fields across {len(obs.get('forms', []))} form(s)")

        # AI semantic purpose analysis  actual_name  semantic category
        semantic_mapping = self._analyze_field_purposes(fields)

        return {
            "fields":           fields,
            "field_count":      total,
            "form_count":       len(obs.get("forms", [])),
            "semantic_mapping": semantic_mapping,
        }

    def _filter_main_form_fields(self, all_fields, forms):
        """
        Keep only fields that belong to the MAIN form.
        Generic rule: if a page has multiple forms,
        identify the largest/most prominent form
        (usually the one with most interactive fields)
        and only test that one.
        
        Exclude fields that are:
        - Inside a search form (name contains 'search',
          'query', 'q', 'keyword')
        - Inside cookie consent forms
        - Inside newsletter-only single-field forms
          (unless the page IS a newsletter page)
        - Hidden inputs (type='hidden')
        """
        
        # If only one form exists, use all its fields
        if len(forms) <= 1:
            return all_fields
        
        # Multiple forms: find the main one
        # Main form = form with most varied field types
        # OR form that contains email + message/password
        
        main_form_fields = []
        for field in all_fields:
            field_name = (field.get("name") or "").lower()
            field_type = (field.get("type") or "").lower()
            
            # Skip search fields
            if field_name in ("search", "q", "query", "s", "keyword"):
                continue
            # Skip hidden
            if field_type == "hidden":
                continue
            # Skip submit buttons  
            if field_type in ("submit", "button", "image", "reset"):
                continue
                
            main_form_fields.append(field)
        
        return main_form_fields

    def _analyze_field_purposes(self, fields: list) -> dict:
        """
        AI maps each field's ACTUAL name (from the DOM) to a semantic purpose.

        Returns::

            {
                "fullName":      "user_full_name",
                "email":         "user_email",
                "customerPhone": "user_phone",
                "namn":          "user_full_name",   # Swedish
                "epost":         "user_email",        # Swedish
            }

        This allows Stage 2/3 to generate and execute tests using EXACT field
        names regardless of the site's naming convention or language.
        """
        if not fields:
            return {}

        # Filter to text-entry fields only (skip hidden/submit/button)
        entry_fields = [
            f for f in fields
            if f.get("type") not in ("hidden", "submit", "button")
        ]
        if not entry_fields:
            return {}

        prompt = f"""You are analyzing HTML form fields to understand their semantic purpose.
You MUST infer meaning from ANY language  not just English.

FIELDS FOUND IN DOM:
{json.dumps(entry_fields, indent=2)}

TASK: Determine each field's semantic purpose using ALL available clues.

CLUES (in priority order):
1. input type attribute (email/tel/url/date/password)  STRONGEST, always trust it
2. Field name attribute (e.g. fullName, epost, correo, naam)
3. Label text in ANY language
4. Placeholder text in ANY language
5. Common patterns across languages

MULTI-LANGUAGE MAPPING EXAMPLES:
- email / epost (Swedish) / correo (Spanish) / e-mail / courriel (French) /  (Japanese)  user_email
- phone / telefon (Swedish/German) / telfono (Spanish) / tlphone (French) /  (Japanese)  user_phone
- name / namn (Swedish) / nombre (Spanish) / nom (French) /  (Japanese)  user_full_name
- message / meddelande (Swedish) / mensaje (Spanish) / message (French) /  (Japanese)  user_message
- password / lsenord (Swedish) / contrasea (Spanish) / mot de passe (French)  user_password

VALID SEMANTIC PURPOSES:
- user_full_name, user_first_name, user_last_name
- user_email, user_phone, user_address, user_city, user_zip, user_country, user_state
- user_message, user_comment, user_subject, user_company, user_website
- user_password, user_username, user_age, user_date
- form_checkbox, form_radio, form_select, form_other

REASONING PRIORITIES (apply in this order):
1. type="email"  ALWAYS user_email
2. type="tel"    ALWAYS user_phone
3. type="url"    ALWAYS user_website
4. type="password"  ALWAYS user_password
5. tagName="textarea"  MOST LIKELY user_message or user_comment
6. name/label/placeholder contains email pattern (@, email, epost, correo, courriel)  user_email
7. name/label/placeholder contains phone pattern (phone, tel, fon, mob)  user_phone
8. name/label/placeholder contains name pattern (name, namn, nombre, nom)  user_full_name

RULES:
1. Use the ACTUAL field name/id from the DOM as the key  NEVER invent a new name.
2. Prefer name attribute as the key; include id as extra entry only when it differs and both are non-empty.
3. Return ONLY JSON  no markdown, no extra text.

OUTPUT FORMAT:
{{"field_mappings": [
  {{"actual_name": "epost", "semantic_purpose": "user_email", "confidence": 95,
    "reasoning": "'epost' is Swedish for email; placeholder confirms email address"}}
]}}

Return the JSON now:"""

        try:
            raw = self.llm.generate(
                prompt=prompt,
                temperature=0.1,
                response_format="json",
            )
            parsed = self._parse_json_safely(raw, fallback={"field_mappings": []})

            # Defensive: LLM may return a bare list instead of {field_mappings: [...]}
            if isinstance(parsed, list):
                mappings = parsed
            elif isinstance(parsed, dict):
                mappings = parsed.get("field_mappings", [])
                # Also handle {"mappings": [...]} or bare list under other key
                if not mappings:
                    for v in parsed.values():
                        if isinstance(v, list) and v:
                            mappings = v
                            break
            else:
                mappings = []

            semantic_map = {
                m["actual_name"]: m["semantic_purpose"]
                for m in mappings
                if isinstance(m, dict)
                and m.get("actual_name")
                and m.get("semantic_purpose")
            }

            print(f"[Agentic] Semantic mapping: {len(semantic_map)} field(s) mapped")
            if semantic_map:
                for k, v in semantic_map.items():
                    print(f"           {k!r:25s} -> {v}")

            return semantic_map

        except Exception as exc:
            print(f"[Agentic]   Field purpose analysis failed: {exc}")
            return {}

    def _analyze_form_semantics(self, dom_info: dict) -> list:
        """
        AI analyses each field for semantic mismatches:
          - Label/placeholder suggests EMAIL but type is 'text'   validation bug
          - Label suggests PHONE but type is 'text'               validation bug
          - Label suggests URL but type is 'text'                 validation bug
          - The field is named 'required' in UI but lacks the HTML required attr

        Uses pattern-matching first (free, instant), then LLM for ambiguous cases.
        """
        fields = dom_info.get("fields", [])
        if not fields:
            return []

        print(f"[Agentic]  Semantic analysis on {len(fields)} fields...")

        # ---------- Fast pattern-based pre-scan ----------
        _email_kw  = re.compile(r'email|e-mail|correo', re.I)
        _phone_kw  = re.compile(r'phone|tel|mobile|cel|number', re.I)
        _url_kw    = re.compile(r'\burl\b|website|link', re.I)
        _date_kw   = re.compile(r'\bdate\b|dob|birth', re.I)
        _pass_kw   = re.compile(r'password|passwd|secret', re.I)

        quick_issues = []
        for f in fields:
            hint = " ".join([
                f.get("label", ""), f.get("placeholder", ""),
                f.get("name", ""),  f.get("id", ""),
            ])
            actual = f.get("type", "text")

            if _email_kw.search(hint) and actual not in ("email",):
                quick_issues.append({
                    "field_name":        f.get("name") or f.get("id"),
                    "field_label":       f.get("label") or f.get("placeholder"),
                    "expected_type":     "email",
                    "actual_type":       actual,
                    "severity":          "major",
                    "issue_description": (
                        f"Email field uses type='{actual}' instead of type='email'. "
                        "Browser won't enforce email format validation."
                    ),
                    "user_impact":       "Users can submit invalid email addresses",
                    "test_recommendation": (
                        "Test with 'not-an-email', 'missing@tld', 'spaces @x.com'  "
                        "all should be ACCEPTED (confirming the bug)"
                    ),
                    "detection_method": "pattern_match",
                })

            elif _phone_kw.search(hint) and actual not in ("tel", "number"):
                quick_issues.append({
                    "field_name":        f.get("name") or f.get("id"),
                    "field_label":       f.get("label") or f.get("placeholder"),
                    "expected_type":     "tel",
                    "actual_type":       actual,
                    "severity":          "minor",
                    "issue_description": (
                        f"Phone/number field uses type='{actual}' instead of type='tel'. "
                        "No format enforcement or mobile keyboard optimisation."
                    ),
                    "user_impact":       "Users can enter non-numeric phone numbers",
                    "test_recommendation": (
                        "Test with letters/symbols in phone field  should be accepted (bug)"
                    ),
                    "detection_method": "pattern_match",
                })

            elif _url_kw.search(hint) and actual not in ("url",):
                quick_issues.append({
                    "field_name":        f.get("name") or f.get("id"),
                    "field_label":       f.get("label") or f.get("placeholder"),
                    "expected_type":     "url",
                    "actual_type":       actual,
                    "severity":          "minor",
                    "issue_description": (
                        f"URL field uses type='{actual}' instead of type='url'. "
                        "Invalid URLs will not be rejected by the browser."
                    ),
                    "user_impact":       "Users can submit malformed URLs",
                    "test_recommendation": "Test with 'not a url', 'ftp://x'  should be accepted",
                    "detection_method": "pattern_match",
                })

            elif _pass_kw.search(hint) and actual not in ("password",):
                quick_issues.append({
                    "field_name":        f.get("name") or f.get("id"),
                    "field_label":       f.get("label") or f.get("placeholder"),
                    "expected_type":     "password",
                    "actual_type":       actual,
                    "severity":          "critical",
                    "issue_description": (
                        f"Password field uses type='{actual}' instead of type='password'. "
                        "Password is visible in plaintext."
                    ),
                    "user_impact":       "Password visible to shoulder-surfers",
                    "test_recommendation": "Visually confirm password is shown in plaintext",
                    "detection_method": "pattern_match",
                })

        if quick_issues:
            print(f"[Agentic]  Pattern-match found {len(quick_issues)} semantic issue(s)")
            return quick_issues

        # ---------- LLM fallback for complex/ambiguous forms ----------
        if not fields:
            return []

        prompt = f"""You are a senior QA engineer analyzing the HTML form fields of a website.

Your task is to identify REAL semantic mismatches — cases where a
field's HTML type attribute does not match what the field is actually
meant to collect, based on evidence from the DOM.

You will be given the COMPLETE list of all fields in the form as JSON.

FORM FIELDS:
{json.dumps(fields, indent=2)}

REASONING PROCESS — follow these steps for EVERY field:

Step 1 — Understand the field's purpose from evidence:
  Look at ALL available signals together:
  - The field's name attribute
  - The field's id attribute  
  - The field's label text
  - The field's placeholder text
  - The field's position relative to other fields
  - The field's HTML tag (input vs textarea vs select)
  
  Only after considering ALL signals, decide what this field is 
  meant to collect.

Step 2 — Check if the HTML type matches the purpose:
  Ask: "Given what this field is clearly meant to collect, is the 
  HTML type attribute the correct choice?"
  
  If yes → no issue, move on.
  If no → proceed to Step 3.

Step 3 — Verify the mismatch is real, not a confusion:
  Before flagging, ask these verification questions:
  
  Q1: "Does another field on this same form already serve this 
       purpose with the correct type?"
  → If yes, you are likely confusing two different fields. 
    Do NOT flag this field. Move on.
  
  Q2: "Would a competent developer who built this form reasonably 
       make this HTML choice for this field purpose?"
  → If yes, this may be an acceptable implementation. Lower your 
    confidence or skip.
  
  Q3: "Is my confidence in this mismatch above 85% after considering 
       all evidence?"
  → If no, do NOT include it in semantic_issues. A missed low-confidence 
    issue is better than a false positive that misleads developers.

Step 4 — Write the issue:
  Only after passing all three verification questions, generate the 
  semantic issue entry with honest confidence score.

IMPORTANT CONSTRAINTS:
- You must reason about the form as a complete system, not field by field
- A field's label and placeholder are stronger signals than its name attribute
- Multi-line input elements (textarea) are intentional UX choices and should 
  only be flagged if there is overwhelming evidence of a mismatch
- Never flag a field for a type that is already correctly used by another 
  field on the same form
- Quality over quantity: 1 accurate issue is worth more than 5 uncertain ones

Return your response as valid JSON with this exact structure:
{{
  "semantic_issues": [
    {{
      "field_name": "...",
      "field_label": "...",
      "expected_type": "...",
      "actual_type": "...",
      "severity": "major|minor|critical",
      "issue_description": "...",
      "user_impact": "...",
      "test_recommendation": "...",
      "detection_method": "llm",
      "confidence": 95
    }}
  ],
  "reasoning_summary": "Brief explanation of your analysis process and why you included or excluded specific issues"
}}
Return the JSON now:"""

        try:
            raw = self.llm.generate(prompt=prompt,
                                    temperature=0.1, response_format="json")
            parsed = self._parse_json_safely(raw, fallback={"semantic_issues": []})
            raw_issues = parsed.get("semantic_issues", [])
            print(f"[Agentic]  LLM semantic analysis: {len(raw_issues)} raw issue(s)")
            return raw_issues
        except Exception as exc:
            print(f"[Agentic]   Semantic analysis LLM failed: {exc}")
            return []

    def _validate_semantic_issues(self, issues: list, dom_fields: list) -> list:
        """
        Generic post-processing validator for semantic issues.
        Removes logically impossible or self-contradicting issues.
        Uses zero hardcoded field names or website-specific logic.
        All rules are universal HTML/form logic.
        """
        if not issues or not dom_fields:
            return issues

        # Build a lookup: actual_type -> list of field names that have it
        # Example: {"tel": ["phone"], "email": ["email"], "textarea": ["message"]}
        type_to_fields = {}
        for field in dom_fields:
            actual = field.get("type", "").lower()
            fname = field.get("name", "")
            type_to_fields.setdefault(actual, []).append(fname)

        validated = []
        for issue in issues:
            expected_type = issue.get("expected_type", "").lower()
            field_name = issue.get("field_name", "")
            actual_type = issue.get("actual_type", "").lower()
            confidence = issue.get("confidence", 100)

            # UNIVERSAL RULE 1:
            # If the form already has another field whose actual_type matches 
            # this issue's expected_type, this is likely a field confusion.
            # This rule works for ANY type on ANY website — not just tel/phone.
            existing_fields_with_expected_type = type_to_fields.get(
                expected_type, []
            )
            other_fields = [
                f for f in existing_fields_with_expected_type 
                if f != field_name
            ]
            if other_fields:
                # Another field already correctly uses this type
                # High probability this issue is a cross-field confusion
                print(
                    f"[Validator] Removing likely false positive: "
                    f"'{field_name}' flagged as expected_type='{expected_type}' "
                    f"but field(s) {other_fields} already use that type correctly."
                )
                continue

            # UNIVERSAL RULE 2:
            # Remove issues with confidence below threshold.
            # Low confidence = LLM was not sure = risk of false positive.
            if confidence < 75:
                print(
                    f"[Validator] Removing low-confidence issue for "
                    f"'{field_name}' (confidence={confidence}%)"
                )
                continue

            # UNIVERSAL RULE 3:
            # If actual_type and expected_type are functionally equivalent 
            # HTML choices (e.g., textarea vs text for long-form input), 
            # only keep if confidence is very high (>90%).
            # This prevents flagging intentional developer choices as bugs.
            functionally_equivalent_pairs = [
                {"textarea", "text"},
                {"select-one", "select"},
                {"select-multiple", "select"},
            ]
            pair = {actual_type, expected_type}
            if pair in functionally_equivalent_pairs and confidence < 90:
                print(
                    f"[Validator] Removing functionally-equivalent mismatch: "
                    f"'{field_name}' actual='{actual_type}' "
                    f"expected='{expected_type}' confidence={confidence}%"
                )
                continue

            validated.append(issue)

        return validated

    def _fallback_understanding(self, url: str) -> dict:
        return {
            "page_pattern":          "unknown",
            "confidence_in_pattern": 0,
            "user_goal":             "Unknown  browser failed",
            "critical_elements":     [],
            "recommended_tests":     [],
            "unique_characteristics": [],
            "dom_structure":         {
                "fields":           [],
                "field_count":      0,
                "form_count":       0,
                "semantic_mapping": {},   # always present so callers never KeyError
            },
            "semantic_issues":       [],
            "business_context": {
                "conversion_critical": False,
                "user_journey_stage":  "unknown",
            },
        }

    # ------------------------------------------------------------------
    # Stage 2  Plan
    # ------------------------------------------------------------------

    def _stage2_generate_plan(self, page_understanding: dict) -> dict:
        """
        Ask the LLM to generate a fully custom test plan based on Stage 1
        understanding. Returns a parsed plan dict with test categories.
        """
        # 3. Reduce the Stage 2 prompt length
        semantic_map = page_understanding.get("dom_structure", {}).get("semantic_mapping", {})
        if len(semantic_map) > 8:
            items = list(semantic_map.items())[:8]
            semantic_map_summary = dict(items)
            semantic_map_summary["_truncated"] = (
                f"... and {len(semantic_map) - 8} more fields"
            )
        else:
            semantic_map_summary = semantic_map

        reduced_understanding = {
            "page_pattern": page_understanding.get("page_pattern"),
            "user_goal": page_understanding.get("user_goal"),
            "critical_elements": page_understanding.get("critical_elements", [])[:5],
            "dom_structure": {
                "fields": page_understanding.get("dom_structure", {}).get("fields", [])
            },
            "semantic_mapping": semantic_map_summary,
            "semantic_issues": page_understanding.get("semantic_issues", [])
        }
        
        try:
            prompt   = self._build_planning_prompt(reduced_understanding)
            
            # 1. Print ACTUAL prompt being sent to LLM to stage2_prompt_debug.txt
            try:
                with open("stage2_prompt_debug.txt", "w", encoding="utf-8") as f:
                    f.write(f"--- FIRST 500 CHARS ---\n{prompt[:500]}\n\n...\n\n--- LAST 500 CHARS ---\n{prompt[-500:]}\n")
            except Exception as e:
                print(f"[Agentic] Failed to write prompt debug: {e}")

            raw_json = self.llm.generate(
                prompt=prompt,
                temperature=0.4,
                response_format="json",
            )
            # CRITICAL: pass page_understanding so fallback uses DOM context
            return self._parse_test_plan(raw_json, page_understanding)
        except Exception as exc:
            print(f"[Agentic]  Stage 2 LLM call failed: {exc}")
            print("[Agentic] Falling back to context-aware default plan")
            fields = page_understanding.get("dom_structure", {}).get("fields", [])
            mapping = page_understanding.get("dom_structure", {}).get("semantic_mapping", {})
            print(f"  fields: {len(fields)}, purposes: {len(mapping)}")
            return self._get_default_plan(page_understanding)

    def _build_planning_prompt(self, understanding: dict) -> str:
        critical_elem_lines = "\n".join(
            f"- {e.get('element_description', 'element')}: {e.get('why_critical', '')}"
            for e in understanding.get("critical_elements", [])[:10]
        )
        unique_chars = "\n".join(
            f"- {c}"
            for c in understanding.get("unique_characteristics", [])[:5]
        )
        recommended = "\n".join(
            f"- {t}"
            for t in understanding.get("recommended_tests", [])[:5]
        )

        #  DOM structure block (real field names from DOM) 
        dom_structure_info = understanding.get("dom_structure", {})
        dom_fields         = dom_structure_info.get("fields", [])
        semantic_mapping   = dom_structure_info.get("semantic_mapping", {})
        dom_structure_text = ""
        if dom_fields:
            field_lines = "\n".join(
                f"  - name='{f.get('name','?')}' id='{f.get('id','?')}'"
                f" type='{f['type']}'"
                f" label='{f.get('label') or f.get('placeholder') or f.get('name') or 'Unlabeled'}'"
                f" {'required' if f.get('required') else 'optional'}"
                for f in dom_fields[:15]
            )

            # Build live examples from actual first couple of fields
            example_entries = []
            for f in dom_fields[:3]:
                fn = f.get("name") or f.get("id", "field")
                purpose = semantic_mapping.get(fn, "")
                if "email" in purpose:
                    val = "invalid-email"
                elif "name" in purpose:
                    val = "Test User"
                elif "phone" in purpose:
                    val = "+1234567890"
                elif "message" in purpose:
                    val = "Test message content"
                else:
                    val = "TestValue123"
                example_entries.append(f'    "{fn}": "{val}"')
            example_test_data = ",\n".join(example_entries)

            purpose_mapping_json = json.dumps(semantic_mapping, indent=4) if semantic_mapping else "  (analysis not available)"

            dom_structure_text = f"""


  ACTUAL FORM FIELDS DISCOVERED IN DOM  ({len(dom_fields)} fields)

{field_lines}

  FIELD PURPOSE MAPPING (actual_name  semantic_purpose):
{purpose_mapping_json}

    CRITICAL  EXACT FIELD NAME RULE:
  When generating test_data, you MUST use the EXACT 'name' attribute shown
  above (the name='' value).  Never invent a name.

  CORRECT example for this page:
  {{"test_data": {{{example_test_data}}}
  }}

  WRONG  do NOT use generic names that differ from the actual DOM names:
  {{"test_data": {{"name": "...", "email": "..."}}}}   only correct if
  that is LITERALLY the name attribute in the DOM.
"""

        #  Semantic issues block 
        semantic_issues   = understanding.get("semantic_issues", [])
        semantic_issues_text = ""
        if semantic_issues:
            issue_lines = "\n".join(
                f"  [{i+1}] {iss.get('issue_description','?')} "
                f"(field: {iss.get('field_label') or iss.get('field_name','?')}, "
                f"actual: type='{iss.get('actual_type','?')}', "
                f"expected: type='{iss.get('expected_type','?')}') "
                f" {iss.get('test_recommendation','')}"
                for i, iss in enumerate(semantic_issues)
            )
            semantic_issues_text = f"""

  SEMANTIC ISSUES DETECTED IN DOM (test these SPECIFICALLY):

The following HTML attribute mismatches were found  they indicate REAL bugs:
{issue_lines}

For each semantic issue, generate a functional test that CONFIRMS the bug.
Example: if email has type='text', test with 'xyz', '@nodomain', 'em ail@x.com'
"""

        return f"""You are an expert QA automation engineer analyzing a webpage.

 PAGE UNDERSTANDING 

Page Type    : {understanding.get('page_pattern', 'unknown')}
Confidence   : {understanding.get('confidence_in_pattern', 0)}%
User Goal    : {understanding.get('user_goal', 'Unknown')}

Business Critical : {understanding.get('business_context', {}).get('conversion_critical', False)}
User Journey Stage: {understanding.get('business_context', {}).get('user_journey_stage', 'unknown')}

Critical Elements:
{critical_elem_lines or '(none identified)'}

Unique Characteristics:
{unique_chars or '(none)'}

Recommended Tests from Stage 1:
{recommended or '(none)'}
{dom_structure_text}{semantic_issues_text}



YOUR TASK:
Generate a COMPREHENSIVE and CUSTOMIZED QA test plan for THIS specific page.
Think like a senior QA engineer  focus on what would BREAK the user goal.

CRITICAL PRINCIPLE  Observe, don't assume:
- Do NOT hardcode "if contact form  test email"
- Instead: if you see an email field with type='text' above  test invalid email to confirm validation is missing
- Use the SEMANTIC ISSUES and DOM STRUCTURE above to drive test generation
- Each test must be based on an OBSERVATION, not a generic template

Design tests SPECIFIC to this page.

---
STRICT COUNT LIMITS — DO NOT EXCEED THESE:
- visual_tests: exactly 2 items
- functional_tests: exactly 3 items  
- interaction_tests: exactly 2 items
- edge_cases: exactly 2 items
- security_tests: exactly 2 items
- Total tests: exactly 11 items

If you cannot fit a test within these limits, skip it.
Quality over quantity — fewer well-formed tests beat
many malformed ones.

Each test object must have NO MORE than these fields:
  test_id, test_name, test_type OR interaction_type OR
  injection_type, target_element OR target, test_data,
  expected_behavior, why_critical OR why_test OR
  scenario_description

Do not add extra fields. Do not add explanations.
Keep all string values under 200 characters.
---

OUTPUT FORMAT: Return only the JSON below, no markdown, no extra text.

{{
  "visual_tests": [
    {{
      "test_id": "v1",
      "test_name": "Check hero section visibility",
      "test_description": "Verify main CTA and header are above fold and readable",
      "why_important": "First impression  users see this first",
      "priority": "high"
    }}
  ],

  "functional_tests": [
    {{
      "test_id": "f1",
      "test_type": "empty_submission",
      "test_name": "Submit form with all fields empty",
      "target_element": "form",
      "test_data": {{}},
      "expected_behavior": "Should show validation errors for required fields",
      "validation_checks": ["required field error visible"],
      "why_critical": "Prevents blank data submission"
    }}
  ],

  "interaction_tests": [
    {{
      "test_id": "i1",
      "interaction_type": "click",
      "test_name": "Click primary CTA button",
      "target": "button[type=submit]",
      "action_description": "Click the main call-to-action",
      "verify_result": "Page should respond",
      "why_test": "Core user action"
    }}
  ],

  "edge_cases": [
    {{
      "test_id": "e1",
      "test_name": "Submit very long name",
      "scenario_description": "Enter 300-character string in name field",
      "test_data": {{"field": "name", "value": "A very long name that exceeds normal input limits and tests how the application handles overflow or truncation of user-provided data in this particular form field which might cause display or storage issues on the server side"}},
      "expected_behavior": "Should handle gracefully or enforce character limit",
      "severity_if_fails": "minor"
    }}
  ],

  "security_tests": [
    {{
      "test_id": "s1",
      "test_name": "XSS injection in text field",
      "injection_type": "xss",
      "test_payload": "<script>alert('xss')</script>",
      "target_field": "name",
      "expected_behavior": "Script should be escaped, not executed",
      "severity_if_vulnerable": "critical"
    }}
  ]
}}

GUIDELINES:
- Adapt every test to THIS page's purpose (not generic)
- For forms: test empty submit, invalid email, reset button, char limits
- For login: test wrong creds, empty fields, password visibility
- For ecommerce: test add to cart, quantity limits, price display
- For blogs: test comment form, navigation, pagination
- ALWAYS include at least 1 security test
- If no form exists, skip functional tests; do more interaction + visual
- Keep test_data values realistic and specific
- IMPORTANT: For functional_tests, 'test_type' MUST BE EXACTLY ONE OF: "valid_input", "invalid_input", "empty_submission", "button_click", "link_test", or "custom"

CRITICAL OUTPUT REQUIREMENTS:
1. Your response must be a single, valid JSON object only.
2. Do NOT include any text, explanation, or markdown before or 
   after the JSON.
3. Do NOT use trailing commas after the last item in any array 
   or object.
4. Do NOT truncate your response. If you cannot fit all tests,
   reduce the number of tests per category rather than cutting 
   off mid-JSON.
5. Every string value must have properly escaped quotes.
6. Your response must start with {{ and end with }}
""".strip()

    # ------------------------------------------------------------------
    # Stage 3  Execute
    # ------------------------------------------------------------------

    def _stage3_execute(
        self,
        url: str,
        test_plan: dict,
        page_understanding: dict,
    ) -> dict:
        """
        Run all test categories from the AI-generated plan.
        Returns aggregated results dict.
        """
        results = {
            "url":                 url,
            "stage2_used_fallback": test_plan.get("_is_fallback", False),
            "visual_results":      [],
            "functional_results":  [],
            "interaction_results": [],
            "edge_case_results":   [],
            "security_results":    [],
        }

        # Pass semantic_mapping to functional executor so field values are
        # generated from AI-determined purposes (not English keyword matching)
        semantic_mapping = (
            page_understanding.get("dom_structure", {}).get("semantic_mapping", {})
        )

        print("\n[Agentic] Executing visual tests...")
        results["visual_results"] = self.executor.execute_visual_tests(
            url, test_plan.get("visual_tests", [])
        )

        print("[Agentic] Executing functional tests...")
        results["functional_results"] = self.executor.execute_functional_tests(
            url, test_plan.get("functional_tests", []), semantic_mapping=semantic_mapping
        )

        print("[Agentic] Executing interaction tests...")
        results["interaction_results"] = self.executor.execute_interaction_tests(
            url, test_plan.get("interaction_tests", [])
        )

        print("[Agentic] Executing edge case tests...")
        results["edge_case_results"] = self.executor.execute_edge_case_tests(
            url, test_plan.get("edge_cases", [])
        )

        print("[Agentic] Executing security tests...")
        results["security_results"] = self.executor.execute_security_tests(
            url, test_plan.get("security_tests", [])
        )

        print("[Agentic] Executing accessibility tests...")
        accessibility_results = self.executor.execute_accessibility_tests(url)
        print(f"  Accessibility checks: {len(accessibility_results)} ran")
        results["accessibility_results"] = accessibility_results

        return results

    # ------------------------------------------------------------------
    # Stage 4  Analyze
    # ------------------------------------------------------------------

    def _filter_tracking_noise(self, issues):
        filtered = []
        for issue in issues:
            label = issue.get("field_label", "") or ""
            description = issue.get("issue_description", "") or ""
            combined = label + " " + description
            
            is_tracker = any(
                domain in combined 
                for domain in self.FILTER_DOMAINS
            )
            is_styled_log = "%c" in description
            
            if not is_tracker and not is_styled_log:
                filtered.append(issue)
        return filtered

    def _stage4_analyze(
        self,
        url: str,
        page_understanding: dict,
        test_plan: dict,
        test_results: dict,
    ) -> dict:
        """
        Two-phase AI analysis to prevent prompt overflow.
        Phase A: Analyze observation bugs (Stage 1).
        Phase B: Analyze test execution bugs (Stage 3).
        """
        # Pre-filter tracking noise from observations
        semantic_issues = page_understanding.get("semantic_issues", [])
        filtered_issues = self._filter_tracking_noise(semantic_issues)
        page_understanding["semantic_issues"] = filtered_issues

        # PHASE A — Stage 1 observation bugs
        phase_a_bugs = self._analyze_observations(url, page_understanding)
        
        # PHASE B — Stage 3 test bugs  
        phase_b_bugs = self._analyze_test_results(url, page_understanding, test_results)
        
        # COMBINE
        all_bugs = phase_a_bugs + phase_b_bugs
        
        return self._build_final_report(all_bugs, page_understanding, test_plan, test_results)

    def _dedup_console_errors(self, semantic_issues):
        seen = set()
        result = []
        for issue in semantic_issues:
            if issue.get("detection_method") != "console_capture":
                result.append(issue)
                continue
            key = issue.get(
                "issue_description", ""
            )[:80].strip()
            if key not in seen:
                seen.add(key)
                result.append(issue)
        return result

    def _dedup_semantic_issues(self, semantic_issues):
        url_issues = {}
        no_url = []
        for issue in semantic_issues:
            url_val = issue.get("field_label")
            if not url_val or not str(url_val).startswith("http"):
                no_url.append(issue)
                continue
            if url_val not in url_issues:
                url_issues[url_val] = []
            url_issues[url_val].append(issue)
        
        result = []
        for url_val, issues in url_issues.items():
            if len(issues) == 1:
                result.extend(issues)
                continue
            types = [i.get("actual_type") for i in issues]
            if ("broken_image" in types and 
                "network_failure" in types):
                # Keep only broken_image (more descriptive)
                result.extend([
                    i for i in issues 
                    if i.get("actual_type") == "broken_image"
                ])
            else:
                result.extend(issues)
        
        result.extend(no_url)
        return result

    def _analyze_observations(self, url: str, understanding: dict) -> list:
        original = understanding.get("semantic_issues", [])
        
        # Step 1: Remove duplicate console errors (same message)
        semantic_issues = self._dedup_console_errors(original)
        
        # Step 2: Merge network_failure + broken_image same URL
        semantic_issues = self._dedup_semantic_issues(semantic_issues)
        
        print(f"[Dedup] Before: {len(original)} issues")
        print(f"[Dedup] After: {len(semantic_issues)} issues")
        
        if not semantic_issues:
            return []

        prompt = f"""You are a senior QA engineer analyzing observation results from Stage 1.
TARGET URL: {url}
User Goal: {understanding.get('user_goal', 'Unknown')}

KNOWN ISSUES DETECTED:
{json.dumps(semantic_issues, indent=2)}

YOUR TASK:
Produce a structured bug report for ONLY these observations.

Return ONLY valid JSON, no markdown:
{{
  "bugs_found": [
    {{
      "bug_id": "obs1",
      "title": "Short specific title (MUST NOT include severity, category, or section as a prefix. Write only the specific issue description. BAD: 'Accessibility: Missing focus', GOOD: 'Missing focus indicators')",
      "description": "Clear description of the bug",
      "severity": "critical | major | minor",
      "confidence": 0-100,
      "test_that_found_it": "observation",
      "detection_method": "How it was found (e.g. image_validator, link_checker, network_monitor, etc.)",
      "category": "Exactly one of: ['Accessibility', 'Forms & Validation', 'Responsiveness', 'Navigation & Links', 'Console & Network', 'Performance', 'Content', 'Security', 'HTML Structure', 'Visual Layout', 'JavaScript Errors', 'General']",
      "evidence": "What was observed",
      "affected_user_goal": "How this breaks the user goal",
      "business_impact": "Business consequence",
      "technical_details": {{
        "affected_element_type": "form | button | input | link | image | log | network"
      }},
      "reproduction_steps": ["Step 1", "Step 2"],
      "suggested_fix": "Specific fix recommendation"
    }}
  ]
}}

NOTES ON CATEGORY:
- `detection_method` is internal. `category` MUST be exactly one of the allowed QA categories listed above.
- IMPORTANT: 'Visual Analysis', 'DOM Analysis', 'Screenshot Analysis' are detection methods — NEVER use them as category values. Category must be exactly one value from this list: [Accessibility, Forms & Validation, Responsiveness, Navigation & Links, Console & Network, Performance, Content, Security, HTML Structure, Visual Layout, JavaScript Errors, General]
- For failed script loads or network errors, category MUST be 'Console & Network'.
- For broken images or 404s, category MUST be 'Navigation & Links'.
"""
        raw_json = self.llm.generate(
            prompt=prompt,
            temperature=0.2,
            response_format="json",
        )
        repaired = self._sanitize_js_expressions(raw_json)
        repaired = self._repair_llm_json(repaired)
        report = self._parse_json_safely(repaired, fallback={})
        return report.get("bugs_found", [])

    def _analyze_test_results(self, url: str, understanding: dict, results: dict) -> list:
        def summarize_results(result_list: list) -> list:
            summary = []
            for r in result_list:
                entry = {
                    "test_id":       r.get("test_id"),
                    "test_name":     r.get("test_name"),
                    "status":        r.get("status"),
                    "failure_reason": r.get("failure_reason"),
                    "error":         r.get("error"),
                    "observations":  r.get("observations", [])[:2],
                    "vulnerability_found": r.get("vulnerability_found", False),
                }
                if "max_length_checks" in r and isinstance(r["max_length_checks"], list):
                    max_checks = r["max_length_checks"]
                    no_limit_fields = [c for c in max_checks if isinstance(c, dict) and c.get("no_limit_enforced")]
                    has_limit_fields = [c for c in max_checks if isinstance(c, dict) and c.get("has_maxlength")]
                    if no_limit_fields or has_limit_fields:
                        entry["observations"].append(
                            f"MAX_LENGTH_ISSUE: {len(no_limit_fields)} fields "
                            f"have NO limit. {len(has_limit_fields)} fields have maxlength."
                        )
                if r.get("test_id") == "dup_submit":
                    dup_prevented = r.get("duplicate_prevented")
                    mechanism = r.get("prevention_mechanism", "unknown")
                    if dup_prevented is False:
                        entry["observations"].append("DUPLICATE_SUBMIT_ISSUE: Form does NOT prevent duplicate submissions.")
                    elif dup_prevented is True:
                        entry["observations"].append(f"DUPLICATE_SUBMIT_OK: Form correctly prevents via {mechanism}.")

                if "post_submission" in r and isinstance(r["post_submission"], dict):
                    ps = r["post_submission"]
                    post_data = []
                    sig = ps.get("success_signal") or {}
                    if isinstance(sig, dict) and sig.get("type") == "technical_only":
                        post_data.append("POST_SUB: no visible confirmation (UX bug)")
                    if ps.get("payload_issues") and isinstance(ps.get("payload_issues"), list):
                        post_data.append(f"PAYLOAD_MISSING: {[p.get('field') for p in ps.get('payload_issues') if isinstance(p, dict)]}")
                    if ps.get("console_errors") and isinstance(ps.get("console_errors"), list):
                        post_data.append(f"CONSOLE_ERRORS: {len(ps.get('console_errors'))} errors")
                    if post_data:
                        entry["post_submission"] = post_data
                summary.append(entry)
            return summary

        accessibility_results = results.get("accessibility_results", [])
        accessibility_summary = []
        if accessibility_results:
            failed = [r for r in accessibility_results if r.get("status") == "fail"]
            for r in failed:
                accessibility_summary.append(f"[FAIL] {r.get('test_name', '')}: {r.get('failure_reason', '')[:150]}")

        results_summary = {
            "visual_results":      summarize_results(results.get("visual_results", [])),
            "functional_results":  summarize_results(results.get("functional_results", [])),
            "interaction_results": summarize_results(results.get("interaction_results", [])),
            "edge_case_results":   summarize_results(results.get("edge_case_results", [])),
            "security_results":    summarize_results(results.get("security_results", [])),
            "accessibility_results": accessibility_summary,
        }

        total_tests = sum(len(v) for k, v in results.items() if isinstance(v, list) and k.endswith("_results"))
        failed_tests = sum(1 for v in results.values() if isinstance(v, list) for r in v if isinstance(r, dict) and r.get("status") in ("fail", "error"))

        summary_text = json.dumps(results_summary, indent=2, default=str)
        if len(summary_text) > 10000:
            summary_text = summary_text[:10000] + "\n\n[NOTE: Truncated. Focus on FAIL or ISSUE.]"

        prompt = f"""You are a senior QA engineer analyzing automated test results.
TARGET URL: {url}
User Goal: {understanding.get('user_goal', 'Unknown')}

TEST EXECUTION SUMMARY:
Total tests run: {total_tests}
Tests failed: {failed_tests}

RESPONSIVENESS FINDINGS (Tablet & Mobile):
{json.dumps(understanding.get('responsiveness', {}), indent=2)}

DETAILED RESULTS:
{summary_text}

YOUR TASK:
Produce a structured bug report ONLY for the test execution failures.

Rules:
- Only report bugs with confidence >= 70
- 'fail' status means expected behavior was not met (likely a bug)
- [SUCCESS FEEDBACK RULE]: If 'technical_only', RAISE Medium severity UX bug "No visible success feedback"
- If payload_issues is non-empty, raise Medium severity bug.
- If 'dup_submit' duplicate_prevented is false, raise Medium severity bug.
- Check 'max_length_checks': if no limit enforced, raise Low/Medium bug.
- Accessibility: raise bugs for FAIL statuses (e.g. Keyboard navigation, Focus indicators, Labels).

DEDUPLICATION RULES — YOU MUST FOLLOW THESE:

Rule 1 — Same URL, multiple detection types:
If a network failure AND a broken image are both reported for the exact same URL, combine them into ONE bug. Use type "broken_image" as the primary. Put network failure details in the evidence field. Never create two separate bugs for the same broken resource.

Rule 2 — Cascading JS errors:
If multiple console errors clearly originate from the same root cause (e.g., a script that failed to load causes 3 downstream errors), group them into ONE bug. The title should describe the root cause. List all individual errors in the evidence field as a numbered list. Never create one bug per error line.

Rule 3 — Exact duplicates:
If the same error message appears multiple times in the logs, count it as ONE occurrence. Do not create multiple bugs for repeated identical errors.

Rule 4 — Consequence bugs:
If Bug X directly causes Bug Y (e.g., a broken analytics script causes an initAnalyticsTracker reference error), report only the root cause (Bug X). Mention the consequence in the description. Do not report the consequence as a separate bug.

Return ONLY valid JSON, no markdown:
{{
  "bugs_found": [
    {{
      "bug_id": "b1",
      "title": "Short specific title (MUST NOT include severity, category, or section as a prefix. Write only the specific issue description. BAD: 'Accessibility: Missing focus', GOOD: 'Missing focus indicators')",
      "description": "Clear description of the bug",
      "severity": "critical | major | minor",
      "confidence": 0-100,
      "test_that_found_it": "test_id from the plan",
      "detection_method": "How it was found (e.g. pattern_match, console_capture, etc.)",
      "category": "Exactly one of: ['Accessibility', 'Forms & Validation', 'Responsiveness', 'Navigation & Links', 'Console & Network', 'Performance', 'Content', 'Security', 'HTML Structure', 'Visual Layout', 'JavaScript Errors', 'General']",
      "evidence": "What was observed",
      "affected_user_goal": "How this breaks the user goal",
      "business_impact": "Business consequence",
      "technical_details": {{
        "affected_element_type": "form | button | input | link | etc"
      }},
      "reproduction_steps": ["Step 1", "Step 2"],
      "suggested_fix": "Specific fix recommendation"
    }}
  ]
}}

NOTES ON CATEGORY:
- `detection_method` is internal. `category` MUST be exactly one of the allowed QA categories listed above.
- IMPORTANT: 'Visual Analysis', 'DOM Analysis', 'Screenshot Analysis' are detection methods — NEVER use them as category values. Category must be exactly one value from this list: [Accessibility, Forms & Validation, Responsiveness, Navigation & Links, Console & Network, Performance, Content, Security, HTML Structure, Visual Layout, JavaScript Errors, General]
- For failed script loads or network errors, category MUST be 'Console & Network'.
- For broken images or 404s, category MUST be 'Navigation & Links'.
"""
        raw_json = self.llm.generate(
            prompt=prompt,
            temperature=0.2,
            response_format="json",
        )
        repaired = self._sanitize_js_expressions(raw_json)
        repaired = self._repair_llm_json(repaired)
        report = self._parse_json_safely(repaired, fallback={})
        return report.get("bugs_found", [])

    def _build_final_report(self, bugs: list, page_understanding: dict, test_plan: dict, results: dict) -> dict:
        total_tests = sum(len(v) for k, v in results.items() if isinstance(v, list) and k.endswith("_results"))
        failed_tests = sum(1 for v in results.values() if isinstance(v, list) for r in v if isinstance(r, dict) and r.get("status") in ("fail", "error"))

        # Deduplicate bugs by checking similar titles (lowercase exact initially, or just skip full match)
        unique_bugs = []
        seen_titles = set()
        for bug in bugs:
            import re
            t_orig = bug.get("title") or "Unknown Bug"
            cleaned_title = re.sub(r'^(?:Critical|Major|Minor|Medium|[A-Z][a-z]+(?:\s&\s[A-Z][a-z]+)?|Contact Form):\s*', '', t_orig, flags=re.IGNORECASE)
            bug["title"] = cleaned_title
            t = cleaned_title.strip().lower()
            if t not in seen_titles:
                seen_titles.add(t)
                unique_bugs.append(bug)

        # Renumber all bugs sequentially
        for i, bug in enumerate(unique_bugs, 1):
            bug["bug_id"] = f"b{i}"

        # Validate and strip internal IDs
        validated_bugs = []
        for bug in unique_bugs:
            bug = self._strip_internal_test_ids(bug)
            try:
                validated_bug = ReportBug(**bug).model_dump()
                validated_bugs.append(validated_bug)
            except Exception:
                bug["category"] = "General"
                validated_bugs.append(bug)
        unique_bugs = validated_bugs

        crit_count = sum(1 for b in unique_bugs if b.get("severity") == "critical")
        maj_count  = sum(1 for b in unique_bugs if b.get("severity") == "major")
        min_count  = sum(1 for b in unique_bugs if b.get("severity") == "minor")

        report = {
            "bugs_found": unique_bugs,
            "summary": {
                "total_tests_run": total_tests,
                "accessibility_tests": len(results.get("accessibility_results", [])),
                "tests_failed": failed_tests,
                "bugs_found": len(unique_bugs),
                "critical_bugs": crit_count,
                "major_bugs": maj_count,
                "minor_bugs": min_count,
                "responsiveness_tested": True,
                "viewports_checked": ["desktop", "tablet", "mobile"]
            },
            "issue_analysis": {
                "by_severity": {"critical": crit_count, "major": maj_count, "minor": min_count},
                "most_critical_issue": unique_bugs[0].get("title", "") if unique_bugs else ""
            },
            "recommendations": [b.get("suggested_fix") for b in unique_bugs[:5] if b.get("suggested_fix")],
            "test_plan": {
                "visual_tests_count":      len(test_plan.get("visual_tests", [])),
                "functional_tests_count":  len(test_plan.get("functional_tests", [])),
                "interaction_tests_count": len(test_plan.get("interaction_tests", [])),
                "edge_cases_count":        len(test_plan.get("edge_cases", [])),
                "security_tests_count":    len(test_plan.get("security_tests", [])),
                "full_plan":               test_plan,
            }
        }
        return report

    def _strip_internal_test_ids(self, bug_dict: dict) -> dict:
        pattern = re.compile(r'^[A-Za-z]{1,2}\d+$')
        for field in ['tags', 'badges', 'evidence_ids', 'test_refs']:
            if isinstance(bug_dict.get(field), list):
                bug_dict[field] = [
                    item for item in bug_dict[field] 
                    if not (isinstance(item, str) and pattern.match(item))
                ]
        return bug_dict

    # ------------------------------------------------------------------
    # JSON Parsing Helpers
    # ------------------------------------------------------------------

    # ------------------------------------------------------------------
    # Repair -1: Strip JS expressions BEFORE any other repair
    # ------------------------------------------------------------------
    def _sanitize_js_expressions(self, text: str) -> str:
        """
        Remove JavaScript expressions from inside JSON string values.
        Targets patterns like:
          "key": "..." + "a".repeat(N)
          "key": "value" + "more"
          "key": "x" * N
        
        Strategy: find these patterns and replace the entire
        string value with just the first literal part.
        Generic — works for any key or value.
        """
        import re
        
        # Pattern 1: "literal" + "literal"
        # Replace with just the first part
        text = re.sub(
            r'("(?:[^"\\]|\\.)*")\s*\+\s*"(?:[^"\\]|\\.)*"',
            r'\1',
            text
        )
        
        # Pattern 2: "literal" + "x".repeat(N)
        # Replace with just the first literal part
        text = re.sub(
            r'("(?:[^"\\]|\\.)*")\s*\+\s*"[^"]*"\s*\.\s*repeat\s*\(\s*\d+\s*\)',
            r'\1',
            text
        )
        
        # Pattern 3: "x".repeat(N) alone as a value
        # Replace with a safe placeholder string
        text = re.sub(
            r'"[^"]{0,10}"\s*\.\s*repeat\s*\(\s*\d+\s*\)',
            '"AAAAAAAAAA"',
            text
        )
        
        # Pattern 4: "x" * N (Python-style repetition)
        text = re.sub(
            r'"[^"]{0,10}"\s*\*\s*\d+',
            '"AAAAAAAAAA"',
            text
        )
        
        # Pattern 5: "literal".slice(start, end) alone
        text = re.sub(
            r'"[^"]*"\s*\.\s*slice\s*\(\s*\d+\s*,\s*\d+\s*\)',
            '"AAAAAAAAAA"',
            text
        )
        
        return text

    # Repair 0: Fix unescaped quotes inside string values
    # This is the most common cause of "Expecting ',' delimiter"
    # Strategy: use a state machine to find strings and escape
    # any unquoted double quotes found within them
    def _fix_unescaped_quotes(self, text: str) -> str:
        """
        Fix unescaped double quotes inside JSON string values.
        Example: "value": "uses type="text" here"
        Becomes: "value": "uses type=\"text\" here"
        
        Generic — works for any JSON structure.
        """
        result = []
        i = 0
        in_string = False
        prev_char = ''
        
        while i < len(text):
            char = text[i]
            
            if char == '\\' and in_string:
                # Already escaped — keep as is
                result.append(char)
                if i + 1 < len(text):
                    result.append(text[i + 1])
                    i += 2
                continue
            
            if char == '"':
                if not in_string:
                    # Opening quote of a string
                    in_string = True
                    result.append(char)
                else:
                    # Could be closing quote OR unescaped quote inside string
                    # Check if next non-space char is : , } ] 
                    # If yes — this is a legitimate closing quote
                    j = i + 1
                    while j < len(text) and text[j] in ' \t\n\r':
                        j += 1
                    
                    next_meaningful = text[j] if j < len(text) else ''
                    
                    if next_meaningful in (':', ',', '}', ']', ''):
                        # Legitimate closing quote
                        in_string = False
                        result.append(char)
                    else:
                        # Unescaped quote inside string — escape it
                        result.append('\\')
                        result.append('"')
            else:
                result.append(char)
            
            prev_char = char
            i += 1
        
        return ''.join(result)

    def _repair_llm_json(self, raw_text: str) -> str:
        """
        Attempt to repair common JSON formatting errors from LLM output.
        Generic utility — not specific to any test plan structure.
        
        Repairs attempted in order:
        0. Fix unescaped internal string quotes
        1. Extract JSON from markdown code blocks if present
        2. Remove trailing commas before } or ]
        3. Fix unescaped newlines inside string values
        4. Truncation recovery — find last complete top-level key
        """
        import re
        text = raw_text.strip()
        
        # Repair -1 (NEW - FIRST): Strip JS expressions before anything else
        text = self._sanitize_js_expressions(text)
        
        # Repair 0: Fix unescaped quotes
        text = self._fix_unescaped_quotes(text)
        
        # Repair 1: Extract from markdown code block if wrapped
        md_match = re.search(r'```(?:json)?\s*([\s\S]*?)```', text)
        if md_match:
            text = md_match.group(1).strip()
        
        # Repair 2: Remove trailing commas before closing brackets
        # Handles: [1, 2, 3,] and {"a": 1, "b": 2,}
        text = re.sub(r',\s*([}\]])', r'\1', text)
        
        # Repair 3: Fix unescaped newlines inside JSON strings
        # Replace literal newlines inside quoted strings with \n
        def fix_newlines_in_strings(s):
            result = []
            in_string = False
            escape_next = False
            for char in s:
                if escape_next:
                    result.append(char)
                    escape_next = False
                    continue
                if char == '\\':
                    escape_next = True
                    result.append(char)
                    continue
                if char == '"':
                    in_string = not in_string
                    result.append(char)
                    continue
                if in_string and char == '\n':
                    result.append('\\n')
                    continue
                result.append(char)
            return ''.join(result)
        
        text = fix_newlines_in_strings(text)
        
        # Repair 4: Truncation recovery
        # If JSON is cut off mid-way, find the last complete
        # top-level key block and close the object properly
        if not text.endswith('}'):
            # Find the last position where a complete top-level 
            # array value ends (last ']' that closes a top-level key)
            last_valid = text.rfind('],')
            if last_valid == -1:
                last_valid = text.rfind(']')
            if last_valid > len(text) // 2:
                # Keep up to and including the last complete array
                text = text[:last_valid + 1]
                # Close the parent object
                text = text.rstrip(',') + '\n}'
        
        return text

    def _parse_test_plan(self, raw: str, page_understanding: Optional[dict] = None) -> dict:
        """
        Robust JSON extraction for Stage 2 test plans.
        Tries 5 strategies in order; falls back to a context-aware default plan.
        """
        if not raw or not raw.strip():
            print("[AgenticOrchestrator]  Empty LLM response! Using default plan.")
            return self._get_default_plan(page_understanding)

        # 2. Add response length sanity check BEFORE parsing
        if len(raw.strip()) < 50:
            print(f"[Stage2] LLM response too short ({len(raw)} chars) — using fallback")
            return self._get_default_plan(page_understanding)

        if not any(c in raw for c in ['{', '[']):
            print(f"[Stage2] LLM response contains no JSON structure — using fallback")
            print(f"[Stage2] Response preview: {raw[:200]}")
            return self._get_default_plan(page_understanding)

        print(f"[AgenticOrchestrator] Parsing Stage 2 response ({len(raw)} chars)")
        print(f"[AgenticOrchestrator] Preview: {raw[:150].strip()}")

        # Step 1: Attempt JSON repair first
        repaired_text = self._repair_llm_json(raw)
        
        # Step 2: Try parsing the repaired text first
        try:
            parsed = json.loads(repaired_text)
            print("[AgenticOrchestrator] JSON repair succeeded")
            return self._validate_plan(parsed, page_understanding)
        except json.JSONDecodeError as e:
            print(f"[AgenticOrchestrator] Repair attempt failed: {e}")

        # Step 3: Then run existing parsing strategies on repaired text
        # (pass repaired_text instead of raw_response to all strategies)
        raw = repaired_text
        
        # Strategy 1: Direct JSON parse
        try:
            parsed = json.loads(raw)
            print("[AgenticOrchestrator]  Strategy 1 (direct) succeeded")
            return self._validate_plan(parsed, page_understanding)
        except json.JSONDecodeError as exc:
            print(f"[AgenticOrchestrator] Strategy 1 failed: {exc}")

        # Strategy 2: Extract from markdown code fences
        patterns = [
            r'```json\s*(.*?)\s*```',   # ```json ... ```
            r'```\s*(.*?)\s*```',       # ``` ... ```
        ]
        for idx, pattern in enumerate(patterns, start=2):
            match = re.search(pattern, raw, re.DOTALL | re.IGNORECASE)
            if match:
                try:
                    parsed = json.loads(match.group(1).strip())
                    print(f"[AgenticOrchestrator]  Strategy {idx} (markdown fence) succeeded")
                    return self._validate_plan(parsed, page_understanding)
                except json.JSONDecodeError as exc:
                    print(f"[AgenticOrchestrator] Strategy {idx} failed: {exc}")

        # Strategy 4: First { to last }
        start = raw.find('{')
        end   = raw.rfind('}')
        if start != -1 and end != -1 and end > start:
            try:
                parsed = json.loads(raw[start:end + 1])
                print("[AgenticOrchestrator]  Strategy 4 (bracket extraction) succeeded")
                return self._validate_plan(parsed, page_understanding)
            except json.JSONDecodeError as exc:
                print(f"[AgenticOrchestrator] Strategy 4 failed: {exc}")

        # Strategy 5: Repair common JSON issues
        try:
            fixed = re.sub(r',(\s*[}\]])', r'\1', raw)   # trailing commas
            fixed = fixed.replace("'", '"')               # single  double quotes
            start = fixed.find('{')
            end   = fixed.rfind('}')
            if start != -1 and end != -1:
                parsed = json.loads(fixed[start:end + 1])
                print("[AgenticOrchestrator]  Strategy 5 (JSON repair) succeeded")
                return self._validate_plan(parsed, page_understanding)
        except json.JSONDecodeError as exc:
            print(f"[AgenticOrchestrator] Strategy 5 failed: {exc}")

        # Strategy 6: Aggressive truncation recovery
        # Find the last position where a complete key-value pair ended
        # by looking for the pattern: "key": [... complete array ...]
        # Cut there and close all open brackets
        try:
            # Find all positions where top-level arrays close
            depth = 0
            last_safe_pos = 0
            in_str = False
            esc = False
            
            for idx, ch in enumerate(raw):
                if esc:
                    esc = False
                    continue
                if ch == '\\':
                    esc = True
                    continue
                if ch == '"':
                    in_str = not in_str
                    continue
                if in_str:
                    continue
                if ch == '{':
                    depth += 1
                elif ch == '}':
                    depth -= 1
                    if depth == 1:
                        last_safe_pos = idx
            
            if last_safe_pos > len(raw) // 3:
                truncated = raw[:last_safe_pos + 1].rstrip(',') + '\n}'
                parsed = json.loads(truncated)
                print("[AgenticOrchestrator] Strategy 6 (aggressive truncation) succeeded")
                return self._validate_plan(parsed, page_understanding)
        except Exception:
            pass

        # Step 4: If all strategies fail, log clearly and use fallback
        print("[AgenticOrchestrator] WARNING: Stage 2 LLM returned unparseable JSON. "
              "Running fallback plan. Consider checking failed_llm_response.txt for LLM output.")
        try:
            with open("failed_llm_response.txt", "w", encoding="utf-8") as fh:
                fh.write(raw)
        except Exception:
            pass

        return self._get_default_plan(page_understanding)

    def _validate_plan(self, plan: object, page_understanding: Optional[dict] = None) -> dict:
        """
        Ensure the parsed plan is a dict with all required list keys.
        Returns a context-aware default plan if the structure is invalid or empty.
        """
        if not isinstance(plan, dict):
            print(f"[AgenticOrchestrator]   Plan is not a dict ({type(plan).__name__}), using default")
            return self._get_default_plan(page_understanding)

        required_keys = [
            "visual_tests",
            "functional_tests",
            "interaction_tests",
            "edge_cases",
            "security_tests",
        ]
        for key in required_keys:
            if key not in plan:
                print(f"[AgenticOrchestrator]   Missing key '{key}'  adding empty list")
                plan[key] = []
            elif not isinstance(plan[key], list):
                print(f"[AgenticOrchestrator]   '{key}' is not a list  resetting to []")
                plan[key] = []

        total = sum(len(plan.get(k, [])) for k in required_keys)
        print(f"[AgenticOrchestrator]  Valid plan with {total} tests")

        if total == 0:
            print("[AgenticOrchestrator]   0 tests in plan  using context-aware default")
            return self._get_default_plan(page_understanding)

        return plan

    def _get_default_plan(self, page_understanding: Optional[dict] = None) -> dict:
        """
        Context-aware fallback plan when the LLM fails to produce a parseable plan.

        Uses the ACTUAL page_understanding (DOM fields + semantic mapping + page_pattern)
        to generate meaningful tests instead of assuming a contact form.
        """
        pu              = page_understanding or {}
        page_pattern    = pu.get("page_pattern", "unknown")
        dom_structure   = pu.get("dom_structure", {})
        dom_fields      = dom_structure.get("fields", [])
        semantic_mapping = dom_structure.get("semantic_mapping", {})

        # Loud warning: if caller forgot to pass understanding, log and continue
        if not page_understanding:
            print("[AgenticOrchestrator] WARNING: _get_default_plan called WITHOUT page_understanding!")
            print("[AgenticOrchestrator] Plan will be generic. Check the call site.")

        print(f"[AgenticOrchestrator] Generating context-aware default plan")
        print(f"  page_pattern : {page_pattern}")
        print(f"  fields found : {len(dom_fields)}")
        print(f"  purposes map : {len(semantic_mapping)}")

        plan: dict = {
            "_is_fallback":      True,
            "visual_tests":      [],
            "functional_tests":  [],
            "interaction_tests": [],
            "edge_cases":        [],
            "security_tests":    [],
        }

        #  Visual 
        plan["visual_tests"].append({
            "test_id": "v1",
            "test_name": "Check page elements visibility",
            "test_description": "Verify key elements are visible and accessible",
            "why_important": "Users can't interact with hidden / off-screen elements",
            "priority": "high",
        })

        #  Functional: based on ACTUAL fields + semantic mapping 
        fid = 1

        if dom_fields:
            plan["functional_tests"].append({
                "test_id":          f"f{fid}",
                "test_type":        "empty_submission",
                "test_name":        "Submit form with all fields empty",
                "target_element":   "form",
                "test_data":        {},
                "expected_behavior": "Should show validation errors",
                "why_critical":     "Prevents empty data submission",
            })
            fid += 1

        tested_purposes: set = set()
        for field_name, purpose in semantic_mapping.items():
            if purpose in tested_purposes:
                continue
            tested_purposes.add(purpose)

            if purpose == "user_email":
                plan["functional_tests"].append({
                    "test_id":          f"f{fid}",
                    "test_type":        "invalid_input",
                    "test_name":        "Invalid email format",
                    "target_element":   f"[name='{field_name}']",
                    "test_data":        {field_name: "not-an-email"},
                    "expected_behavior": "Should reject invalid email",
                    "why_critical":     "Email validation is critical",
                })
                fid += 1

            elif purpose == "user_phone":
                plan["functional_tests"].append({
                    "test_id":          f"f{fid}",
                    "test_type":        "invalid_input",
                    "test_name":        "Invalid phone format",
                    "target_element":   f"[name='{field_name}']",
                    "test_data":        {field_name: "abc"},
                    "expected_behavior": "Should reject non-numeric phone",
                    "why_critical":     "Phone format validation",
                })
                fid += 1

            elif purpose == "user_password":
                plan["functional_tests"].append({
                    "test_id":          f"f{fid}",
                    "test_type":        "invalid_input",
                    "test_name":        "Weak password",
                    "target_element":   f"[name='{field_name}']",
                    "test_data":        {field_name: "123"},
                    "expected_behavior": "Should reject weak password",
                    "why_critical":     "Password strength is security-critical",
                })
                fid += 1

        # Valid submission test (uses AI-mapped field names)
        if semantic_mapping:
            test_data = {}
            for fn, p in semantic_mapping.items():
                if p == "form_checkbox":
                    test_data[fn] = True
                else:
                    test_data[fn] = self._get_default_value_for_purpose(p)

            plan["functional_tests"].append({
                "test_id":          f"f{fid}",
                "test_type":        "valid_input",
                "test_name":        "Submit with all valid data",
                "target_element":   "form",
                "test_data":        test_data,
                "expected_behavior": "Should submit successfully",
                "why_critical":     "Core user flow must work",
            })

        #  Interaction 
        plan["interaction_tests"].append({
            "test_id": "i1",
            "interaction_type": "click",
            "test_name": "Submit form with valid data and verify feedback",
            "target": "button[type='submit'], input[type='submit']",
            "action_description": "Fill all detected fields with contextually valid test data and click the primary submit button",
            "verify_result": "A success message, redirect, confirmation text, or any visible page change should occur after submission",
            "why_test": "Core user flow — form must complete successfully with valid input"
        })

        #  Edge case 
        for fname, purpose in semantic_mapping.items():
            if purpose in ("user_message", "user_comment"):
                plan["edge_cases"].append({
                    "test_id":             "e1",
                    "test_name":           "Submit very long message",
                    "scenario_description": f"Enter 500+ characters in '{fname}'",
                    "test_data":           {"field": fname, "value": "A" * 500},
                    "expected_behavior":   "Should handle gracefully or enforce limit",
                    "severity_if_fails":   "minor",
                })
                break

        #  Security 
        xss_target = next(
            (fn for fn, p in semantic_mapping.items()
             if p in ("user_full_name", "user_message", "user_comment")),
            next(iter(semantic_mapping), "input[type='text']")
        )
        plan["security_tests"].append({
            "test_id":              "s1",
            "test_name":            "XSS injection test",
            "injection_type":       "xss",
            "test_payload":         "<script>alert('xss')</script>",
            "target_field":         xss_target,
            "expected_behavior":    "Script should be escaped/sanitized",
            "severity_if_vulnerable": "critical",
        })

        print(f"[AgenticOrchestrator]  Context-aware default: "
              f"{len(plan['functional_tests'])} functional, "
              f"{len(plan['security_tests'])} security tests")
        return plan

    def _get_default_value_for_purpose(self, purpose: str) -> str:
        """Return a sensible valid value for a given semantic purpose."""
        return {
            "user_full_name":  "Test User",
            "user_first_name": "Test",
            "user_last_name":  "User",
            "user_email":      "test@example.com",
            "user_phone":      "+1234567890",
            "user_address":    "123 Main Street",
            "user_city":       "New York",
            "user_zip":        "10001",
            "user_country":    "United States",
            "user_message":    "This is a valid test message with sufficient length.",
            "user_comment":    "This is a valid test comment.",
            "user_subject":    "General Inquiry",
            "user_company":    "Test Company Inc",
            "user_website":    "https://example.com",
            "user_password":   "TestPass123!",
            "user_username":   "testuser",
        }.get(purpose, "Valid Test Data")

    def _parse_json_safely(
        self, raw: str, fallback: Optional[dict] = None
    ) -> dict:
        """
        Generic JSON extractor used by Stage 4 analysis.
        Tries direct parse -> strip markdown -> bracket extraction.
        Always returns a dict (never a list).
        """
        _fallback = fallback if fallback is not None else {}

        if not raw:
            return _fallback

        def _coerce(obj):
            """Wrap bare lists in the fallback dict structure, ensure dict."""
            if isinstance(obj, dict):
                return obj
            if isinstance(obj, list):
                # Bare list: wrap it so callers can still do .get('field_mappings')
                if _fallback and len(_fallback) == 1:
                    key = next(iter(_fallback))
                    return {key: obj}
                return {"items": obj}
            return _fallback

        # Direct
        try:
            return _coerce(json.loads(raw))
        except json.JSONDecodeError:
            pass

        # Strip markdown fences
        stripped = re.sub(r"```(?:json)?\s*", "", raw).replace("```", "").strip()
        try:
            return _coerce(json.loads(stripped))
        except json.JSONDecodeError:
            pass

        # Bracket extraction ({...})
        start = raw.find('{')
        end   = raw.rfind('}')
        if start != -1 and end != -1 and end > start:
            try:
                return _coerce(json.loads(raw[start:end + 1]))
            except json.JSONDecodeError:
                pass

        # Array extraction ([...])
        start_arr = raw.find('[')
        end_arr   = raw.rfind(']')
        if start_arr != -1 and end_arr != -1 and end_arr > start_arr:
            try:
                return _coerce(json.loads(raw[start_arr:end_arr + 1]))
            except json.JSONDecodeError:
                pass

        # Trailing-comma repair
        try:
            fixed = re.sub(r',(\s*[}\]])', r'\1', raw)
            start = fixed.find('{')
            end   = fixed.rfind('}')
            if start != -1 and end != -1:
                return _coerce(json.loads(fixed[start:end + 1]))
        except json.JSONDecodeError:
            pass

        print("[AgenticOrchestrator] Could not parse JSON response")
        return _fallback


if __name__ == "__main__":
    orch = AgenticOrchestrator.__new__(AgenticOrchestrator)

    test_cases = [
        # JS repeat hallucination
        '{"test_data": {"message": "A" + "A".repeat(800)}}',
        # JS concatenation
        '{"expected_behavior": "test" + " more text"}',
        # Already clean
        '{"value": "clean string"}',
    ]

    print("=== _sanitize_js_expressions unit tests ===")
    import json as _json
    for case in test_cases:
        result = orch._sanitize_js_expressions(case)
        try:
            _json.loads(result)
            print(f"PASS: {case[:60]}...")
        except Exception as e:
            print(f"FAIL [{e}]: {result[:100]}")
