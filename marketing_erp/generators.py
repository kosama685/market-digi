from __future__ import annotations

import json
import os
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional

from .scoring import PLATFORMS_BY_COUNTRY, POSTING_WINDOWS

DEFAULT_SERVICE_KEYWORDS = {
    "SEO": ["seo agency", "technical seo", "local seo", "keyword strategy", "search visibility"],
    "Social Media": ["social media management", "content calendar", "brand awareness", "engagement strategy"],
    "Paid Ads": ["google ads management", "lead generation ads", "retargeting", "conversion campaigns"],
    "Website Development": ["web development company", "business website", "landing page", "website redesign"],
}

COUNTRY_SEASONALITY = {
    "Saudi Arabia": ["Ramadan", "Eid al-Fitr", "Eid al-Adha", "Hajj/Umrah season", "Saudi National Day", "Riyadh Season"],
    "Pakistan": ["Ramadan", "Eid", "Independence Day", "wedding season", "back-to-school", "year-end offers"],
    "United Kingdom": ["Q1 planning", "spring campaigns", "summer travel", "Black Friday", "Christmas", "new financial year"],
    "United States": ["New Year", "Memorial Day", "Independence Day", "Back to School", "Black Friday", "Christmas"],
    "European Union": ["Q1 planning", "Easter", "summer travel", "Black Friday", "Christmas", "GDPR compliance moments"],
    "Estonia": ["e-Residency campaigns", "startup events", "summer season", "Black Friday", "year-end planning"],
}

BANNER_LOCATIONS = {
    "hospitality": ["airport road corridors", "hotel reception areas", "tourism offices", "mall entrances", "event venues"],
    "restaurant": ["food streets", "malls", "delivery app co-marketing", "near offices", "family entertainment zones"],
    "web development": ["business centers", "coworking spaces", "startup hubs", "chamber of commerce events", "tech conferences"],
    "default": ["high-footfall commercial streets", "industry events", "partner offices", "local directories", "retargeting display placements"],
}

EVENT_IDEAS = {
    "Saudi Arabia": [
        "LEAP / tech business events",
        "Saudi tourism and hospitality exhibitions",
        "Riyadh business networking events",
        "Chamber of commerce events",
        "Hotel, restaurant, and catering events",
    ],
    "Pakistan": [
        "local chamber of commerce events",
        "ITCN Asia-style technology events",
        "city business expos",
        "education/business networking events",
        "SME trade shows",
    ],
    "United Kingdom": [
        "B2B marketing expos",
        "SME business shows",
        "technology and SaaS events",
        "local chamber events",
        "industry networking breakfasts",
    ],
    "United States": [
        "small business expos",
        "regional tech conferences",
        "digital marketing conferences",
        "startup events",
        "industry association meetings",
    ],
    "European Union": [
        "digital business conferences",
        "startup and SaaS events",
        "tourism/hospitality expos",
        "local chamber events",
        "cross-border e-commerce events",
    ],
}


def compact_client_context(client: Dict[str, Any]) -> str:
    fields = [
        "name", "website", "country", "city", "industry", "target_audience", "languages",
        "services", "monthly_budget", "seo_goals", "social_goals", "lead_goals", "brand_tone",
    ]
    return json.dumps({k: client.get(k, "") for k in fields}, ensure_ascii=False)


def build_master_prompt(client: Dict[str, Any], task_type: str, extra: Optional[Dict[str, Any]] = None) -> str:
    extra = extra or {}
    return f"""
You are a senior digital marketing director, SEO strategist, social media strategist, and sales pipeline consultant.
Return practical, execution-ready output in valid JSON. Do not invent current event dates. If an event date must be current, mark it as needs_research.

Client context:
{compact_client_context(client)}

Task type: {task_type}
Extra instructions: {json.dumps(extra, ensure_ascii=False)}

Required rules:
- Include SEO, AEO, GEO, social media, paid ads, offline marketing, and lead generation when relevant.
- Include country and cultural considerations.
- Include KPIs, daily tasks, weekly tasks, and monthly review points.
- Include human approval gates before publishing, comments, or direct messages.
- Do not propose spam, credential bypassing, or unsafe browser automation.
""".strip()


def call_openai_json(prompt: str, api_key: Optional[str] = None, model: str = "gpt-4.1-mini") -> Optional[Dict[str, Any]]:
    key = api_key or os.getenv("OPENAI_API_KEY")
    if not key:
        return None
    try:
        from openai import OpenAI
        client = OpenAI(api_key=key)
        resp = client.responses.create(
            model=model,
            input=prompt,
            response_format={"type": "json_object"},
        )
        text = resp.output_text
        return json.loads(text)
    except Exception as exc:  # Avoid breaking app if the AI provider is not configured.
        return {"ai_error": str(exc), "fallback_used": True}


def industry_key(client: Dict[str, Any]) -> str:
    industry = str(client.get("industry", "")).lower()
    if "hotel" in industry or "tour" in industry or "hospitality" in industry:
        return "hospitality"
    if "restaurant" in industry or "food" in industry:
        return "restaurant"
    if "web" in industry or "software" in industry or "developer" in industry or "tech" in industry:
        return "web development"
    return "default"


def recommended_platforms(client: Dict[str, Any]) -> List[str]:
    country = client.get("country", "Other")
    existing = client.get("platforms") or client.get("social_platforms") or []
    if isinstance(existing, str):
        existing = [x.strip() for x in existing.split(",") if x.strip()]
    base = PLATFORMS_BY_COUNTRY.get(country, ["LinkedIn", "Instagram", "Facebook", "Google Business Profile", "YouTube"])
    merged = []
    for p in list(existing) + base:
        if p and p not in merged:
            merged.append(p)
    return merged[:7]


def keyword_bank(client: Dict[str, Any]) -> List[str]:
    raw_keywords = client.get("approved_keywords", []) or []
    if isinstance(raw_keywords, str):
        raw_keywords = [x.strip() for x in raw_keywords.split(",") if x.strip()]
    services = client.get("services", []) or []
    if isinstance(services, str):
        services = [x.strip() for x in services.split(",") if x.strip()]
    keys = list(raw_keywords)
    for service in services:
        keys.extend(DEFAULT_SERVICE_KEYWORDS.get(service, []))
    industry = client.get("industry", "business")
    city = client.get("city", "")
    country = client.get("country", "")
    keys.extend([
        f"{industry} marketing strategy",
        f"{industry} seo {city}".strip(),
        f"{industry} lead generation {country}".strip(),
        f"best {industry} services online".strip(),
    ])
    # preserve order, remove duplicates
    seen = set()
    unique = []
    for k in keys:
        if k and k.lower() not in seen:
            seen.add(k.lower())
            unique.append(k)
    return unique[:30]


def generate_strategy(client: Dict[str, Any], api_key: Optional[str] = None, model: str = "gpt-4.1-mini") -> Dict[str, Any]:
    prompt = build_master_prompt(client, "full marketing strategy")
    ai = call_openai_json(prompt, api_key=api_key, model=model)
    if ai and not ai.get("fallback_used") and not ai.get("ai_error"):
        return ai

    country = client.get("country", "Other")
    industry = client.get("industry", "business")
    platforms = recommended_platforms(client)
    keywords = keyword_bank(client)
    seasons = COUNTRY_SEASONALITY.get(country, ["monthly promotions", "quarterly planning", "year-end review"])

    return {
        "client_id": client.get("id"),
        "client_name": client.get("name"),
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "mode": "template_fallback" if not ai else "ai_error_template_fallback",
        "ai_note": ai.get("ai_error") if isinstance(ai, dict) else None,
        "executive_summary": f"Position {client.get('name')} as a high-trust {industry} brand in {country}. Build demand through SEO/AEO/GEO, consistent social content, lead magnets, retargeting, and disciplined follow-up.",
        "icp": {
            "primary_audience": client.get("target_audience") or f"Buyers searching for {industry} solutions in {country}",
            "buyer_pains": ["low visibility", "weak lead flow", "unclear brand trust", "poor website conversion", "slow follow-up"],
            "decision_drivers": ["proof", "pricing clarity", "local relevance", "fast response", "case studies"],
        },
        "positioning": {
            "value_proposition": f"{client.get('name')} helps its target market solve urgent {industry} problems with clear service quality, strong online visibility, and measurable outcomes.",
            "brand_tone": client.get("brand_tone") or "professional, helpful, confident, culturally aware",
            "content_pillars": ["Education", "Proof/case studies", "Service benefits", "Local relevance", "Offers", "FAQs", "Behind the scenes"],
        },
        "seo_aeo_geo": {
            "priority_keywords": keywords[:15],
            "topic_clusters": [
                f"{industry} service pages",
                f"{industry} FAQs and buyer questions",
                f"local SEO pages for {client.get('city') or country}",
                "comparison and pricing pages",
                "case studies and results pages",
            ],
            "technical_actions": ["indexing check", "Core Web Vitals check", "schema markup", "internal linking", "conversion tracking", "404/redirect check"],
            "aeo_geo_actions": ["answer-style FAQ blocks", "entity-rich service descriptions", "clear author/brand signals", "structured data", "concise answers for AI Overviews"],
        },
        "social_media": {
            "recommended_platforms": platforms,
            "posting_frequency": "2 posts per day per active client: 1 educational/value post and 1 proof/sales/engagement post.",
            "posting_windows": POSTING_WINDOWS.get(country, {}),
            "monthly_mix": {"education": "35%", "proof": "20%", "offers": "15%", "engagement": "15%", "brand": "10%", "events": "5%"},
        },
        "paid_campaigns": {
            "phase_1": "Search intent campaigns + retargeting audiences.",
            "phase_2": "Lead-gen creatives based on strongest organic posts.",
            "phase_3": "Seasonal/event campaigns using landing pages and WhatsApp/form tracking.",
            "tracking": ["UTM links", "conversion pixels", "call/WhatsApp tracking", "lead source in CRM"],
        },
        "offline_and_events": {
            "seasonal_hooks": seasons,
            "banner_locations": BANNER_LOCATIONS.get(industry_key(client), BANNER_LOCATIONS["default"]),
            "event_types": EVENT_IDEAS.get(country, EVENT_IDEAS.get("United Kingdom", [])),
        },
        "90_day_plan": {
            "days_1_30": ["audit", "tracking setup", "ICP and competitor research", "keyword map", "content calendar", "lead capture setup"],
            "days_31_60": ["publish SEO pages", "daily posting", "launch small paid tests", "collect reviews/testimonials", "outreach campaigns"],
            "days_61_90": ["scale winning content", "retargeting", "event/partnership outreach", "conversion optimization", "monthly report and next-quarter plan"],
        },
        "kpis": ["organic sessions", "keyword rankings", "leads", "cost per lead", "conversion rate", "engagement rate", "proposal value", "closed revenue"],
        "human_approval_required": ["publishing posts", "comment replies", "DMs", "ad spend changes", "client-facing reports", "event sponsorship payments"],
    }


def generate_seo_plan(client: Dict[str, Any], days: int = 30) -> Dict[str, Any]:
    keywords = keyword_bank(client)
    country = client.get("country", "")
    city = client.get("city", "")
    industry = client.get("industry", "business")
    tasks = []
    base_actions = [
        "Technical crawl and indexation check",
        "Keyword map by service and location",
        "Optimize home page title, H1, meta description",
        "Create service landing page brief",
        "Create FAQ schema and answer blocks",
        "Internal linking pass from top pages",
        "Google Business Profile post and services update",
        "Competitor SERP analysis",
        "Image alt text and compression pass",
        "Conversion tracking and form test",
    ]
    start = date.today()
    for i in range(days):
        action = base_actions[i % len(base_actions)]
        kw = keywords[i % len(keywords)] if keywords else f"{industry} {country}"
        tasks.append({
            "date": (start + timedelta(days=i)).isoformat(),
            "task": action,
            "keyword_focus": kw,
            "page_or_asset": f"{industry} / {city or country}",
            "owner": "Usama / Automation",
            "status": "Planned",
        })
    return {
        "client_id": client.get("id"),
        "client_name": client.get("name"),
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "keyword_bank": keywords,
        "schema_recommendations": ["Organization", "LocalBusiness", "Service", "FAQPage", "BreadcrumbList"],
        "aeo_geo_blocks": [
            "What is the service?",
            "Who is it for?",
            "How much does it cost?",
            "Why choose this company?",
            "What is the next step?",
        ],
        "tasks": tasks,
    }


def generate_social_calendar(client: Dict[str, Any], start_date: date, days: int = 30, posts_per_day: int = 2) -> List[Dict[str, Any]]:
    platforms = recommended_platforms(client)
    keywords = keyword_bank(client)
    industry = client.get("industry", "business")
    country = client.get("country", "")
    name = client.get("name", "Client")
    tone = client.get("brand_tone") or "professional and helpful"
    post_types = ["Education", "Proof", "Offer", "FAQ", "Local", "Engagement", "Lead Magnet", "Case Study"]
    calendar: List[Dict[str, Any]] = []
    for d in range(days):
        post_date = start_date + timedelta(days=d)
        for slot in range(posts_per_day):
            ptype = post_types[(d * posts_per_day + slot) % len(post_types)]
            platform = platforms[(d + slot) % len(platforms)]
            keyword = keywords[(d + slot) % len(keywords)] if keywords else f"{industry} {country}"
            angle = "value/education" if slot == 0 else "proof/sales/engagement"
            caption = (
                f"{ptype}: {name} can help customers in {country} make better decisions about {industry}. "
                f"Today’s focus: {keyword}. Keep the message {tone}, practical, and action-oriented. "
                f"CTA: Book a consultation or request a quick audit."
            )
            calendar.append({
                "id": f"post_{client.get('id','client')}_{post_date.strftime('%Y%m%d')}_{slot+1}",
                "client_id": client.get("id"),
                "client_name": name,
                "date": post_date.isoformat(),
                "time_window": POSTING_WINDOWS.get(country, {}).get(platform, "Use local audience active time"),
                "platform": platform,
                "post_type": ptype,
                "angle": angle,
                "caption": caption,
                "hashtags": build_hashtags(client, keyword),
                "cta": "Book a free consultation / Request audit / Send WhatsApp message",
                "image_prompt": f"Create a clean branded marketing visual for {name}, {industry}, {country}, theme: {ptype}, keyword: {keyword}.",
                "video_prompt": f"Create a 20-35 second short video script for {name} explaining {keyword} with a strong hook and CTA.",
                "alt_text": f"{name} visual about {keyword} for {industry} customers in {country}.",
                "status": "Draft",
                "approval_status": "Pending",
                "automation_status": "Not scheduled",
                "human_approval_required": True,
            })
    return calendar


def build_hashtags(client: Dict[str, Any], keyword: str) -> str:
    country = str(client.get("country", "")).replace(" ", "")
    city = str(client.get("city", "")).replace(" ", "")
    industry = str(client.get("industry", "Business")).replace(" ", "")
    words = [w for w in keyword.replace("/", " ").split() if len(w) > 2][:4]
    tags = [f"#{industry}"]
    if country:
        tags.append(f"#{country}")
    if city:
        tags.append(f"#{city}")
    tags.extend([f"#{w.title()}" for w in words])
    tags.extend(["#DigitalMarketing", "#SEO", "#LeadGeneration"])
    # remove duplicates preserving order
    seen = set()
    unique = []
    for t in tags:
        clean = ''.join(ch for ch in t if ch.isalnum() or ch == '#')
        if clean.lower() not in seen:
            seen.add(clean.lower())
            unique.append(clean)
    return " ".join(unique[:12])


def generate_blog_plan(client: Dict[str, Any], count: int = 8) -> List[Dict[str, Any]]:
    keywords = keyword_bank(client)
    name = client.get("name", "Client")
    industry = client.get("industry", "business")
    country = client.get("country", "")
    blogs = []
    for i in range(count):
        kw = keywords[i % len(keywords)] if keywords else f"{industry} {country}"
        title = f"How to choose the right {kw} solution for your business"
        blogs.append({
            "title": title,
            "client_name": name,
            "primary_keyword": kw,
            "search_intent": "commercial investigation" if i % 2 else "informational",
            "meta_title": title[:58],
            "meta_description": f"Practical guide from {name} for buyers researching {kw} in {country}. Learn benefits, process, pricing factors, and next steps."[:155],
            "outline": ["Problem", "Why it matters", "Options", "Selection criteria", "Local considerations", "FAQs", "CTA"],
            "schema": ["Article", "FAQPage", "BreadcrumbList"],
            "status": "Draft idea",
        })
    return blogs


def generate_paid_campaigns(client: Dict[str, Any]) -> List[Dict[str, Any]]:
    keywords = keyword_bank(client)
    platforms = recommended_platforms(client)
    country = client.get("country", "")
    city = client.get("city", "")
    name = client.get("name", "Client")
    industry = client.get("industry", "business")
    campaigns = [
        {
            "campaign_name": f"{name} - High Intent Search Leads",
            "platform": "Google Search Ads",
            "objective": "Lead generation",
            "geo": f"{city}, {country}" if city else country,
            "keywords": keywords[:10],
            "budget_recommendation": "Start small for 14 days, measure CPL, then scale only winning ad groups.",
            "daily_budget": "Manual: enter based on client budget",
            "ad_copy": [
                f"Need reliable {industry}? Talk to {name} today.",
                f"Get a fast quote from {name}. Local, professional, measurable.",
            ],
            "landing_page": client.get("website", "") or "Dedicated landing page required",
            "tracking": ["UTM", "conversion form", "phone/WhatsApp click", "CRM source"],
            "approval_status": "Needs approval",
        },
        {
            "campaign_name": f"{name} - Retargeting Proof Campaign",
            "platform": "Meta / Instagram / Facebook",
            "objective": "Retarget warm visitors",
            "geo": country,
            "audience": "Website visitors, engaged social users, video viewers, lookalikes where allowed",
            "creative_direction": "Use testimonials, before/after, service proof, short video clips.",
            "budget_recommendation": "10-25% of paid budget after tracking is installed.",
            "approval_status": "Needs approval",
        },
        {
            "campaign_name": f"{name} - B2B Authority Campaign",
            "platform": "LinkedIn Ads" if "LinkedIn" in platforms else "YouTube / Display",
            "objective": "Decision-maker awareness and lead capture",
            "geo": country,
            "audience": "Owners, directors, managers, procurement, marketing decision makers",
            "creative_direction": "Use case study, audit offer, checklist download, consultation CTA.",
            "budget_recommendation": "Use only when average deal value justifies higher CPL.",
            "approval_status": "Needs approval",
        },
    ]
    return campaigns


def generate_event_plan(client: Dict[str, Any]) -> List[Dict[str, Any]]:
    country = client.get("country", "")
    industry = industry_key(client)
    ideas = EVENT_IDEAS.get(country, EVENT_IDEAS.get("United Kingdom", []))
    locations = BANNER_LOCATIONS.get(industry, BANNER_LOCATIONS["default"])
    events = []
    for idea in ideas:
        events.append({
            "event_name": idea,
            "country": country,
            "city": client.get("city", "Needs research"),
            "date": "Needs verification from official event source",
            "official_website": "Needs research",
            "industry_relevance": f"Relevant for {client.get('industry', 'business')} lead generation and partnerships.",
            "recommended_action": "Research official dates, attendee profile, booth cost, sponsorship packages, and speaking opportunities.",
            "lead_plan": ["pre-event outreach", "QR landing page", "offer/lead magnet", "same-day CRM entry", "48-hour follow-up sequence"],
            "materials": ["roll-up banner", "A5 flyer", "business cards", "QR code landing page", "case study one-pager"],
            "banner_signboard_locations": locations,
            "approval_status": "Research required",
        })
    return events


def generate_daily_report(
    clients: List[Dict[str, Any]],
    posts: List[Dict[str, Any]],
    leads: List[Dict[str, Any]],
    tasks: List[Dict[str, Any]],
    campaigns: List[Dict[str, Any]],
    errors: List[Dict[str, Any]],
    report_date: Optional[str] = None,
) -> Dict[str, Any]:
    report_date = report_date or date.today().isoformat()
    today_posts = [p for p in posts if p.get("date") == report_date]
    pending_approvals = [p for p in posts if p.get("approval_status") in {"Pending", "Needs approval"}]
    due_tasks = [t for t in tasks if str(t.get("due_date", t.get("date", "")))[:10] <= report_date and t.get("status") not in {"Done", "Completed"}]
    todays_leads = [l for l in leads if str(l.get("created_at", ""))[:10] == report_date]
    followups = [l for l in leads if str(l.get("follow_up_date", ""))[:10] <= report_date and l.get("stage") not in {"Won", "Lost"}]
    active_campaigns = [c for c in campaigns if c.get("status", "Planned") != "Paused"]
    return {
        "report_date": report_date,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "executive_summary": f"{len(today_posts)} posts scheduled/drafted today, {len(todays_leads)} new leads, {len(followups)} follow-ups due, {len(errors)} error log entries.",
        "kpis": {
            "active_clients": len(clients),
            "today_posts": len(today_posts),
            "pending_approvals": len(pending_approvals),
            "new_leads_today": len(todays_leads),
            "followups_due": len(followups),
            "open_tasks_due": len(due_tasks),
            "active_campaigns": len(active_campaigns),
            "automation_errors": len(errors),
        },
        "posts_today": today_posts[:100],
        "new_leads_today": todays_leads[:100],
        "followups_due": followups[:100],
        "tasks_due": due_tasks[:100],
        "campaigns_active": active_campaigns[:100],
        "errors": errors[-50:],
        "recommendations": [
            "Approve or edit pending posts before automation scheduling.",
            "Contact hot leads within 2 hours where possible.",
            "Pause campaigns without tracking before adding budget.",
            "Review failed automation logs before rerunning macros.",
        ],
    }


def generate_reply_suggestion(message: str, client: Dict[str, Any]) -> Dict[str, str]:
    name = client.get("name", "our team")
    return {
        "safe_public_reply": f"Thanks for your message. {name} can help with this. Please share your requirement or contact details through our official form/WhatsApp so the team can guide you properly.",
        "sales_dm_draft": f"Hello, thank you for contacting {name}. Could you please share your requirement, location, timeline, and budget range? I will prepare the best next step for you.",
        "approval_note": "Review before sending. Do not ask for sensitive personal data in public comments.",
    }
