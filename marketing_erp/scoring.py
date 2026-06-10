from __future__ import annotations

from typing import Dict, Any

PIPELINE_STAGES = [
    "New Lead",
    "Qualified",
    "Discovery Call",
    "Proposal Sent",
    "Negotiation",
    "Contract Sent",
    "Won",
    "Lost",
    "Onboarding",
    "Active Client",
    "Upsell Opportunity",
    "Renewal",
]

SERVICES = [
    "SEO",
    "Local SEO",
    "AEO/GEO",
    "Social Media",
    "Content Marketing",
    "Paid Ads",
    "Website Development",
    "Lead Generation",
    "Branding",
    "Analytics/Reporting",
]

COUNTRIES = ["Saudi Arabia", "Pakistan", "United Kingdom", "United States", "European Union", "Estonia", "Other"]

PLATFORMS_BY_COUNTRY = {
    "Saudi Arabia": ["Instagram", "TikTok", "Snapchat", "X", "LinkedIn", "Google Business Profile", "YouTube"],
    "Pakistan": ["Facebook", "Instagram", "TikTok", "YouTube", "LinkedIn", "WhatsApp"],
    "United Kingdom": ["LinkedIn", "Google Search", "YouTube", "Instagram", "Facebook", "X"],
    "United States": ["LinkedIn", "Google Search", "YouTube", "Instagram", "Facebook", "TikTok", "X"],
    "European Union": ["LinkedIn", "Google Search", "YouTube", "Instagram", "Facebook"],
    "Estonia": ["LinkedIn", "Google Search", "Facebook", "Instagram"],
}

POSTING_WINDOWS = {
    "Saudi Arabia": {
        "Instagram": "12:30-14:00, 20:00-22:30",
        "TikTok": "18:30-22:30",
        "Snapchat": "18:00-23:00",
        "LinkedIn": "08:30-10:30, 13:00-14:30",
        "Google Business Profile": "10:00-12:00",
    },
    "Pakistan": {
        "Facebook": "13:00-15:00, 20:00-22:30",
        "Instagram": "18:00-22:00",
        "TikTok": "19:00-23:00",
        "LinkedIn": "09:00-11:00",
        "YouTube": "18:00-21:00",
    },
    "United Kingdom": {
        "LinkedIn": "08:00-10:00, 12:00-14:00",
        "Google Search": "Always on",
        "YouTube": "17:00-20:00",
        "Instagram": "12:00-13:30, 18:00-20:00",
    },
    "United States": {
        "LinkedIn": "08:00-10:00 local time",
        "Google Search": "Always on",
        "YouTube": "17:00-21:00 local time",
        "Instagram": "11:00-13:00, 18:00-20:00",
    },
    "European Union": {
        "LinkedIn": "08:00-10:00, 12:00-14:00 local time",
        "Google Search": "Always on",
        "Instagram": "12:00-13:30, 18:00-20:00",
    },
}


def score_lead(lead: Dict[str, Any]) -> int:
    score = 0
    budget = str(lead.get("budget", "")).lower()
    service_interest = str(lead.get("service_interest", "")).lower()
    source = str(lead.get("lead_source", "")).lower()
    has_email = bool(lead.get("email"))
    has_phone = bool(lead.get("phone") or lead.get("whatsapp"))
    urgency = str(lead.get("timeline", "")).lower()

    if has_email:
        score += 10
    if has_phone:
        score += 10
    if any(x in budget for x in ["1000", "2000", "5000", "$", "sar", "£", "eur"]):
        score += 20
    if any(x in service_interest for x in ["seo", "ads", "lead", "website", "social"]):
        score += 20
    if any(x in source for x in ["referral", "event", "linkedin", "website", "proposal"]):
        score += 15
    if any(x in urgency for x in ["now", "urgent", "this month", "asap", "immediate"]):
        score += 15
    if lead.get("website"):
        score += 10
    return min(score, 100)


def priority_from_score(score: int) -> str:
    if score >= 75:
        return "Hot"
    if score >= 50:
        return "Warm"
    if score >= 25:
        return "Cold"
    return "Unqualified"
