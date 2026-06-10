from __future__ import annotations

import json
import os
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd
import streamlit as st

from marketing_erp.generators import (
    generate_blog_plan,
    generate_daily_report,
    generate_event_plan,
    generate_paid_campaigns,
    generate_reply_suggestion,
    generate_seo_plan,
    generate_social_calendar,
    generate_strategy,
    recommended_platforms,
)
from marketing_erp.reports import export_report_pdf, report_to_markdown
from marketing_erp.scoring import COUNTRIES, PIPELINE_STAGES, SERVICES, priority_from_score, score_lead
from marketing_erp.storage import (
    DATA_DIR,
    append_record,
    delete_record,
    ensure_data_files,
    export_data_zip,
    import_data_zip,
    load_json,
    log_event,
    make_id,
    now_iso,
    safe_dataframe,
    save_json,
    upsert_record,
)
from marketing_erp.ui_vision import export_macro_zip, write_default_macros

APP_TITLE = "Usama Khan Digital Marketing ERP"
ROOT = Path(__file__).resolve().parent
EXPORT_DIR = ROOT / "exports"

st.set_page_config(page_title=APP_TITLE, page_icon="📈", layout="wide")
ensure_data_files()
write_default_macros()


def get_secret(key: str, default: str = "") -> str:
    try:
        if key in st.secrets:
            return st.secrets[key]
    except Exception:
        pass
    return os.getenv(key, default)


def save_table(filename: str, df: pd.DataFrame) -> None:
    records = df.fillna("").to_dict(orient="records")
    save_json(filename, records)


def df_from(filename: str) -> pd.DataFrame:
    return pd.DataFrame(safe_dataframe(load_json(filename, [])))


def client_select(label: str = "Select client") -> Dict[str, Any] | None:
    clients = safe_dataframe(load_json("clients.json", []))
    if not clients:
        st.warning("Add a client first in Client CRM.")
        return None
    labels = [f"{c.get('name','Unnamed')} — {c.get('country','')} — {c.get('website','')}" for c in clients]
    idx = st.selectbox(label, range(len(labels)), format_func=lambda i: labels[i])
    return clients[idx]


def client_by_id(client_id: str) -> Dict[str, Any] | None:
    for c in safe_dataframe(load_json("clients.json", [])):
        if c.get("id") == client_id:
            return c
    return None


def header(title: str, help_text: str = "") -> None:
    st.title(title)
    if help_text:
        st.caption(help_text)


def json_download_button(label: str, data: Any, filename: str) -> None:
    st.download_button(
        label,
        data=json.dumps(data, ensure_ascii=False, indent=2),
        file_name=filename,
        mime="application/json",
    )


def add_task(title: str, client_id: str = "", module: str = "General", due_date: str | None = None, priority: str = "Medium") -> None:
    append_record(
        "tasks.json",
        {
            "title": title,
            "client_id": client_id,
            "module": module,
            "due_date": due_date or date.today().isoformat(),
            "priority": priority,
            "status": "Open",
        },
        prefix="task",
    )


# Sidebar
st.sidebar.title("Marketing ERP")
nav = st.sidebar.radio(
    "Go to",
    [
        "Dashboard",
        "Client CRM",
        "Strategy Generator",
        "SEO / AEO / GEO",
        "Social Calendar",
        "Blog Planner",
        "Leads & Pipeline",
        "Paid Campaigns",
        "Events & Offline Marketing",
        "Approval Queue",
        "Reports",
        "Automation Center",
        "Settings & Data",
    ],
)

safe_mode = load_json("settings.json", {}).get("safe_mode", True)
st.sidebar.info("Safe mode is ON: publishing, replies, and paid spend require manual approval." if safe_mode else "Safe mode is OFF. Use carefully.")

if nav == "Dashboard":
    header("ERP Dashboard", "Central view for clients, approvals, posts, leads, campaigns, and automation errors.")
    clients = safe_dataframe(load_json("clients.json", []))
    posts = safe_dataframe(load_json("content_calendar.json", []))
    leads = safe_dataframe(load_json("leads.json", []))
    tasks = safe_dataframe(load_json("tasks.json", []))
    campaigns = safe_dataframe(load_json("campaigns.json", []))
    errors = safe_dataframe(load_json("error_log.json", []))

    today = date.today().isoformat()
    today_posts = [p for p in posts if p.get("date") == today]
    pending = [p for p in posts if p.get("approval_status") in ["Pending", "Needs approval"]]
    hot_leads = [l for l in leads if l.get("priority") == "Hot" and l.get("stage") not in ["Won", "Lost"]]
    due_followups = [l for l in leads if str(l.get("follow_up_date", "9999-12-31"))[:10] <= today and l.get("stage") not in ["Won", "Lost"]]

    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("Clients", len(clients))
    c2.metric("Today Posts", len(today_posts))
    c3.metric("Pending Approvals", len(pending))
    c4.metric("Hot Leads", len(hot_leads))
    c5.metric("Follow-ups Due", len(due_followups))
    c6.metric("Errors", len(errors))

    left, right = st.columns([1.3, 1])
    with left:
        st.subheader("Today's Action Queue")
        action_rows = []
        for p in today_posts[:20]:
            action_rows.append({"type": "Post", "client": p.get("client_name"), "action": p.get("post_type"), "status": p.get("approval_status"), "due": p.get("date")})
        for l in due_followups[:20]:
            action_rows.append({"type": "Lead", "client": l.get("company"), "action": l.get("next_action", "Follow up"), "status": l.get("stage"), "due": l.get("follow_up_date")})
        for t in tasks[:20]:
            if str(t.get("due_date", "9999-12-31"))[:10] <= today and t.get("status") not in ["Done", "Completed"]:
                action_rows.append({"type": "Task", "client": t.get("client_id"), "action": t.get("title"), "status": t.get("status"), "due": t.get("due_date")})
        st.dataframe(pd.DataFrame(action_rows), use_container_width=True, hide_index=True)

    with right:
        st.subheader("Pipeline by Stage")
        if leads:
            st.bar_chart(pd.DataFrame(leads).groupby("stage").size())
        else:
            st.write("No leads yet.")
        st.subheader("Platform Post Mix")
        if posts:
            st.bar_chart(pd.DataFrame(posts).groupby("platform").size())
        else:
            st.write("No posts yet.")

elif nav == "Client CRM":
    header("Client CRM", "Add client profiles once, then reuse them for strategy, SEO, social, campaigns, events, and reports.")
    with st.expander("Add / Update Client", expanded=True):
        clients = safe_dataframe(load_json("clients.json", []))
        edit_mode = st.selectbox("Edit existing?", ["Create new"] + [f"{c.get('id')} | {c.get('name')}" for c in clients])
        existing: Dict[str, Any] = {}
        if edit_mode != "Create new":
            client_id = edit_mode.split(" | ")[0]
            existing = client_by_id(client_id) or {}

        col1, col2, col3 = st.columns(3)
        with col1:
            name = st.text_input("Client name", existing.get("name", ""))
            website = st.text_input("Website", existing.get("website", ""))
            country = st.selectbox("Country", COUNTRIES, index=COUNTRIES.index(existing.get("country", "Saudi Arabia")) if existing.get("country") in COUNTRIES else 0)
            city = st.text_input("City / region", existing.get("city", ""))
        with col2:
            industry = st.text_input("Industry", existing.get("industry", ""))
            target_audience = st.text_area("Target audience", existing.get("target_audience", ""), height=80)
            languages = st.text_input("Languages", existing.get("languages", "Arabic, English"))
            monthly_budget = st.text_input("Monthly budget", existing.get("monthly_budget", ""))
        with col3:
            services = st.multiselect("Services", SERVICES, default=existing.get("services", []) if isinstance(existing.get("services"), list) else [])
            brand_tone = st.text_input("Brand tone", existing.get("brand_tone", "professional, direct, helpful"))
            platforms = st.multiselect("Current / target platforms", ["Facebook", "Instagram", "LinkedIn", "TikTok", "YouTube", "X", "Snapchat", "Google Business Profile", "Pinterest", "WhatsApp"], default=existing.get("platforms", []) if isinstance(existing.get("platforms"), list) else [])
        col4, col5 = st.columns(2)
        with col4:
            seo_goals = st.text_area("SEO goals", existing.get("seo_goals", ""))
            social_goals = st.text_area("Social media goals", existing.get("social_goals", ""))
            lead_goals = st.text_area("Lead goals", existing.get("lead_goals", ""))
        with col5:
            competitors = st.text_area("Competitors, comma-separated", ", ".join(existing.get("competitors", [])) if isinstance(existing.get("competitors"), list) else existing.get("competitors", ""))
            approved_keywords = st.text_area("Approved keywords, comma-separated", ", ".join(existing.get("approved_keywords", [])) if isinstance(existing.get("approved_keywords"), list) else existing.get("approved_keywords", ""))
            negative_keywords = st.text_area("Negative keywords, comma-separated", ", ".join(existing.get("negative_keywords", [])) if isinstance(existing.get("negative_keywords"), list) else existing.get("negative_keywords", ""))

        if st.button("Save client", type="primary"):
            if not name.strip():
                st.error("Client name is required.")
            else:
                record = {
                    **existing,
                    "id": existing.get("id") or make_id("client"),
                    "name": name.strip(),
                    "website": website.strip(),
                    "country": country,
                    "city": city.strip(),
                    "industry": industry.strip(),
                    "target_audience": target_audience.strip(),
                    "languages": languages.strip(),
                    "monthly_budget": monthly_budget.strip(),
                    "services": services,
                    "brand_tone": brand_tone.strip(),
                    "platforms": platforms,
                    "seo_goals": seo_goals.strip(),
                    "social_goals": social_goals.strip(),
                    "lead_goals": lead_goals.strip(),
                    "competitors": [x.strip() for x in competitors.split(",") if x.strip()],
                    "approved_keywords": [x.strip() for x in approved_keywords.split(",") if x.strip()],
                    "negative_keywords": [x.strip() for x in negative_keywords.split(",") if x.strip()],
                }
                upsert_record("clients.json", record, prefix="client")
                log_event("info", f"Saved client {name}", "client_crm", {"client_id": record["id"]})
                st.success("Client saved. Refresh/select another page to use it.")

    st.subheader("Client Table")
    df = df_from("clients.json")
    if not df.empty:
        edited = st.data_editor(df, use_container_width=True, num_rows="dynamic")
        if st.button("Save edited client table"):
            save_table("clients.json", edited)
            st.success("Client table saved.")
        delete_id = st.text_input("Delete client by ID")
        if st.button("Delete client") and delete_id:
            count = delete_record("clients.json", delete_id)
            st.warning(f"Deleted {count} client record(s).")
    else:
        st.info("No clients yet. Use the form above.")

elif nav == "Strategy Generator":
    header("AI Strategy Generator", "Creates a full marketing plan. Uses OpenAI only when you add an API key; otherwise it uses built-in templates.")
    client = client_select()
    if client:
        col1, col2, col3 = st.columns(3)
        with col1:
            model = st.text_input("AI model", get_secret("OPENAI_MODEL", "gpt-4.1-mini"))
        with col2:
            use_api = st.checkbox("Use OpenAI API if key exists", value=bool(get_secret("OPENAI_API_KEY")))
        with col3:
            st.write("Recommended platforms")
            st.caption(", ".join(recommended_platforms(client)))
        if st.button("Generate strategy", type="primary"):
            strategy = generate_strategy(client, api_key=get_secret("OPENAI_API_KEY") if use_api else None, model=model)
            append_record("reports.json", {"type": "strategy", "client_id": client.get("id"), "client_name": client.get("name"), "payload": strategy}, prefix="report")
            st.session_state["last_strategy"] = strategy
            add_task("Review generated 90-day strategy", client.get("id"), "Strategy", priority="High")
            st.success("Strategy generated and saved to reports.")
        strategy = st.session_state.get("last_strategy")
        if strategy:
            st.subheader("Generated Strategy")
            json_download_button("Download strategy JSON", strategy, f"strategy_{client.get('name','client')}.json")
            st.json(strategy)

elif nav == "SEO / AEO / GEO":
    header("SEO / AEO / GEO Planner", "Generates keyword bank, schema tasks, answer-engine blocks, and daily SEO execution tasks.")
    client = client_select()
    if client:
        days = st.slider("Plan length", 7, 90, 30)
        if st.button("Generate SEO plan", type="primary"):
            plan = generate_seo_plan(client, days=days)
            append_record("reports.json", {"type": "seo_plan", "client_id": client.get("id"), "client_name": client.get("name"), "payload": plan}, prefix="report")
            for t in plan["tasks"]:
                add_task(t["task"], client.get("id"), "SEO", t["date"], "Medium")
            st.session_state["seo_plan"] = plan
            st.success("SEO/AEO/GEO plan generated and tasks added.")
        plan = st.session_state.get("seo_plan")
        if plan:
            st.subheader("Keyword Bank")
            st.write(", ".join(plan["keyword_bank"]))
            st.subheader("Tasks")
            st.dataframe(pd.DataFrame(plan["tasks"]), use_container_width=True, hide_index=True)
            json_download_button("Download SEO plan JSON", plan, f"seo_plan_{client.get('name','client')}.json")

elif nav == "Social Calendar":
    header("Social Calendar", "Generates 2 posts per day per client with captions, hashtags, image prompts, video prompts, and approval status.")
    client = client_select()
    if client:
        col1, col2, col3 = st.columns(3)
        with col1:
            start = st.date_input("Start date", value=date.today())
        with col2:
            days = st.slider("Number of days", 1, 60, 30)
        with col3:
            posts_per_day = st.number_input("Posts per day", min_value=1, max_value=5, value=int(load_json("settings.json", {}).get("posts_per_client_per_day", 2)))
        if st.button("Generate social calendar", type="primary"):
            new_posts = generate_social_calendar(client, start, days, int(posts_per_day))
            all_posts = safe_dataframe(load_json("content_calendar.json", []))
            # avoid duplicate IDs when regenerating: replace IDs if duplicate
            existing_ids = {p.get("id") for p in all_posts}
            for p in new_posts:
                if p.get("id") in existing_ids:
                    p["id"] = make_id("post")
                all_posts.append(p)
                append_record("approval_queue.json", {"item_type": "social_post", "item_id": p["id"], "client_id": client.get("id"), "client_name": client.get("name"), "status": "Pending", "summary": f"{p['platform']} {p['post_type']} for {p['date']}"}, prefix="approval")
            save_json("content_calendar.json", all_posts)
            log_event("info", f"Generated {len(new_posts)} posts for {client.get('name')}", "social_calendar")
            st.success(f"Generated {len(new_posts)} posts and added them to approval queue.")

    st.subheader("Content Calendar")
    posts_df = df_from("content_calendar.json")
    if not posts_df.empty:
        filter_status = st.multiselect("Filter approval status", sorted(posts_df.get("approval_status", pd.Series(dtype=str)).dropna().unique().tolist()), default=[])
        view_df = posts_df
        if filter_status:
            view_df = posts_df[posts_df["approval_status"].isin(filter_status)]
        edited = st.data_editor(view_df, use_container_width=True, num_rows="dynamic")
        colA, colB, colC = st.columns(3)
        with colA:
            if st.button("Save visible table edits"):
                if filter_status:
                    original = posts_df.set_index("id")
                    visible = edited.set_index("id")
                    original.update(visible)
                    save_table("content_calendar.json", original.reset_index())
                else:
                    save_table("content_calendar.json", edited)
                st.success("Posts saved.")
        with colB:
            selected_ids = st.text_area("Approve post IDs, comma-separated")
            if st.button("Approve selected posts") and selected_ids:
                ids = [x.strip() for x in selected_ids.split(",") if x.strip()]
                posts = safe_dataframe(load_json("content_calendar.json", []))
                for p in posts:
                    if p.get("id") in ids:
                        p["approval_status"] = "Approved"
                        p["status"] = "Approved draft"
                save_json("content_calendar.json", posts)
                st.success(f"Approved {len(ids)} selected ID(s).")
        with colC:
            json_download_button("Download all posts JSON", safe_dataframe(load_json("content_calendar.json", [])), "content_calendar.json")
    else:
        st.info("No posts generated yet.")

elif nav == "Blog Planner":
    header("Blog Planner", "Creates SEO blog titles, meta titles, descriptions, outlines, and schema suggestions.")
    client = client_select()
    if client:
        count = st.slider("Number of blog ideas", 1, 30, 8)
        if st.button("Generate blog plan", type="primary"):
            blogs = generate_blog_plan(client, count=count)
            existing = safe_dataframe(load_json("content_calendar.json", []))
            for b in blogs:
                existing.append({
                    "id": make_id("blog"),
                    "client_id": client.get("id"),
                    "client_name": client.get("name"),
                    "date": (date.today() + timedelta(days=len(existing) % 30)).isoformat(),
                    "platform": "Blog / Website",
                    "post_type": "Blog",
                    "caption": b["title"],
                    "hashtags": "",
                    "status": b["status"],
                    "approval_status": "Pending",
                    "blog_payload": b,
                })
            save_json("content_calendar.json", existing)
            st.session_state["blog_plan"] = blogs
            st.success("Blog plan generated and added as draft ideas.")
        if st.session_state.get("blog_plan"):
            st.dataframe(pd.DataFrame(st.session_state["blog_plan"]), use_container_width=True, hide_index=True)
            json_download_button("Download blog plan JSON", st.session_state["blog_plan"], "blog_plan.json")

elif nav == "Leads & Pipeline":
    header("Leads & Pipeline", "Track leads, scoring, stages, follow-ups, proposals, and daily leads reports.")
    with st.expander("Add Lead", expanded=True):
        col1, col2, col3 = st.columns(3)
        with col1:
            company = st.text_input("Company / lead name")
            contact_person = st.text_input("Contact person")
            country = st.selectbox("Lead country", COUNTRIES)
            industry = st.text_input("Industry")
        with col2:
            email = st.text_input("Email")
            phone = st.text_input("Phone / WhatsApp")
            website = st.text_input("Website")
            lead_source = st.selectbox("Lead source", ["Website", "LinkedIn", "Facebook", "Instagram", "Referral", "Event", "Cold outreach", "WhatsApp", "Other"])
        with col3:
            service_interest = st.multiselect("Service interest", SERVICES)
            budget = st.text_input("Budget")
            timeline = st.text_input("Timeline", "This month")
            next_action = st.text_input("Next action", "Follow up and qualify")
            follow_up_date = st.date_input("Follow-up date", value=date.today())
        notes = st.text_area("Notes")
        if st.button("Save lead", type="primary"):
            lead = {
                "company": company,
                "contact_person": contact_person,
                "country": country,
                "industry": industry,
                "email": email,
                "phone": phone,
                "website": website,
                "lead_source": lead_source,
                "service_interest": ", ".join(service_interest),
                "budget": budget,
                "timeline": timeline,
                "next_action": next_action,
                "follow_up_date": follow_up_date.isoformat(),
                "notes": notes,
                "stage": "New Lead",
            }
            lead["lead_score"] = score_lead(lead)
            lead["priority"] = priority_from_score(lead["lead_score"])
            append_record("leads.json", lead, prefix="lead")
            st.success(f"Lead saved. Score: {lead['lead_score']} / Priority: {lead['priority']}")

    leads_df = df_from("leads.json")
    if not leads_df.empty:
        st.subheader("Pipeline Table")
        edited = st.data_editor(
            leads_df,
            use_container_width=True,
            num_rows="dynamic",
            column_config={"stage": st.column_config.SelectboxColumn("stage", options=PIPELINE_STAGES)},
        )
        if st.button("Save lead table edits"):
            records = edited.fillna("").to_dict(orient="records")
            for r in records:
                r["lead_score"] = score_lead(r)
                r["priority"] = priority_from_score(r["lead_score"])
            save_json("leads.json", records)
            st.success("Pipeline saved and scores recalculated.")
        st.subheader("Daily Leads Report")
        today = date.today().isoformat()
        todays = [l for l in safe_dataframe(load_json("leads.json", [])) if str(l.get("created_at", ""))[:10] == today]
        due = [l for l in safe_dataframe(load_json("leads.json", [])) if str(l.get("follow_up_date", "9999-12-31"))[:10] <= today and l.get("stage") not in ["Won", "Lost"]]
        st.write(f"New leads today: **{len(todays)}** | Follow-ups due: **{len(due)}**")
        st.dataframe(pd.DataFrame(due), use_container_width=True, hide_index=True)
    else:
        st.info("No leads yet.")

elif nav == "Paid Campaigns":
    header("Paid Campaigns", "Generate Google, Meta, LinkedIn, YouTube, TikTok, and retargeting campaign strategy with approval gates.")
    client = client_select()
    if client:
        if st.button("Generate campaign plan", type="primary"):
            campaigns = generate_paid_campaigns(client)
            existing = safe_dataframe(load_json("campaigns.json", []))
            for c in campaigns:
                c.update({"id": make_id("campaign"), "client_id": client.get("id"), "client_name": client.get("name"), "status": "Planned", "created_at": now_iso(), "updated_at": now_iso()})
                existing.append(c)
            save_json("campaigns.json", existing)
            st.success(f"Generated {len(campaigns)} campaign plan(s).")
    campaigns_df = df_from("campaigns.json")
    if not campaigns_df.empty:
        edited = st.data_editor(campaigns_df, use_container_width=True, num_rows="dynamic")
        if st.button("Save campaign edits"):
            save_table("campaigns.json", edited)
            st.success("Campaigns saved.")
        json_download_button("Download campaigns JSON", safe_dataframe(load_json("campaigns.json", [])), "campaigns.json")
    else:
        st.info("No campaign plans yet.")

elif nav == "Events & Offline Marketing":
    header("Events & Offline Marketing", "Create research tasks for exhibitions, business events, banners, signboards, QR landing pages, and follow-up plans.")
    client = client_select()
    if client:
        if st.button("Generate event/offline plan", type="primary"):
            events = generate_event_plan(client)
            existing = safe_dataframe(load_json("events.json", []))
            for e in events:
                e.update({"id": make_id("event"), "client_id": client.get("id"), "client_name": client.get("name"), "status": "Needs research", "created_at": now_iso(), "updated_at": now_iso()})
                existing.append(e)
                add_task(f"Verify event: {e['event_name']}", client.get("id"), "Events", (date.today() + timedelta(days=7)).isoformat(), "Medium")
            save_json("events.json", existing)
            st.success(f"Generated {len(events)} event/offline research item(s).")
    events_df = df_from("events.json")
    if not events_df.empty:
        edited = st.data_editor(events_df, use_container_width=True, num_rows="dynamic")
        if st.button("Save event edits"):
            save_table("events.json", edited)
            st.success("Events saved.")
        json_download_button("Download events JSON", safe_dataframe(load_json("events.json", [])), "events.json")
    else:
        st.info("No event/offline plans yet.")

elif nav == "Approval Queue":
    header("Approval Queue", "Posts, replies, campaign launches, and reports should be approved before automation runs.")
    posts = safe_dataframe(load_json("content_calendar.json", []))
    pending = [p for p in posts if p.get("approval_status") in ["Pending", "Needs approval"]]
    approved = [p for p in posts if p.get("approval_status") == "Approved"]
    rejected = [p for p in posts if p.get("approval_status") == "Rejected"]
    c1, c2, c3 = st.columns(3)
    c1.metric("Pending", len(pending))
    c2.metric("Approved", len(approved))
    c3.metric("Rejected", len(rejected))

    st.subheader("Pending Content")
    if pending:
        for p in pending[:100]:
            with st.expander(f"{p.get('client_name')} | {p.get('platform')} | {p.get('date')} | {p.get('post_type')}"):
                st.write(p.get("caption"))
                st.caption(p.get("hashtags", ""))
                st.write("Image prompt:", p.get("image_prompt", ""))
                st.write("Video prompt:", p.get("video_prompt", ""))
                new_caption = st.text_area("Edit caption", p.get("caption", ""), key=f"cap_{p.get('id')}")
                col1, col2, col3 = st.columns(3)
                if col1.button("Approve", key=f"approve_{p.get('id')}"):
                    for item in posts:
                        if item.get("id") == p.get("id"):
                            item["caption"] = new_caption
                            item["approval_status"] = "Approved"
                            item["status"] = "Approved draft"
                            item["updated_at"] = now_iso()
                    save_json("content_calendar.json", posts)
                    st.success("Approved.")
                    st.rerun()
                if col2.button("Reject", key=f"reject_{p.get('id')}"):
                    for item in posts:
                        if item.get("id") == p.get("id"):
                            item["approval_status"] = "Rejected"
                            item["status"] = "Rejected"
                            item["updated_at"] = now_iso()
                    save_json("content_calendar.json", posts)
                    st.warning("Rejected.")
                    st.rerun()
                if col3.button("Need edit", key=f"edit_{p.get('id')}"):
                    for item in posts:
                        if item.get("id") == p.get("id"):
                            item["caption"] = new_caption
                            item["approval_status"] = "Needs revision"
                            item["status"] = "Needs revision"
                            item["updated_at"] = now_iso()
                    save_json("content_calendar.json", posts)
                    st.info("Marked for revision.")
                    st.rerun()
    else:
        st.success("No pending content.")

    st.subheader("Reply Suggestion Generator")
    client = client_select("Client for reply") if safe_dataframe(load_json("clients.json", [])) else None
    message = st.text_area("Paste comment/message here")
    if client and st.button("Generate safe reply suggestion") and message:
        reply = generate_reply_suggestion(message, client)
        st.json(reply)
        append_record("approval_queue.json", {"item_type": "reply", "client_id": client.get("id"), "client_name": client.get("name"), "status": "Pending", "source_message": message, "reply_suggestion": reply}, prefix="approval")

elif nav == "Reports":
    header("Reports", "Generate daily marketing, SEO, social, leads, campaign, and automation reports. Export Markdown, JSON, or PDF.")
    report_date = st.date_input("Report date", value=date.today())
    if st.button("Generate daily report", type="primary"):
        report = generate_daily_report(
            safe_dataframe(load_json("clients.json", [])),
            safe_dataframe(load_json("content_calendar.json", [])),
            safe_dataframe(load_json("leads.json", [])),
            safe_dataframe(load_json("tasks.json", [])),
            safe_dataframe(load_json("campaigns.json", [])),
            safe_dataframe(load_json("error_log.json", [])),
            report_date.isoformat(),
        )
        append_record("reports.json", {"type": "daily_report", "report_date": report_date.isoformat(), "payload": report}, prefix="report")
        st.session_state["daily_report"] = report
        st.success("Daily report generated and saved.")
    report = st.session_state.get("daily_report")
    if report:
        md = report_to_markdown(report)
        st.markdown(md)
        st.download_button("Download Markdown report", md, file_name=f"daily_report_{report['report_date']}.md", mime="text/markdown")
        json_download_button("Download JSON report", report, f"daily_report_{report['report_date']}.json")
        EXPORT_DIR.mkdir(exist_ok=True)
        pdf_path = export_report_pdf(report, EXPORT_DIR / f"daily_report_{report['report_date']}.pdf")
        st.download_button("Download PDF report", pdf_path.read_bytes(), file_name=pdf_path.name, mime="application/pdf")

    st.subheader("Saved Reports")
    reports_df = df_from("reports.json")
    if not reports_df.empty:
        st.dataframe(reports_df[[c for c in reports_df.columns if c != "payload"]], use_container_width=True, hide_index=True)

elif nav == "Automation Center":
    header("Automation Center", "Export UI.Vision macros and local Selenium templates. Streamlit Cloud cannot control your browser; run browser automation locally.")
    st.warning("Do not store passwords in macros. Use logged-in browser profiles, password managers, and manual approval gates.")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Generate UI.Vision macro ZIP", type="primary"):
            zip_path = export_macro_zip()
            st.session_state["macro_zip"] = zip_path
            log_event("info", "Generated UI.Vision macro zip", "automation_center", {"path": str(zip_path)})
        if st.session_state.get("macro_zip"):
            p = Path(st.session_state["macro_zip"])
            st.download_button("Download UI.Vision macros", p.read_bytes(), file_name=p.name, mime="application/zip")

    with col2:
        selenium_path = ROOT / "tools" / "selenium_local_runner.py"
        st.download_button("Download Selenium local runner", selenium_path.read_text(encoding="utf-8"), file_name="selenium_local_runner.py", mime="text/x-python")

    st.subheader("Approved Posts Ready for Scheduling")
    posts = safe_dataframe(load_json("content_calendar.json", []))
    approved = [p for p in posts if p.get("approval_status") == "Approved" and p.get("automation_status") in ["Not scheduled", ""]]
    st.dataframe(pd.DataFrame(approved), use_container_width=True, hide_index=True)
    if st.button("Create dry-run automation tasks for approved posts"):
        for p in approved:
            append_record("tasks.json", {"title": f"Schedule approved {p.get('platform')} post", "client_id": p.get("client_id"), "module": "Automation", "due_date": p.get("date"), "priority": "High", "status": "Open", "source_post_id": p.get("id")}, prefix="task")
        log_event("info", f"Created {len(approved)} dry-run automation tasks", "automation_center")
        st.success(f"Created {len(approved)} scheduling task(s).")

    st.subheader("Automation Logs")
    logs_df = df_from("automation_logs.json")
    if not logs_df.empty:
        st.dataframe(logs_df.tail(200), use_container_width=True, hide_index=True)
    else:
        st.info("No automation logs yet.")

elif nav == "Settings & Data":
    header("Settings & Data", "Configure safe mode, reports, backup/import, and deployment secrets.")
    settings = load_json("settings.json", {})
    with st.form("settings_form"):
        posts_per_day = st.number_input("Default posts per client per day", min_value=1, max_value=5, value=int(settings.get("posts_per_client_per_day", 2)))
        report_time = st.text_input("Default daily report time", settings.get("default_report_time", "18:00"))
        approval_publishing = st.checkbox("Approval required for publishing", value=bool(settings.get("approval_required_for_publishing", True)))
        approval_replies = st.checkbox("Approval required for comment/DM replies", value=bool(settings.get("approval_required_for_replies", True)))
        safe = st.checkbox("Safe mode", value=bool(settings.get("safe_mode", True)))
        submitted = st.form_submit_button("Save settings")
    if submitted:
        settings.update({
            "posts_per_client_per_day": int(posts_per_day),
            "default_report_time": report_time,
            "approval_required_for_publishing": approval_publishing,
            "approval_required_for_replies": approval_replies,
            "safe_mode": safe,
            "updated_at": now_iso(),
        })
        save_json("settings.json", settings)
        st.success("Settings saved.")

    st.subheader("AI Setup")
    st.write("For live AI generation, add `OPENAI_API_KEY` and optional `OPENAI_MODEL` in Streamlit secrets. The app works without an AI key using template generation.")
    st.code('OPENAI_API_KEY = "sk-your-key-here"\nOPENAI_MODEL = "gpt-4.1-mini"', language="toml")

    st.subheader("Data Backup / Import")
    if st.button("Export full ERP data ZIP"):
        zip_path = export_data_zip()
        st.session_state["data_zip"] = zip_path
    if st.session_state.get("data_zip"):
        zp = Path(st.session_state["data_zip"])
        st.download_button("Download data backup ZIP", zp.read_bytes(), file_name=zp.name, mime="application/zip")

    uploaded = st.file_uploader("Import data ZIP generated by this app", type=["zip"])
    if uploaded and st.button("Import data"):
        imported = import_data_zip(uploaded.getvalue())
        st.success(f"Imported: {', '.join(imported)}")

    st.subheader("Raw Data Files")
    for file in sorted(DATA_DIR.glob("*.json")):
        with st.expander(file.name):
            st.code(file.read_text(encoding="utf-8")[:20000], language="json")
