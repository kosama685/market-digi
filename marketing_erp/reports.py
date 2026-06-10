from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict


def report_to_markdown(report: Dict[str, Any]) -> str:
    lines = [
        f"# Daily Marketing & Leads Report - {report.get('report_date', '')}",
        "",
        f"Generated: {report.get('generated_at', '')}",
        "",
        "## Executive Summary",
        report.get("executive_summary", ""),
        "",
        "## KPI Snapshot",
    ]
    for key, value in report.get("kpis", {}).items():
        lines.append(f"- **{key.replace('_', ' ').title()}**: {value}")

    sections = [
        ("Posts Today", "posts_today"),
        ("New Leads Today", "new_leads_today"),
        ("Follow-ups Due", "followups_due"),
        ("Tasks Due", "tasks_due"),
        ("Active Campaigns", "campaigns_active"),
        ("Errors", "errors"),
    ]
    for title, key in sections:
        lines.extend(["", f"## {title}"])
        items = report.get(key, [])
        if not items:
            lines.append("No items.")
            continue
        for idx, item in enumerate(items[:25], start=1):
            if isinstance(item, dict):
                summary_fields = [
                    item.get("client_name"), item.get("platform"), item.get("post_type"),
                    item.get("name"), item.get("contact_person"), item.get("campaign_name"),
                    item.get("message"), item.get("task"), item.get("stage"), item.get("status"),
                ]
                summary = " | ".join(str(x) for x in summary_fields if x)
                lines.append(f"{idx}. {summary or json.dumps(item, ensure_ascii=False)[:250]}")
            else:
                lines.append(f"{idx}. {item}")

    lines.extend(["", "## Recommendations"])
    for rec in report.get("recommendations", []):
        lines.append(f"- {rec}")
    return "\n".join(lines)


def export_report_pdf(report: Dict[str, Any], output_path: Path) -> Path:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer

    markdown = report_to_markdown(report)
    styles = getSampleStyleSheet()
    doc = SimpleDocTemplate(str(output_path), pagesize=A4, title=f"Marketing Report {report.get('report_date', '')}")
    story = []
    for raw_line in markdown.splitlines():
        line = raw_line.strip()
        if not line:
            story.append(Spacer(1, 8))
            continue
        if line.startswith("# "):
            story.append(Paragraph(line[2:], styles["Title"]))
        elif line.startswith("## "):
            story.append(Paragraph(line[3:], styles["Heading2"]))
        elif line.startswith("- "):
            story.append(Paragraph("• " + line[2:].replace("**", ""), styles["BodyText"]))
        else:
            story.append(Paragraph(line.replace("**", ""), styles["BodyText"]))
    doc.build(story)
    return output_path
