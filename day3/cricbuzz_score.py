"""Week 1 - Day 3 - Task 1: capture a live cricket score from Cricbuzz with Playwright.

Run:
    python cricbuzz_score.py              # headed: a browser window opens
    python cricbuzz_score.py --headless   # no window (Cricbuzz currently blocks this)

How the selectors were found (Inspect on cricbuzz.com):
    Each match on the homepage is a card:
        <a href="/live-cricket-scores/..." title="Australia vs New Zealand, 1st Test">
            <div class="flex justify-between ...">1st Test - ... <div>Test</div></div>   <- header
            <div class="flex flex-col ...">
                <div class="... justify-between">AUS ... <span>379</span></div>      <- one row per team
                <div class="... justify-between">NZ  ... <span>335-6</span></div>
            </div>
            <span class="text-cbLive ...">Day 3: ... trail by 44 runs</span>        <- status line
        </a>
    The status line's class tells the match state:
        text-cbLive (in progress), text-cbPreview (not started), text-cbComplete (finished).
"""

import sys

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright

URL = "https://www.cricbuzz.com/"

# Any match card that has team rows. Waiting for this means the scores have rendered.
MATCH_CARD = "a[href*='/live-cricket-scores/']:has(div.justify-between)"

SCREENSHOT = "score.png"
WAIT_MS = 30_000

# Runs inside the page: turns every match card into a plain dict.
EXTRACT_JS = """
cards => cards.map(a => {
  const status = [...a.children].filter(e => e.tagName === 'SPAN').pop();
  const cls = status ? status.className : '';
  const header = a.querySelector(':scope > div:first-child');
  const teams = [...a.querySelectorAll('div.flex-col > div.justify-between')].map(row => {
    const parts = row.innerText.split('\\n').map(s => s.trim()).filter(Boolean);
    return {name: parts[0] || '', score: parts.slice(1).join(' ')};
  });
  return {
    title: (a.title || '').trim(),
    series: header?.querySelector('span')?.innerText.trim() || '',
    format: header?.querySelector('div')?.innerText.trim() || '',
    teams,
    status: status ? status.innerText.trim() : '',
    state: cls.includes('text-cbLive') ? 'live'
         : cls.includes('text-cbComplete') ? 'complete'
         : cls.includes('text-cbPreview') ? 'upcoming' : 'other',
    url: a.href,
  };
})
"""


UPCOMING_TIMES_FILLED = """
() => [...document.querySelectorAll("a[href*='/live-cricket-scores/'] > span.text-cbPreview")]
        .every(s => s.innerText.trim())
"""


class BlockedError(Exception):
    """Cricbuzz's firewall returned an Access Denied page."""


def load_matches(page):
    """Open Cricbuzz in `page`, wait for the score cards, return them as a list of dicts."""
    page.goto(URL, wait_until="domcontentloaded")
    if "Access Denied" in page.title():
        raise BlockedError("Cricbuzz blocked this browser (Access Denied).")
    # Wait for the thing we need (score cards), not for a fixed number of seconds.
    page.wait_for_selector(MATCH_CARD, timeout=WAIT_MS)
    # Upcoming matches get their start time ("Today - 8:00 PM") filled in a moment later.
    try:
        page.wait_for_function(UPCOMING_TIMES_FILLED, timeout=5_000)
    except PlaywrightTimeoutError:
        pass  # not critical: scores are already there
    return page.eval_on_selector_all(MATCH_CARD, EXTRACT_JS)


def format_match(m):
    lines = [m["title"]]
    lines += [f"{t['name']}  {t['score']}".rstrip() for t in m["teams"]]
    lines.append(m["status"])
    return "\n".join(lines)


def main():
    headless = "--headless" in sys.argv

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        page = browser.new_page(viewport={"width": 1366, "height": 900})

        try:
            matches = load_matches(page)
        except BlockedError as e:
            print(e)
            if headless:
                print("Its firewall rejects headless browsers. Run without --headless.")
            browser.close()
            return 1
        except PlaywrightTimeoutError:
            page.screenshot(path="debug.png")
            print(f"No scores appeared within {WAIT_MS // 1000}s. Saved debug.png to see what loaded.")
            browser.close()
            return 1

        live = [m for m in matches if m["state"] == "live"]
        if live:
            print("\n\n".join(format_match(m) for m in live))
        else:
            print("No match is live right now.")
            completed = [m for m in matches if m["state"] == "complete"]
            if completed:
                print("\nLatest result:")
                print(format_match(completed[0]))

        page.screenshot(path=SCREENSHOT)
        print(f"\nsaved {SCREENSHOT}")
        browser.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
