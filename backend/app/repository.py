from __future__ import annotations

import json
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session, selectinload

from app.database import (
    CandidateRecordRow,
    ProviderCacheRow,
    ProviderTraceRow,
    ReferenceResultRow,
    ReviewEventRow,
    RunRow,
)
from app.providers.base import CandidateBiblio
from app.schemas import (
    CandidateRecord,
    DashboardSummary,
    FieldComparison,
    FormattedCitations,
    InputMode,
    IntegrityFlag,
    MatchStrength,
    ParsedCitation,
    ProviderName,
    ProviderTrace,
    ProviderTraceStatus,
    ReferenceResult,
    ResolutionReason,
    RunDetail,
    RunsResponse,
    RunSummary,
    RunSummaryStats,
    VerificationStatus,
)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


class RunRepository:
    """SQLite persistence repository for verification runs, candidates, traces, cache, and reviews."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def save_run(
        self,
        *,
        run: RunDetail,
        raw_input: str,
        decision_policy_version: str,
        prompt_version: Optional[str] = None,
        model_id: Optional[str] = None,
        raw_snapshots: Optional[dict[str, dict]] = None,
        biblio_by_candidate: Optional[dict[str, CandidateBiblio]] = None,
    ) -> RunDetail:
        snapshots = raw_snapshots or {}
        biblio_map = biblio_by_candidate or {}
        try:
            run_row = RunRow(
                run_id=run.run_id,
                label=run.label,
                created_at=run.created_at,
                completed_at=run.completed_at,
                input_mode=run.input_mode.value,
                raw_input=raw_input,
                use_llm_extraction=run.use_llm_extraction,
                prompt_version=prompt_version,
                model_id=model_id,
                providers_used_json=json.dumps([p.value for p in run.providers_used]),
                processing_time_ms=run.processing_time_ms,
                run_status=run.run_status,
                stats_json=run.stats.model_dump_json(),
                decision_policy_version=decision_policy_version,
            )
            self.db.add(run_row)
            self.db.flush()

            for ref in run.references:
                ref_row = ReferenceResultRow(
                    ref_id=ref.ref_id,
                    run_id=run.run_id,
                    ref_index=ref.index,
                    raw_text=ref.raw_text,
                    parsed_json=ref.parsed.model_dump_json(),
                    status=ref.status.value,
                    resolution_reason=ref.resolution_reason.value,
                    match_strength=ref.match_strength.value,
                    match_score=ref.match_score,
                    flags_json=json.dumps([f.value for f in ref.flags]),
                    explanation=ref.explanation,
                    field_diffs_json=json.dumps([d.model_dump(mode="json") for d in ref.field_diffs]),
                    selected_candidate_id=ref.selected_candidate_id,
                    corrected_citations_json=(
                        ref.corrected_citations.model_dump_json()
                        if ref.corrected_citations is not None
                        else None
                    ),
                    provider_traces_json=json.dumps(
                        [t.model_dump(mode="json") for t in ref.provider_traces]
                    ),
                    human_reviewed=ref.human_reviewed,
                    human_note=ref.human_note,
                )
                self.db.add(ref_row)
                self.db.flush()

                all_candidates: list[CandidateRecord] = []
                if ref.selected_candidate is not None:
                    all_candidates.append(ref.selected_candidate)
                for alt in ref.alternate_candidates:
                    if all(c.candidate_id != alt.candidate_id for c in all_candidates):
                        all_candidates.append(alt)

                for cand in all_candidates:
                    snap = snapshots.get(cand.candidate_id)
                    bib = biblio_map.get(cand.candidate_id)
                    cand_row = CandidateRecordRow(
                        candidate_id=cand.candidate_id,
                        ref_id=ref.ref_id,
                        provider=cand.provider.value,
                        source_record_id=cand.source_record_id,
                        url=cand.url,
                        title=cand.title,
                        authors_json=json.dumps(cand.authors),
                        year=cand.year,
                        venue=cand.venue,
                        volume=bib.volume if bib else None,
                        issue=bib.issue if bib else None,
                        pages=bib.pages if bib else None,
                        article_number=bib.article_number if bib else None,
                        doi=cand.doi,
                        arxiv_id=cand.arxiv_id,
                        publication_type=cand.publication_type,
                        match_score=cand.match_score,
                        is_retracted=cand.is_retracted,
                        update_notice=cand.update_notice,
                        retrieved_at=cand.retrieved_at,
                        raw_snapshot_json=json.dumps(snap) if snap is not None else None,
                    )
                    self.db.add(cand_row)

                for trace in ref.provider_traces:
                    trace_row = ProviderTraceRow(
                        trace_id=str(uuid.uuid4()),
                        run_id=run.run_id,
                        ref_id=ref.ref_id,
                        provider=trace.provider.value,
                        status=trace.status.value,
                        http_status=trace.http_status,
                        query_summary=trace.query_summary,
                        latency_ms=trace.latency_ms,
                        cached=trace.cached,
                        error_message=trace.error_message,
                        retrieved_count=trace.retrieved_count,
                        checked_at=run.completed_at or run.created_at,
                    )
                    self.db.add(trace_row)

            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return run

    def get_run(self, run_id: str) -> Optional[RunDetail]:
        stmt = (
            select(RunRow)
            .where(RunRow.run_id == run_id)
            .options(
                selectinload(RunRow.references).selectinload(ReferenceResultRow.candidates),
            )
        )
        row = self.db.execute(stmt).scalar_one_or_none()
        if row is None:
            return None
        return self._row_to_run_detail(row)

    def list_runs(self, *, limit: int = 50, offset: int = 0) -> RunsResponse:
        rows = (
            self.db.execute(
                select(RunRow).order_by(desc(RunRow.created_at)).limit(limit).offset(offset)
            )
            .scalars()
            .all()
        )
        runs = [self._row_to_run_summary(r) for r in rows]

        total_runs = self.db.execute(select(func.count(RunRow.run_id))).scalar_one()
        all_stats_rows = self.db.execute(select(RunRow.stats_json)).scalars().all()
        dashboard = DashboardSummary(total_runs=int(total_runs))
        for raw_stats in all_stats_rows:
            s = RunSummaryStats.model_validate_json(raw_stats)
            dashboard.total_references += s.total
            dashboard.verified_match += s.verified_match
            dashboard.metadata_mismatch += s.metadata_mismatch
            dashboard.incomplete += s.incomplete
            dashboard.unresolved += s.unresolved
            dashboard.conflicting_records += s.conflicting_records
            dashboard.retraction_alerts += s.retraction_alerts

        return RunsResponse(dashboard=dashboard, runs=runs)

    def delete_run(self, run_id: str) -> bool:
        row = self.db.execute(select(RunRow).where(RunRow.run_id == run_id)).scalar_one_or_none()
        if row is None:
            return False
        try:
            self.db.delete(row)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return True

    def get_reference_with_candidates(
        self, run_id: str, ref_id: str
    ) -> Optional[tuple[ReferenceResult, list[CandidateRecord]]]:
        found = self.get_reference_with_candidates_and_biblio(run_id, ref_id)
        if found is None:
            return None
        ref, candidates, _ = found
        return ref, candidates

    def get_reference_with_candidates_and_biblio(
        self, run_id: str, ref_id: str
    ) -> Optional[tuple[ReferenceResult, list[CandidateRecord], dict[str, CandidateBiblio]]]:
        stmt = (
            select(ReferenceResultRow)
            .where(ReferenceResultRow.run_id == run_id, ReferenceResultRow.ref_id == ref_id)
            .options(selectinload(ReferenceResultRow.candidates))
        )
        row = self.db.execute(stmt).scalar_one_or_none()
        if row is None:
            return None
        candidates = [self._row_to_candidate(c) for c in row.candidates]
        biblio_map = {c.candidate_id: self._extract_biblio_from_row(c) for c in row.candidates}
        return self._row_to_reference(row), candidates, biblio_map

    def _extract_biblio_from_row(self, row: CandidateRecordRow) -> CandidateBiblio:
        volume = row.volume
        issue = row.issue
        pages = row.pages
        article_number = row.article_number
        if not any((volume, issue, pages, article_number)) and row.raw_snapshot_json:
            try:
                snap = json.loads(row.raw_snapshot_json)
                if isinstance(snap, dict):
                    if row.provider == ProviderName.crossref.value:
                        volume = str(snap["volume"]).strip() if snap.get("volume") else None
                        issue = str(snap["issue"]).strip() if snap.get("issue") else None
                        pages = str(snap["page"]).strip() if snap.get("page") else None
                        article_number = (
                            str(snap["article-number"]).strip()
                            if snap.get("article-number")
                            else None
                        )
                    elif row.provider == ProviderName.openalex.value and isinstance(
                        snap.get("biblio"), dict
                    ):
                        b = snap["biblio"]
                        volume = str(b["volume"]).strip() if b.get("volume") else None
                        issue = str(b["issue"]).strip() if b.get("issue") else None
                        fp = str(b.get("first_page") or "").strip()
                        lp = str(b.get("last_page") or "").strip()
                        if fp and lp and fp != lp:
                            pages = f"{fp}-{lp}"
                        elif fp:
                            pages = fp
                        elif lp:
                            pages = lp
            except Exception:
                pass
        return CandidateBiblio(
            volume=volume,
            issue=issue,
            pages=pages,
            article_number=article_number,
        )

    def apply_review(
        self,
        *,
        run_id: str,
        updated_ref: ReferenceResult,
        action: str,
        human_reviewed: bool,
        human_note: Optional[str],
        selected_candidate_id: Optional[str],
    ) -> Optional[ReferenceResult]:
        run_row = (
            self.db.execute(
                select(RunRow)
                .where(RunRow.run_id == run_id)
                .options(selectinload(RunRow.references))
            )
            .scalar_one_or_none()
        )
        if run_row is None:
            return None

        target_row: Optional[ReferenceResultRow] = None
        for r in run_row.references:
            if r.ref_id == updated_ref.ref_id:
                target_row = r
                break
        if target_row is None:
            return None

        try:
            # Immutable audit event
            event_row = ReviewEventRow(
                review_event_id=str(uuid.uuid4()),
                ref_id=updated_ref.ref_id,
                selected_candidate_id=selected_candidate_id,
                human_note=human_note,
                action=action,
                created_at=utc_now_iso(),
            )
            self.db.add(event_row)

            # Update reference evaluation fields while preserving raw_text & parsed_json
            target_row.status = updated_ref.status.value
            target_row.resolution_reason = updated_ref.resolution_reason.value
            target_row.match_strength = updated_ref.match_strength.value
            target_row.match_score = updated_ref.match_score
            target_row.flags_json = json.dumps([f.value for f in updated_ref.flags])
            target_row.explanation = updated_ref.explanation
            target_row.field_diffs_json = json.dumps(
                [d.model_dump(mode="json") for d in updated_ref.field_diffs]
            )
            target_row.selected_candidate_id = updated_ref.selected_candidate_id
            target_row.corrected_citations_json = (
                updated_ref.corrected_citations.model_dump_json()
                if updated_ref.corrected_citations is not None
                else None
            )
            target_row.human_reviewed = human_reviewed
            target_row.human_note = human_note

            # Recompute run summary stats
            stats = RunSummaryStats(total=len(run_row.references))
            for ref in run_row.references:
                status_val = ref.status
                if status_val == VerificationStatus.verified_match.value:
                    stats.verified_match += 1
                elif status_val == VerificationStatus.metadata_mismatch.value:
                    stats.metadata_mismatch += 1
                elif status_val == VerificationStatus.incomplete.value:
                    stats.incomplete += 1
                elif status_val == VerificationStatus.unresolved.value:
                    stats.unresolved += 1
                elif status_val == VerificationStatus.conflicting_records.value:
                    stats.conflicting_records += 1

                flags = json.loads(ref.flags_json)
                if (
                    IntegrityFlag.retraction_notice.value in flags
                    or IntegrityFlag.expression_of_concern.value in flags
                ):
                    stats.retraction_alerts += 1

            run_row.stats_json = stats.model_dump_json()
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return updated_ref

    def get_cached_response(self, cache_key: str) -> Optional[str]:
        now_iso = utc_now_iso()
        row = self.db.execute(
            select(ProviderCacheRow).where(ProviderCacheRow.cache_key == cache_key)
        ).scalar_one_or_none()
        if row is None:
            return None
        if row.expires_at <= now_iso:
            return None
        return row.response_json

    def set_cached_response(
        self, *, cache_key: str, provider: str, response_json: str, ttl_hours: int
    ) -> None:
        now = datetime.now(timezone.utc).replace(microsecond=0)
        expires = now + timedelta(hours=ttl_hours)
        fetched_at = now.isoformat().replace("+00:00", "Z")
        expires_at = expires.isoformat().replace("+00:00", "Z")
        try:
            row = self.db.execute(
                select(ProviderCacheRow).where(ProviderCacheRow.cache_key == cache_key)
            ).scalar_one_or_none()
            if row is None:
                row = ProviderCacheRow(
                    cache_key=cache_key,
                    provider=provider,
                    response_json=response_json,
                    fetched_at=fetched_at,
                    expires_at=expires_at,
                )
                self.db.add(row)
            else:
                row.response_json = response_json
                row.fetched_at = fetched_at
                row.expires_at = expires_at
            self.db.commit()
        except Exception:
            self.db.rollback()

    def _row_to_run_summary(self, row: RunRow) -> RunSummary:
        providers = [ProviderName(p) for p in json.loads(row.providers_used_json)]
        stats = RunSummaryStats.model_validate_json(row.stats_json)
        return RunSummary(
            run_id=row.run_id,
            label=row.label,
            created_at=row.created_at,
            completed_at=row.completed_at,
            input_mode=InputMode(row.input_mode),
            use_llm_extraction=bool(row.use_llm_extraction),
            providers_used=providers,
            processing_time_ms=int(row.processing_time_ms),
            stats=stats,
            run_status=row.run_status,  # type: ignore[arg-type]
        )

    def _row_to_run_detail(self, row: RunRow) -> RunDetail:
        summary = self._row_to_run_summary(row)
        refs = [self._row_to_reference(r) for r in row.references]
        return RunDetail(**summary.model_dump(), references=refs)

    def _row_to_candidate(self, row: CandidateRecordRow) -> CandidateRecord:
        return CandidateRecord(
            candidate_id=row.candidate_id,
            provider=ProviderName(row.provider),
            source_record_id=row.source_record_id,
            title=row.title,
            authors=json.loads(row.authors_json),
            year=row.year,
            venue=row.venue,
            doi=row.doi,
            arxiv_id=row.arxiv_id,
            publication_type=row.publication_type,
            url=row.url,
            match_score=float(row.match_score),
            is_retracted=row.is_retracted,
            update_notice=row.update_notice,
            retrieved_at=row.retrieved_at,
        )

    def _row_to_reference(self, row: ReferenceResultRow) -> ReferenceResult:
        parsed = ParsedCitation.model_validate_json(row.parsed_json)
        flags = [IntegrityFlag(f) for f in json.loads(row.flags_json)]
        diffs = [FieldComparison.model_validate(d) for d in json.loads(row.field_diffs_json)]
        traces = [ProviderTrace.model_validate(t) for t in json.loads(row.provider_traces_json)]
        corrected = (
            FormattedCitations.model_validate_json(row.corrected_citations_json)
            if row.corrected_citations_json
            else None
        )

        candidates = [self._row_to_candidate(c) for c in row.candidates]
        selected: Optional[CandidateRecord] = None
        alternates: list[CandidateRecord] = []
        for cand in candidates:
            if row.selected_candidate_id and cand.candidate_id == row.selected_candidate_id:
                selected = cand
            else:
                alternates.append(cand)

        return ReferenceResult(
            ref_id=row.ref_id,
            index=row.ref_index,
            raw_text=row.raw_text,
            parsed=parsed,
            status=VerificationStatus(row.status),
            resolution_reason=ResolutionReason(row.resolution_reason),
            match_strength=MatchStrength(row.match_strength),
            match_score=row.match_score,
            flags=flags,
            explanation=row.explanation,
            field_diffs=diffs,
            selected_candidate=selected,
            alternate_candidates=alternates,
            corrected_citations=corrected,
            provider_traces=traces,
            human_reviewed=bool(row.human_reviewed),
            human_note=row.human_note,
            selected_candidate_id=row.selected_candidate_id,
        )
