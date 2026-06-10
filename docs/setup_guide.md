# Setup Guide

## 1. Prepare files

Keep these files in one GitHub repository root:

- `app.py`
- `requirements.txt`
- `marketing_erp/`
- `data/`
- `templates/`
- `automations/`
- `tools/`

## 2. Local run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## 3. Streamlit Cloud run

1. Push repo to GitHub.
2. In Streamlit Community Cloud, create app.
3. Select repository, branch, and `app.py`.
4. Add secrets in app settings if needed.
5. Deploy.

## 4. AI key

The app works without AI API using deterministic templates. For live AI output, add this in Streamlit secrets:

```toml
OPENAI_API_KEY = "sk-your-key"
OPENAI_MODEL = "gpt-4.1-mini"
```

## 5. UI.Vision macros

1. Open Automation Center.
2. Click Generate UI.Vision macro ZIP.
3. Download ZIP.
4. Open UI.Vision browser extension.
5. Import each macro JSON.
6. Replace placeholder selectors by recording the real page elements.
7. Run only in safe mode first.

## 6. Selenium automation

Selenium is local-only:

```bash
pip install -r requirements-automation.txt
python tools/selenium_local_runner.py --data-dir data --dry-run
```

Only use browser profiles that you control. Do not store passwords in the script.
