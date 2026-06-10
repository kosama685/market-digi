"""
Local Selenium runner for Usama Khan Digital Marketing ERP.

Use this locally only. Streamlit Community Cloud cannot control your local browser.
This script creates drafts/scheduling tasks from approved ERP content. It does not store passwords.

Setup:
1. Install optional automation dependencies:
   pip install -r requirements-automation.txt
2. Keep Chrome/Edge profile already logged in to the required platform.
3. Replace CSS/XPath selectors below after testing with your accounts.
4. Run in dry-run first:
   python tools/selenium_local_runner.py --data-dir data --dry-run

Safety:
- Never mass-DM or spam comments.
- Do not bypass two-factor authentication.
- Use official APIs where available.
- Keep human approval required in the ERP before publishing/replying.
"""
from __future__ import annotations

import argparse
import json
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

APPROVED = "Approved"

PLATFORM_URLS = {
    "Facebook": "https://www.facebook.com/",
    "Instagram": "https://www.instagram.com/",
    "LinkedIn": "https://www.linkedin.com/",
    "X": "https://x.com/",
    "Google Business Profile": "https://business.google.com/",
}

# Replace these with selectors recorded from your own browser/profile.
SELECTORS = {
    "composer_button": "xpath=//*[contains(text(),'Create') or contains(text(),'Post')]",
    "composer_textarea": "xpath=//textarea|//div[@contenteditable='true']",
    "schedule_button": "xpath=//*[contains(text(),'Schedule') or @aria-label='Schedule']",
}


def load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def approved_posts(data_dir: Path) -> List[Dict[str, Any]]:
    posts = load_json(data_dir / "content_calendar.json", [])
    return [p for p in posts if p.get("approval_status") == APPROVED and p.get("automation_status") in ["", "Not scheduled", None]]


def log(data_dir: Path, level: str, message: str, extra: Dict[str, Any] | None = None) -> None:
    logs_path = data_dir / "automation_logs.json"
    logs = load_json(logs_path, [])
    logs.append({
        "id": f"log_{int(time.time())}",
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "level": level,
        "module": "selenium_local_runner",
        "message": message,
        "extra": extra or {},
    })
    save_json(logs_path, logs)


def run_dry(data_dir: Path) -> None:
    posts = approved_posts(data_dir)
    print(f"Approved posts ready: {len(posts)}")
    for p in posts:
        print(f"- {p.get('client_name')} | {p.get('platform')} | {p.get('date')} | {p.get('caption', '')[:80]}")
    log(data_dir, "info", f"Dry run found {len(posts)} approved posts")


def run_browser(data_dir: Path, chrome_profile_dir: str | None = None) -> None:
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC

    options = Options()
    if chrome_profile_dir:
        options.add_argument(f"--user-data-dir={chrome_profile_dir}")
    driver = webdriver.Chrome(options=options)
    wait = WebDriverWait(driver, 20)

    posts = approved_posts(data_dir)
    for p in posts:
        platform = p.get("platform")
        url = PLATFORM_URLS.get(platform)
        if not url:
            log(data_dir, "warning", "Unsupported platform", {"post_id": p.get("id"), "platform": platform})
            continue
        try:
            driver.get(url)
            time.sleep(5)
            # Placeholder only. Replace with exact selectors after testing each platform.
            # Recommended: create draft manually via platform scheduler, then mark status in ERP.
            screenshot_path = data_dir.parent / "exports" / f"selenium_proof_{p.get('id')}_{int(time.time())}.png"
            screenshot_path.parent.mkdir(exist_ok=True)
            driver.save_screenshot(str(screenshot_path))
            log(data_dir, "info", "Opened platform for approved post", {"post_id": p.get("id"), "platform": platform, "screenshot": str(screenshot_path)})
        except Exception as exc:
            log(data_dir, "error", "Automation failed", {"post_id": p.get("id"), "error": str(exc)})
    driver.quit()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", default="data")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--chrome-profile-dir", default=None, help="Path to a Chrome user data dir already logged in to platforms.")
    args = parser.parse_args()
    data_dir = Path(args.data_dir)
    if args.dry_run:
        run_dry(data_dir)
    else:
        run_browser(data_dir, args.chrome_profile_dir)


if __name__ == "__main__":
    main()
