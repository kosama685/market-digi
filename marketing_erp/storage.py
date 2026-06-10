from __future__ import annotations

import json
import os
import shutil
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
EXPORT_DIR = ROOT / "exports"

DEFAULT_FILES: Dict[str, Any] = {
    "clients.json": [],
    "leads.json": [],
    "content_calendar.json": [],
    "approval_queue.json": [],
    "tasks.json": [],
    "campaigns.json": [],
    "events.json": [],
    "reports.json": [],
    "automation_logs.json": [],
    "error_log.json": [],
    "settings.json": {
        "posts_per_client_per_day": 2,
        "default_report_time": "18:00",
        "approval_required_for_publishing": True,
        "approval_required_for_replies": True,
        "preferred_stack": "Streamlit + JSON data + UI.Vision exports + optional AI API",
        "safe_mode": True,
    },
}


def now_iso() -> str:
    return datetime.now().replace(microsecond=0).isoformat()


def make_id(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex[:10]}"


def ensure_data_files() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    for filename, default_value in DEFAULT_FILES.items():
        path = DATA_DIR / filename
        if not path.exists():
            save_json(filename, default_value)


def load_json(filename: str, default: Any | None = None) -> Any:
    ensure_data_files()
    path = DATA_DIR / filename
    if not path.exists():
        return default if default is not None else DEFAULT_FILES.get(filename, [])
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError:
        backup = DATA_DIR / f"{path.stem}.corrupt.{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        shutil.copy2(path, backup)
        return default if default is not None else DEFAULT_FILES.get(filename, [])


def save_json(filename: str, data: Any) -> Path:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    path = DATA_DIR / filename
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    tmp.replace(path)
    return path


def upsert_record(filename: str, record: Dict[str, Any], id_field: str = "id", prefix: str = "rec") -> Dict[str, Any]:
    records: List[Dict[str, Any]] = load_json(filename, [])
    if not record.get(id_field):
        record[id_field] = make_id(prefix)
        record.setdefault("created_at", now_iso())
    record["updated_at"] = now_iso()
    found = False
    for idx, existing in enumerate(records):
        if existing.get(id_field) == record[id_field]:
            records[idx] = record
            found = True
            break
    if not found:
        records.append(record)
    save_json(filename, records)
    return record


def delete_record(filename: str, record_id: str, id_field: str = "id") -> int:
    records: List[Dict[str, Any]] = load_json(filename, [])
    kept = [r for r in records if r.get(id_field) != record_id]
    save_json(filename, kept)
    return len(records) - len(kept)


def append_record(filename: str, record: Dict[str, Any], prefix: str = "rec") -> Dict[str, Any]:
    records: List[Dict[str, Any]] = load_json(filename, [])
    record.setdefault("id", make_id(prefix))
    record.setdefault("created_at", now_iso())
    record["updated_at"] = now_iso()
    records.append(record)
    save_json(filename, records)
    return record


def log_event(level: str, message: str, module: str = "system", extra: Dict[str, Any] | None = None) -> None:
    log = {
        "id": make_id("log"),
        "timestamp": now_iso(),
        "level": level,
        "module": module,
        "message": message,
        "extra": extra or {},
    }
    append_record("automation_logs.json", log, prefix="log")
    if level.lower() in {"error", "critical"}:
        append_record("error_log.json", log, prefix="err")


def export_data_zip(include_templates: bool = True, include_automations: bool = True) -> Path:
    ensure_data_files()
    EXPORT_DIR.mkdir(exist_ok=True)
    zip_path = EXPORT_DIR / f"marketing_erp_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in DATA_DIR.rglob("*"):
            if path.is_file():
                zf.write(path, path.relative_to(ROOT))
        if include_templates:
            for path in (ROOT / "templates").rglob("*"):
                if path.is_file():
                    zf.write(path, path.relative_to(ROOT))
        if include_automations:
            for path in (ROOT / "automations").rglob("*"):
                if path.is_file():
                    zf.write(path, path.relative_to(ROOT))
    return zip_path


def import_data_zip(zip_file_bytes: bytes) -> List[str]:
    """Import only files under data/*.json to avoid overwriting application code."""
    imported: List[str] = []
    tmp_path = EXPORT_DIR / f"import_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip"
    EXPORT_DIR.mkdir(exist_ok=True)
    tmp_path.write_bytes(zip_file_bytes)
    with zipfile.ZipFile(tmp_path, "r") as zf:
        for name in zf.namelist():
            normalized = Path(name)
            if len(normalized.parts) == 2 and normalized.parts[0] == "data" and normalized.suffix == ".json":
                content = zf.read(name)
                json.loads(content.decode("utf-8"))
                target = DATA_DIR / normalized.name
                target.write_bytes(content)
                imported.append(normalized.name)
    return imported


def safe_dataframe(records: Any) -> List[Dict[str, Any]]:
    if isinstance(records, list):
        return [r for r in records if isinstance(r, dict)]
    return []
