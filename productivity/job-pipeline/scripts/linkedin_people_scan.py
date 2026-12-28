# Referral-target scan: LinkedIn people search on the isolated persistent profile.
# Usage: .venv/bin/python scripts/linkedin_people_scan.py <company> [extra keyword ...]
import json, re, sys, os
from pathlib import Path
from playwright.sync_api import sync_playwright

PROFILE = str(Path(__file__).resolve().parent.parent / ".browser_profile")
lock = os.path.join(PROFILE, "SingletonLock")
if os.path.exists(lock):
    try:
        os.remove(lock)
    except OSError as e:
        print(f"warning: could not clear SingletonLock ({e}) — a browser may be using the profile")

company = sys.argv[1] if len(sys.argv) > 1 else "NVIDIA"
keywords = sys.argv[2:] or ["infrastructure", "site reliability", "platform engineering"]

FACETS = [("1st", '%5B%221%22%5D'), ("2nd", '%5B%222%22%5D')]
QUERIES = [(f, f"https://www.linkedin.com/search/results/people/?facetNetwork={q}&keywords={company}") for f, q in FACETS]
QUERIES += [("2nd", f"https://www.linkedin.com/search/results/people/?facetNetwork=%5B%222%22%5D&keywords={company}%20{k}") for k in keywords]

DEG = re.compile(r"^•?\s*\d(?:st|nd|rd|\+)$")


def parse(body, facet):
    # Result layout in body text: optional mutual-connection line, then name, then the
    # "• Nnd" marker, then title, then location. Index off the degree marker — it is not
    # the name line — and do not split on blank lines, which separate name from title.
    lines = [l.strip() for l in body.split("\n") if l.strip()]
    out, pending_mutual = [], ""
    for i, line in enumerate(lines):
        if "mutual connection" in line:
            pending_mutual = line
            continue
        if not DEG.match(line):
            continue
        deg = line.replace("• ", "").strip()
        out.append({"degree": deg, "name": lines[i - 1] if i else "",
                    "title": lines[i + 1] if i + 1 < len(lines) else "",
                    "location": lines[i + 2] if i + 2 < len(lines) else "",
                    "mutual": pending_mutual,
                    # LinkedIn falls back to other degrees when a facet has no results
                    "note": "" if deg == facet else "facet fallback"})
        pending_mutual = ""
    return out


with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(PROFILE, headless=True)
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    rows = []
    for facet, url in QUERIES:
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(9000)
        if "/login" in page.url or "authwall" in page.url:
            print(f"AUTHWALL on {url} — no li_at, re-login headed first")
            continue
        rows += parse(page.inner_text("body"), facet)
        page.evaluate("window.scrollBy(0, 3000)")
        page.wait_for_timeout(2500)
        rows += parse(page.inner_text("body"), facet)
    ctx.close()

seen = set()
uniq = [r for r in rows if (r["name"], r["degree"]) not in seen and not seen.add((r["name"], r["degree"]))]
print(json.dumps(uniq, indent=1))
print(f"count: {len(uniq)}")
