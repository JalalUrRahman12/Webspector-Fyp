"""
WebSpector Image Validator (Fix #3)
=====================================
Detects broken images, missing alt text, WCAG issues,
oversized / unoptimised images from an already-open Playwright page.
"""

from __future__ import annotations

from datetime import datetime
from typing import Dict, List


class ImageValidator:
    """
    Validates all <img> elements on an already-open Playwright page.
    No extra browser session required — pass the existing sync Page object.

    Usage:
        validator = ImageValidator()
        report    = validator.validate_images(page, url)
    """

    def __init__(self) -> None:
        print("[ImageValidator] Initialized")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def validate_images(self, page, url: str) -> Dict:
        """
        Validate all images on the page.

        Returns:
            {
              'total_images': int,
              'images_with_issues': int,
              'issues': [...],
              'analysis': {...},
              'duration_seconds': float
            }
        """
        print(f"[ImageValidator] 🖼️  Validating images on {url}")
        t0 = datetime.utcnow()

        images = self._extract_images(page)
        print(f"[ImageValidator] Found {len(images)} image(s)")

        all_issues: List[Dict] = []
        images_with_issues = 0

        for img in images:
            img_issues = self._check_image(img)
            if img_issues:
                images_with_issues += 1
                all_issues.extend(img_issues)

        analysis = self._analyze(all_issues, images)
        secs     = (datetime.utcnow() - t0).total_seconds()

        print(f"[ImageValidator] ✅ {len(all_issues)} issue(s) found ({secs:.1f}s)")

        return {
            "total_images":       len(images),
            "images_with_issues": images_with_issues,
            "issues":             all_issues,
            "analysis":           analysis,
            "duration_seconds":   secs,
        }

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _extract_images(self, page) -> List[Dict]:
        return page.evaluate("""
            () => {
                const imgs = [];
                document.querySelectorAll('img').forEach((img, idx) => {
                    imgs.push({
                        src:              img.src || img.getAttribute('src') || '',
                        alt:              img.alt  || '',
                        has_alt:          img.hasAttribute('alt'),
                        width:            img.naturalWidth,
                        height:           img.naturalHeight,
                        displayed_width:  img.width,
                        displayed_height: img.height,
                        loaded:           img.complete && img.naturalWidth > 0,
                        loading:          img.loading || 'auto',
                        index:            idx,
                        location_hint:    img.closest('[id],[class]')
                                           ? (img.closest('[id]')?.id ||
                                              img.closest('[class]')?.className?.split(' ')[0])
                                           : 'unknown'
                    });
                });
                return imgs;
            }
        """)

    def _check_image(self, img: Dict) -> List[Dict]:
        issues: List[Dict] = []

        # 1. Broken image
        if not img["loaded"]:
            issues.append({
                "type":        "broken_image",
                "severity":    "critical",
                "image_src":   img["src"],
                "location":    f"img[{img['index']}] near '{img['location_hint']}'",
                "description": f"Image failed to load: {img['src']}",
                "user_impact": "Users see broken image placeholder",
                "fix":         "Verify the image URL is correct and accessible",
                "wcag":        "Affects WCAG 1.1.1 (Non-text Content)",
            })

        # 2. Missing alt text (WCAG 1.1.1 Level A)
        if not img["has_alt"] or (img.get("alt", "").strip() == "" and img["loaded"]):
            issues.append({
                "type":        "missing_alt_text",
                "severity":    "major",
                "image_src":   img["src"],
                "location":    f"img[{img['index']}] near '{img['location_hint']}'",
                "description": "Image missing alt text — screen readers cannot interpret it",
                "user_impact": "Screen reader users cannot understand image content",
                "fix":         'Add descriptive alt: <img alt="description">; '
                               'for decorative images use alt=""',
                "wcag":        "Violates WCAG 1.1.1 (Non-text Content) Level A",
            })

        # 3. Alt text too short (not empty "" which is valid for decorative)
        elif img["loaded"] and len(img["alt"].strip()) < 3 and img["alt"].strip() != "":
            issues.append({
                "type":        "insufficient_alt_text",
                "severity":    "minor",
                "image_src":   img["src"],
                "alt_current": img["alt"],
                "location":    f"img[{img['index']}]",
                "description": f"Alt text too short: '{img['alt']}'",
                "user_impact": "Insufficient description for screen reader users",
                "fix":         "Provide a meaningful description",
                "wcag":        "WCAG 1.1.1 quality issue",
            })

        # 4. Extremely large natural dimensions (performance)
        if img["loaded"] and (img["width"] > 4000 or img["height"] > 4000):
            issues.append({
                "type":        "oversized_image",
                "severity":    "minor",
                "image_src":   img["src"],
                "dimensions":  f"{img['width']}×{img['height']}",
                "location":    f"img[{img['index']}]",
                "description": f"Image resolution very high: {img['width']}×{img['height']}px",
                "user_impact": "Slow page load, excessive bandwidth usage",
                "fix":         "Resize before upload; consider WebP format",
                "wcag":        None,
            })

        # 5. Image served much larger than displayed (bandwidth waste)
        if (
            img["loaded"]
            and img["displayed_width"] > 0
            and img["width"] / img["displayed_width"] > 2.5
        ):
            ratio = round(img["width"] / img["displayed_width"], 1)
            issues.append({
                "type":           "unoptimized_image",
                "severity":       "minor",
                "image_src":      img["src"],
                "natural_size":   f"{img['width']}×{img['height']}",
                "displayed_size": f"{img['displayed_width']}×{img['displayed_height']}",
                "location":       f"img[{img['index']}]",
                "description":    f"Image {ratio}× larger than rendered size",
                "user_impact":    "Wasted bandwidth; slower page loads",
                "fix":            (
                    f"Serve at {img['displayed_width']}×{img['displayed_height']} "
                    "or use srcset for responsive images"
                ),
                "wcag":           None,
            })

        return issues

    def _analyze(self, issues: List[Dict], images: List[Dict]) -> Dict:
        analysis: Dict = {
            "by_type":        {},
            "by_severity":    {},
            "broken_images":  [],
            "missing_alt_text": [],
            "wcag_violations":  [],
        }

        for issue in issues:
            t = issue["type"]
            s = issue["severity"]
            analysis["by_type"][t]     = analysis["by_type"].get(t, 0) + 1
            analysis["by_severity"][s] = analysis["by_severity"].get(s, 0) + 1

            if t == "broken_image":
                analysis["broken_images"].append(issue)
            if t in ("missing_alt_text", "insufficient_alt_text"):
                analysis["missing_alt_text"].append(issue)
            if issue.get("wcag"):
                analysis["wcag_violations"].append(issue)

        # Accessibility score: penalise each missing-alt image
        n_missing = analysis["by_type"].get("missing_alt_text", 0)
        n_images  = len(images) or 1
        analysis["accessibility_score"] = max(
            0, round(100 - (n_missing / n_images * 100))
        )

        return analysis
