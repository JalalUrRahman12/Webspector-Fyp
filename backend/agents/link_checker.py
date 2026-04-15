"""
WebSpector Link Checker (Fix #2)
=================================
Validates all links on a page synchronously via requests.
Detects broken links (4xx), server errors, redirects, and external links.
"""

from __future__ import annotations

import re
import urllib.request
import urllib.error
import socket
from datetime import datetime
from typing import Dict, List
from urllib.parse import urljoin, urlparse


class LinkChecker:
    """
    Synchronous link validation that works inside the existing
    Playwright sync context used by TestExecutor.

    Usage:
        checker = LinkChecker()
        report  = checker.check_links_from_page(page, base_url)
    """

    TIMEOUT  = 8      # seconds per request
    MAX_LINKS = 50    # cap to avoid very long runs
    SKIP_SCHEMES = ("javascript:", "mailto:", "tel:", "#")

    def __init__(self) -> None:
        print("[LinkChecker] Initialized")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def check_links_from_page(self, page, base_url: str) -> Dict:
        """
        Extract all <a href> links from the already-open Playwright page
        and validate each one with a HEAD request.

        Args:
            page:     Open Playwright sync Page object.
            base_url: URL of the page (used to resolve relative links and
                      determine internal vs external).

        Returns:
            {
              'total_links': int,
              'checked': int,
              'results': [...],
              'analysis': {...}
            }
        """
        print(f"[LinkChecker] 🔗 Extracting links from {base_url}")
        t0 = datetime.utcnow()

        links = self._extract_links(page, base_url)
        print(f"[LinkChecker] Found {len(links)} unique links to check")

        results  = [self._check_link(lk) for lk in links[: self.MAX_LINKS]]
        analysis = self._analyze(results, base_url)

        secs = (datetime.utcnow() - t0).total_seconds()
        print(
            f"[LinkChecker] ✅ Done — {analysis['broken_count']} broken, "
            f"{analysis['warning_count']} warnings ({secs:.1f}s)"
        )

        return {
            "total_links": len(links),
            "checked": len(results),
            "duration_seconds": secs,
            "results": results,
            "analysis": analysis,
        }

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _extract_links(self, page, base_url: str) -> List[Dict]:
        raw = page.evaluate("""
            (baseUrl) => {
                const seen = new Set();
                const out  = [];
                document.querySelectorAll('a[href]').forEach(a => {
                    const href = a.href || '';
                    if (!href || seen.has(href)) return;
                    seen.add(href);
                    out.push({
                        href: href,
                        text: a.textContent.trim().substring(0, 80),
                        target: a.target || '_self'
                    });
                });
                return out;
            }
        """, base_url)

        base_parsed = urlparse(base_url)

        for lk in raw:
            href   = lk["href"]
            parsed = urlparse(href)

            lk["is_external"] = bool(parsed.netloc) and parsed.netloc != base_parsed.netloc
            lk["protocol"]    = parsed.scheme

        # filter out non-navigable hrefs
        return [
            lk for lk in raw
            if not any(lk["href"].startswith(s) for s in self.SKIP_SCHEMES)
        ]

    def _check_external_link_dns(self, url):
        """
        Quick DNS resolution check for external links.
        Generic — works for any domain.
        Returns: "ok", "broken", or "skipped"
        """
        try:
            from urllib.parse import urlparse
            parsed = urlparse(url)
            hostname = parsed.netloc
            if not hostname:
                return "skipped"
            
            # DNS resolution check with 5 second timeout
            socket.setdefaulttimeout(5)
            socket.gethostbyname(hostname)
            return "ok"  # DNS resolved — link likely works
            
        except socket.gaierror:
            # DNS failed — domain doesn't exist
            return "broken"
        except Exception:
            return "skipped"  # Unknown error — don't flag

    def _check_link(self, link: Dict) -> Dict:
        result = {
            **link,
            "status_code": None,
            "status": "unknown",
            "error": None,
            "redirect_url": None,
            "response_time_ms": None,
        }

        # Skip non-HTTP schemes
        if link.get("protocol") not in ("http", "https", ""):
            result["status"] = "skipped"
            return result

        # Check external links
        if link.get("is_external"):
            dns_result = self._check_external_link_dns(link["href"])
            from urllib.parse import urlparse
            hostname = urlparse(link["href"]).netloc
            print(f"[LinkChecker] External DNS check: {hostname} → {dns_result}")
            if dns_result == "broken":
                result["status"] = "broken"
                result["error"] = "DNS resolution failed — domain unreachable"
                result["status_code"] = None
            else:
                result["status"] = "external"
            return result

        t0 = datetime.utcnow()
        try:
            req = urllib.request.Request(
                link["href"],
                method="HEAD",
                headers={
                    "User-Agent": "WebSpector-LinkChecker/1.0",
                },
            )
            with urllib.request.urlopen(req, timeout=self.TIMEOUT) as resp:
                code = resp.status
                result["status_code"] = code
                result["response_time_ms"] = (
                    (datetime.utcnow() - t0).total_seconds() * 1000
                )

                if 200 <= code < 300:
                    result["status"] = "ok"
                elif 300 <= code < 400:
                    result["status"] = "redirect"
                    result["redirect_url"] = resp.getheader("Location", "")
                elif code == 404:
                    result["status"] = "broken"
                    result["error"]  = "404 Not Found"
                elif 400 <= code < 500:
                    result["status"] = "client_error"
                    result["error"]  = f"HTTP {code}"
                else:
                    result["status"] = "server_error"
                    result["error"]  = f"HTTP {code}"

        except urllib.error.HTTPError as exc:
            result["status_code"] = exc.code
            result["response_time_ms"] = (
                (datetime.utcnow() - t0).total_seconds() * 1000
            )
            if exc.code == 404:
                result["status"] = "broken"
                result["error"]  = "404 Not Found"
            elif exc.code >= 500:
                result["status"] = "server_error"
                result["error"]  = f"HTTP {exc.code}"
            else:
                result["status"] = "client_error"
                result["error"]  = f"HTTP {exc.code}"

        except urllib.error.URLError as exc:
            result["status"] = "error"
            result["error"]  = str(exc.reason)[:200]

        except Exception as exc:
            result["status"] = "error"
            result["error"]  = str(exc)[:200]

        return result

    def _analyze(self, results: List[Dict], base_url: str) -> Dict:
        analysis: Dict = {
            "by_status":      {},
            "broken_links":   [],
            "warnings":       [],
            "external_links": [],
            "broken_count":   0,
            "warning_count":  0,
            "ok_count":       0,
        }

        for r in results:
            s = r.get("status", "unknown")
            analysis["by_status"][s] = analysis["by_status"].get(s, 0) + 1

            if s == "broken":
                analysis["broken_count"] += 1
                analysis["broken_links"].append({
                    "href":  r["href"],
                    "text":  r.get("text", ""),
                    "error": r.get("error", "Not Found"),
                })
            elif s in ("client_error", "server_error", "error", "timeout"):
                analysis["warning_count"] += 1
                analysis["warnings"].append({
                    "href":        r["href"],
                    "text":        r.get("text", ""),
                    "issue":       r.get("error", s),
                    "status_code": r.get("status_code"),
                })
            elif s == "ok":
                analysis["ok_count"] += 1
            elif s == "external":
                analysis["external_links"].append({
                    "href":          r["href"],
                    "text":          r.get("text", ""),
                    "opens_new_tab": r.get("target") == "_blank",
                })

        return analysis
