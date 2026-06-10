from __future__ import annotations

import json
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[1]
MACRO_DIR = ROOT / "automations" / "uivision"


def command(command: str, target: str = "", value: str = "", description: str = "") -> Dict[str, str]:
    return {"Command": command, "Target": target, "Value": value, "Description": description}


def macro(name: str, commands: List[Dict[str, str]]) -> Dict[str, Any]:
    return {
        "Name": name,
        "CreationDate": datetime.now().strftime("%Y-%m-%d"),
        "Commands": commands,
    }


def default_macros() -> Dict[str, Dict[str, Any]]:
    """Generate UI.Vision-compatible placeholder macros.

    These macros intentionally use placeholder selectors and dry-run approval gates.
    Users must record/replace selectors in UI.Vision for each account and platform.
    """
    return {
        "01_open_ai_tool.json": macro("01_open_ai_tool", [
            command("open", "${AI_TOOL_URL}", "", "Open the selected AI tool. Use ChatGPT/Claude/Gemini/Grok URL."),
            command("pause", "3000", "", "Wait for logged-in session."),
            command("store", "true", "LOGIN_CHECK_REQUIRED", "Do not store passwords. Use browser profile/password manager."),
            command("captureScreenshot", "ai_tool_opened_${!NOW}.png", "", "Proof screenshot."),
        ]),
        "02_generate_social_content.json": macro("02_generate_social_content", [
            command("comment", "Paste prompt from ERP approval queue into AI prompt box.", "", "Replace selectors via record mode."),
            command("click", "xpath=//textarea|//div[@contenteditable='true']", "", "PLACEHOLDER selector."),
            command("type", "xpath=//textarea|//div[@contenteditable='true']", "${PROMPT_TEXT}", "Prompt should come from approved ERP task."),
            command("sendKeys", "xpath=//textarea|//div[@contenteditable='true']", "${KEY_ENTER}", "Submit prompt."),
            command("pause", "20000", "", "Wait for AI generation."),
            command("captureScreenshot", "social_content_generated_${!NOW}.png", "", "Proof screenshot."),
        ]),
        "03_generate_blog_post.json": macro("03_generate_blog_post", [
            command("click", "xpath=//textarea|//div[@contenteditable='true']", "", "PLACEHOLDER selector."),
            command("type", "xpath=//textarea|//div[@contenteditable='true']", "${BLOG_PROMPT}", "Approved blog prompt."),
            command("sendKeys", "xpath=//textarea|//div[@contenteditable='true']", "${KEY_ENTER}", "Submit."),
            command("pause", "45000", "", "Long-form content wait."),
            command("captureScreenshot", "blog_generated_${!NOW}.png", "", "Proof screenshot."),
        ]),
        "04_save_ai_output.json": macro("04_save_ai_output", [
            command("comment", "Manual copy/save recommended unless using official API.", "", "Avoid brittle scraping of AI UI."),
            command("click", "xpath=//*[contains(text(),'Copy') or @aria-label='Copy']", "", "PLACEHOLDER copy button."),
            command("pause", "1000", "", "Wait clipboard."),
            command("localStorageExport", "ai_output_${!NOW}.txt", "", "Requires XModules/local storage setup where available."),
            command("captureScreenshot", "ai_output_saved_${!NOW}.png", "", "Proof screenshot."),
        ]),
        "05_open_facebook.json": macro("05_open_facebook", [
            command("open", "https://www.facebook.com/", "", "Open Facebook in logged-in profile."),
            command("pause", "3000", "", "Check session."),
            command("captureScreenshot", "facebook_opened_${!NOW}.png", "", "Proof."),
        ]),
        "06_open_instagram.json": macro("06_open_instagram", [
            command("open", "https://www.instagram.com/", "", "Open Instagram in logged-in profile."),
            command("pause", "3000", "", "Check session."),
            command("captureScreenshot", "instagram_opened_${!NOW}.png", "", "Proof."),
        ]),
        "07_open_linkedin.json": macro("07_open_linkedin", [
            command("open", "https://www.linkedin.com/", "", "Open LinkedIn in logged-in profile."),
            command("pause", "3000", "", "Check session."),
            command("captureScreenshot", "linkedin_opened_${!NOW}.png", "", "Proof."),
        ]),
        "08_open_x_twitter.json": macro("08_open_x_twitter", [
            command("open", "https://x.com/", "", "Open X in logged-in profile."),
            command("pause", "3000", "", "Check session."),
            command("captureScreenshot", "x_opened_${!NOW}.png", "", "Proof."),
        ]),
        "09_open_google_business_profile.json": macro("09_open_google_business_profile", [
            command("open", "https://business.google.com/", "", "Open Google Business Profile."),
            command("pause", "3000", "", "Check session."),
            command("captureScreenshot", "gbp_opened_${!NOW}.png", "", "Proof."),
        ]),
        "10_create_social_draft.json": macro("10_create_social_draft", [
            command("comment", "This creates a draft only. Human approval remains required before publishing.", "", ""),
            command("click", "xpath=//*[contains(text(),'Create') or contains(text(),'Post')]", "", "PLACEHOLDER create post button."),
            command("pause", "1500", "", "Wait composer."),
            command("type", "xpath=//textarea|//div[@contenteditable='true']", "${APPROVED_CAPTION}\n\n${HASHTAGS}", "PLACEHOLDER composer."),
            command("captureScreenshot", "social_draft_${!NOW}.png", "", "Proof before publishing."),
        ]),
        "11_schedule_social_post.json": macro("11_schedule_social_post", [
            command("comment", "Use platform native scheduler where available. Do not publish without approved status.", "", ""),
            command("if_v2", "${APPROVAL_STATUS} != Approved", "", "Stop if not approved."),
            command("throwError", "Post not approved in ERP", "", "Approval gate."),
            command("endif", "", "", ""),
            command("click", "xpath=//*[contains(text(),'Schedule') or @aria-label='Schedule']", "", "PLACEHOLDER schedule button."),
            command("type", "xpath=//input[contains(@placeholder,'date') or @type='date']", "${SCHEDULE_DATE}", "PLACEHOLDER date."),
            command("type", "xpath=//input[contains(@placeholder,'time') or @type='time']", "${SCHEDULE_TIME}", "PLACEHOLDER time."),
            command("captureScreenshot", "social_scheduled_${!NOW}.png", "", "Proof."),
        ]),
        "12_create_blog_draft.json": macro("12_create_blog_draft", [
            command("open", "${CMS_NEW_POST_URL}", "", "Open CMS new post page."),
            command("pause", "3000", "", "Wait."),
            command("type", "xpath=//input[contains(@name,'title') or contains(@placeholder,'Title')]", "${BLOG_TITLE}", "PLACEHOLDER title."),
            command("type", "xpath=//textarea|//div[@contenteditable='true']", "${BLOG_BODY}", "PLACEHOLDER body."),
            command("click", "xpath=//*[contains(text(),'Save draft') or contains(text(),'Draft')]", "", "Save draft only."),
            command("captureScreenshot", "blog_draft_${!NOW}.png", "", "Proof."),
        ]),
        "13_check_comments_messages.json": macro("13_check_comments_messages", [
            command("comment", "Use official inbox APIs where possible. This macro only opens notifications/inbox for manual review.", "", ""),
            command("click", "xpath=//*[contains(@aria-label,'Notifications') or contains(text(),'Notifications')]", "", "PLACEHOLDER."),
            command("pause", "3000", "", "Wait notifications."),
            command("captureScreenshot", "comments_messages_${!NOW}.png", "", "Proof for manual review."),
        ]),
        "14_generate_reply_suggestions.json": macro("14_generate_reply_suggestions", [
            command("comment", "Copy message into ERP/AI, generate reply suggestion, and require approval before sending.", "", ""),
            command("open", "${ERP_REPLY_QUEUE_URL}", "", "Open local/live Streamlit approval queue."),
            command("captureScreenshot", "reply_queue_${!NOW}.png", "", "Proof."),
        ]),
        "15_daily_report.json": macro("15_daily_report", [
            command("open", "${ERP_REPORT_URL}", "", "Open Streamlit reports page."),
            command("pause", "2000", "", "Wait."),
            command("captureScreenshot", "daily_report_${!NOW}.png", "", "Proof."),
        ]),
        "16_error_recovery.json": macro("16_error_recovery", [
            command("comment", "Recovery macro: capture screenshot, refresh, stop safely.", "", ""),
            command("captureScreenshot", "automation_error_${!NOW}.png", "", "Error proof."),
            command("pause", "2000", "", ""),
            command("refresh", "", "", "Reload page."),
            command("pause", "3000", "", ""),
            command("throwError", "Automation paused for manual review", "", "Fail safe."),
        ]),
        "17_screenshot_proof.json": macro("17_screenshot_proof", [
            command("captureScreenshot", "proof_${CLIENT_ID}_${TASK_ID}_${!NOW}.png", "", "Generic proof screenshot."),
        ]),
        "18_manual_approval_queue.json": macro("18_manual_approval_queue", [
            command("open", "${ERP_APPROVAL_QUEUE_URL}", "", "Open Streamlit approval queue."),
            command("pause", "2000", "", "Wait."),
            command("captureScreenshot", "approval_queue_${!NOW}.png", "", "Proof."),
        ]),
    }


def write_default_macros() -> List[Path]:
    MACRO_DIR.mkdir(parents=True, exist_ok=True)
    paths: List[Path] = []
    for filename, data in default_macros().items():
        path = MACRO_DIR / filename
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        paths.append(path)
    return paths


def export_macro_zip() -> Path:
    write_default_macros()
    out_dir = ROOT / "exports"
    out_dir.mkdir(exist_ok=True)
    zip_path = out_dir / f"uivision_macros_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in MACRO_DIR.glob("*.json"):
            zf.write(path, path.relative_to(ROOT))
    return zip_path
