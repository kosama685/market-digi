# Usama Khan Digital Marketing ERP - Streamlit App

A practical Streamlit-based ERP for SEO, AEO/GEO, social media planning, content approvals, lead pipeline, paid campaign planning, exhibition/offline marketing research, daily reports, UI.Vision macro exports, and local Selenium automation templates.

## What this app does

- Client CRM for Saudi Arabia, Pakistan, UK/EU/US, Estonia, and other markets.
- Full marketing strategy generation using either templates or OpenAI API.
- SEO / AEO / GEO planner with keyword bank, schema recommendations, and task creation.
- Social calendar generator with 2 posts per day per client.
- Blog planner with meta titles, descriptions, outlines, and schema ideas.
- Leads and pipeline CRM with scoring, priority, follow-up dates, and stages.
- Paid campaign strategy generator for Google, Meta, LinkedIn, YouTube, TikTok, and retargeting.
- Events and offline marketing planner for exhibitions, banners, signboards, QR lead capture, and follow-up.
- Approval queue for posts and replies.
- Daily reports in dashboard, Markdown, JSON, and PDF.
- UI.Vision macro ZIP generator.
- Local Selenium runner template for dry-run/browser automation.

## Important limitation

This is not a magic bot that can safely control all social platforms from Streamlit Cloud. Streamlit Cloud runs on a remote server and cannot use your logged-in browser sessions. For browser automation, export UI.Vision macros or run the Selenium runner locally from your own computer.

The system is designed with safe approval gates:

- Posts are generated as drafts.
- Replies are generated as suggestions.
- Paid campaign spend requires approval.
- Browser automation creates tasks/proofs; selectors must be updated manually.
- Passwords are never stored in code or macros.

## Local setup

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Optional local browser automation:

```bash
pip install -r requirements-automation.txt
python tools/selenium_local_runner.py --data-dir data --dry-run
```

## Streamlit Community Cloud deployment

1. Create a GitHub repository.
2. Upload all files in this folder to the repository root.
3. Make sure `app.py` and `requirements.txt` are in the root.
4. Open Streamlit Community Cloud and create a new app from your GitHub repo.
5. Set the main file path to `app.py`.
6. Add secrets if you want AI generation:

```toml
OPENAI_API_KEY = "sk-your-key-here"
OPENAI_MODEL = "gpt-4.1-mini"
```

7. Deploy.

## Folder structure

```text
app.py
requirements.txt
requirements-automation.txt
sample_secrets.toml
marketing_erp/
  storage.py
  generators.py
  scoring.py
  reports.py
  ui_vision.py
data/
  clients.json
  leads.json
  content_calendar.json
  approval_queue.json
  tasks.json
  campaigns.json
  events.json
  reports.json
  automation_logs.json
  error_log.json
  settings.json
templates/
  *.json
automations/uivision/
  generated macro JSON files
tools/
  selenium_local_runner.py
docs/
  setup_guide.md
  workflow.md
  safety_checklist.md
```

## How to use daily

1. Add/update client profile.
2. Generate strategy.
3. Generate SEO plan.
4. Generate social calendar.
5. Review and approve posts.
6. Export UI.Vision macros or create local automation tasks.
7. Add and update leads.
8. Generate daily report.
9. Review errors and tasks before the next run.

## Scaling to 1000+ projects

Start with JSON for testing. For serious production use with 1000+ clients, upgrade storage to PostgreSQL or Supabase, add authentication, permissions, audit logs, background jobs, API integrations, and official social platform APIs.
