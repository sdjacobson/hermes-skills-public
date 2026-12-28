# Read a LinkedIn InMail thread from the persistent profile and print its text.
# Usage: PYTHONPATH=scripts .venv/bin/python scripts/read_linkedin_thread.py "Sender Name" [more names...]
#        (or pass a thread URL as an argument instead of a name)
import os, sys, time
from playwright.sync_api import sync_playwright

PROFILE = os.environ.get("LINKEDIN_PROFILE", "/home/scott/code/job-agent/.browser_profile")
ARGS = sys.argv[1:]
if not ARGS:
    sys.exit("pass sender name(s) or messaging/thread URLs")

lock = os.path.join(PROFILE, "SingletonLock")
if os.path.exists(lock):
    # A running daemon instance owns the profile; clear only if it is stale.
    try:
        os.remove(lock)
    except OSError as e:
        print(f"warning: could not clear SingletonLock ({e}) — a browser may be using this profile")

with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(PROFILE, headless=True)
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto("https://www.linkedin.com/messaging/", wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(4000)
    for target in ARGS:
        if "messaging/thread/" in target:
            page.goto(target if target.startswith("http") else f"https://www.linkedin.com{target}",
                      wait_until="domcontentloaded", timeout=60000)
        else:
            item = None
            for li in page.query_selector_all("li.msg-conversation-listitem"):
                if li.inner_text().strip().startswith(target):
                    item = li
                    break
            if not item:
                print(f"NOT FOUND in inbox: {target}")
                continue
            link = item.query_selector(".msg-conversation-listitem__link") or item
            link.click(timeout=10000)          # trusted click — JS click does not commit
            page.wait_for_timeout(4000)
        body = page.inner_text("body")
        k = body.find("Load more conversations")
        print(f"=== {target} — {page.url}")
        print(body[k:][:4000] if k != -1 else body[:4000])
    ctx.close()
