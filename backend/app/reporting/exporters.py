from __future__ import annotations

import csv
import io
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.schemas import RunDetail


def _csv_safe_cell(value: object) -> str:
    if value is None:
        return ""
    text = str(value)
    # Neutralize dangerous spreadsheet formula prefixes (=, +, tab, CR) without mangling BibTeX '@'
    if text and text[0] in ("=", "+", "\t", "\r"):
        return "'" + text
    return text


def export_run_json(run: RunDetail) -> bytes:
    return run.model_dump_json(indent=2).encode("utf-8")


def export_run_csv(run: RunDetail) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "index",
            "ref_id",
            "status",
            "resolution_reason",
            "match_strength",
            "match_score_heuristic",
            "flags",
            "raw_text",
            "parsed_title",
            "parsed_authors",
            "parsed_year",
            "parsed_venue",
            "parsed_doi",
            "parsed_arxiv_id",
            "candidate_provider",
            "candidate_source_id",
            "candidate_title",
            "candidate_authors",
            "candidate_year",
            "candidate_venue",
            "candidate_doi",
            "candidate_arxiv_id",
            "candidate_url",
            "candidate_retrieved_at",
            "human_reviewed",
            "human_note",
            "explanation",
        ]
    )

    for ref in run.references:
        cand = ref.selected_candidate
        writer.writerow(
            [
                ref.index,
                ref.ref_id,
                ref.status.value,
                ref.resolution_reason.value,
                ref.match_strength.value,
                "" if ref.match_score is None else ref.match_score,
                "; ".join(f.value for f in ref.flags),
                _csv_safe_cell(ref.raw_text),
                _csv_safe_cell(ref.parsed.title),
                _csv_safe_cell("; ".join(ref.parsed.authors)),
                "" if ref.parsed.year is None else ref.parsed.year,
                _csv_safe_cell(ref.parsed.venue),
                _csv_safe_cell(ref.parsed.doi),
                _csv_safe_cell(ref.parsed.arxiv_id),
                cand.provider.value if cand else "",
                _csv_safe_cell(cand.source_record_id if cand else ""),
                _csv_safe_cell(cand.title if cand else ""),
                _csv_safe_cell("; ".join(cand.authors) if cand else ""),
                "" if (not cand or cand.year is None) else cand.year,
                _csv_safe_cell(cand.venue if cand else ""),
                _csv_safe_cell(cand.doi if cand else ""),
                _csv_safe_cell(cand.arxiv_id if cand else ""),
                _csv_safe_cell(cand.url if cand else ""),
                cand.retrieved_at if cand else "",
                "true" if ref.human_reviewed else "false",
                _csv_safe_cell(ref.human_note),
                _csv_safe_cell(ref.explanation),
            ]
        )

    return buf.getvalue().encode("utf-8")


def export_run_pdf(run: RunDetail) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=letter,
        leftMargin=0.6 * inch,
        rightMargin=0.6 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
        title=f"CiteGuard Audit Report - {run.label}",
        author="CiteGuard",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "CiteGuardTitle",
        parent=styles["Heading1"],
        fontSize=16,
        spaceAfter=6,
        textColor=colors.HexColor("#111827"),
    )
    h2_style = ParagraphStyle(
        "CiteGuardH2",
        parent=styles["Heading2"],
        fontSize=12,
        spaceBefore=10,
        spaceAfter=4,
        textColor=colors.HexColor("#1F2937"),
    )
    body_style = ParagraphStyle(
        "CiteGuardBody",
        parent=styles["BodyText"],
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#1F2937"),
    )
    muted_style = ParagraphStyle(
        "CiteGuardMuted",
        parent=styles["BodyText"],
        fontSize=8,
        leading=10.5,
        textColor=colors.HexColor("#4B5563"),
    )

    story = []
    story.append(Paragraph(f"CiteGuard Evidence-First Audit Report: {escape(run.label)}", title_style))
    story.append(
        Paragraph(
            f"Run ID: {escape(run.run_id)} | Created: {escape(run.created_at)} | "
            f"Completed: {escape(run.completed_at or 'N/A')} | Run Status: {escape(run.run_status)} | "
            f"Providers: {escape(', '.join(p.value for p in run.providers_used))}",
            muted_style,
        )
    )
    story.append(Spacer(1, 6))
    story.append(
        Paragraph(
            "<b>Limitations &amp; Notice:</b> This audit report summarizes deterministic metadata comparisons against "
            "queried scholarly registries. It does not constitute official academic certification or prove fabrication "
            "when a record is unresolved. Match scores are heuristic ranking signals (0–100), not calibrated probabilities.",
            muted_style,
        )
    )
    story.append(Spacer(1, 10))

    # Summary Table
    story.append(Paragraph("Verification Summary", h2_style))
    summary_data = [
        ["Total", "Verified Match", "Metadata Mismatch", "Incomplete", "Unresolved", "Conflicting", "Retraction Alerts"],
        [
            str(run.stats.total),
            str(run.stats.verified_match),
            str(run.stats.metadata_mismatch),
            str(run.stats.incomplete),
            str(run.stats.unresolved),
            str(run.stats.conflicting_records),
            str(run.stats.retraction_alerts),
        ],
    ]
    summary_table = Table(summary_data, colWidths=[0.7 * inch, 1.0 * inch, 1.2 * inch, 0.85 * inch, 0.85 * inch, 0.9 * inch, 1.1 * inch])
    summary_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F3F4F6")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#111827")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D1D5DB")),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(summary_table)
    story.append(Spacer(1, 12))

    # Per-reference breakdown
    story.append(Paragraph("Reference Audit Details", h2_style))
    for ref in run.references:
        flags_txt = ", ".join(f.value for f in ref.flags) if ref.flags else "none"
        score_txt = f"{ref.match_score:.1f} (heuristic)" if ref.match_score is not None else "N/A"
        story.append(
            Paragraph(
                f"<b>[{ref.index + 1}] Status: {escape(ref.status.value)}</b> | "
                f"Strength: {escape(ref.match_strength.value)} | "
                f"Score: {escape(score_txt)} | Flags: {escape(flags_txt)}",
                body_style,
            )
        )
        story.append(Paragraph(f"<b>Original Citation:</b> {escape(ref.raw_text)}", body_style))

        # Submitted vs Retrieved Metadata & Field Comparisons
        if ref.selected_candidate is not None:
            cand = ref.selected_candidate
            story.append(
                Paragraph(
                    f"<b>Matched Evidence ({escape(cand.provider.value)}):</b> {escape(cand.title)} "
                    f"| Source ID: {escape(cand.source_record_id)} "
                    f"| URL: {escape(cand.url or 'N/A')} | Retrieved: {escape(cand.retrieved_at)}",
                    body_style,
                )
            )
        else:
            story.append(Paragraph("<b>Matched Evidence:</b> No sufficiently identifying candidate selected.", body_style))

        if ref.field_diffs:
            diff_rows = [["Field", "Submitted", "Retrieved", "State"]]
            for d in ref.field_diffs:
                diff_rows.append(
                    [
                        Paragraph(escape(d.field), muted_style),
                        Paragraph(escape(d.submitted or "—"), muted_style),
                        Paragraph(escape(d.verified or "—"), muted_style),
                        Paragraph(escape(d.state.value), muted_style),
                    ]
                )
            diff_table = Table(diff_rows, colWidths=[0.75 * inch, 2.55 * inch, 2.55 * inch, 1.05 * inch])
            diff_table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F9FAFB")),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 0), (-1, -1), 7.5),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#E5E7EB")),
                        ("TOPPADDING", (0, 0), (-1, -1), 3),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                    ]
                )
            )
            story.append(Spacer(1, 3))
            story.append(diff_table)
            story.append(Spacer(1, 4))

        # Provider traces
        trace_summary = "; ".join(
            f"{t.provider.value}: {t.status.value} ({t.latency_ms}ms, hits={t.retrieved_count}"
            + (", cached" if t.cached else "")
            + (f", HTTP {t.http_status}" if t.http_status else "")
            + ")"
            for t in ref.provider_traces
        )
        story.append(Paragraph(f"<b>Provider Traces:</b> {escape(trace_summary or 'None')}", muted_style))
        story.append(Paragraph(f"<b>Explanation:</b> {escape(ref.explanation)}", muted_style))

        if ref.human_reviewed:
            story.append(
                Paragraph(
                    f"<b>Human Review:</b> Reviewed (Selected candidate: {escape(ref.selected_candidate_id or 'none')})"
                    + (f" — Note: {escape(ref.human_note)}" if ref.human_note else ""),
                    muted_style,
                )
            )
        story.append(Spacer(1, 10))

    doc.build(story)
    return buf.getvalue()
