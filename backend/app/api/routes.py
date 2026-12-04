from __future__ import annotations

import json
from typing import Any, Literal

import httpx
from fastapi import APIRouter, Depends, Query, Request, Response
from sqlalchemy.orm import Session

from app.config import BACKEND_ROOT, Settings, get_settings
from app.database import check_db_health, get_db
from app.extraction.segmentation import segment_references
from app.prompts.lab import run_prompt_comparison
from app.reporting.exporters import export_run_csv, export_run_json, export_run_pdf
from app.repository import RunRepository
from app.schemas import (
    DeleteRunResponse,
    HealthResponse,
    ParseRequest,
    ParseResponse,
    PromptComparisonRequest,
    PromptComparisonResponse,
    ProviderHealthItem,
    ProviderName,
    ReferenceResult,
    ReviewRequest,
    RunDetail,
    RunsResponse,
    SamplesResponse,
    VerificationRequest,
)
from app.verification.orchestrator import (
    execute_verification_run,
    parse_references_pipeline,
    reevaluate_reference_with_review,
)

router = APIRouter(prefix="/api", tags=["citeguard"])


class AppApiError(Exception):
    def __init__(
        self,
        *,
        status_code: int,
        code: str,
        message: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details or {}


def get_http_client(request: Request) -> httpx.AsyncClient:
    return request.app.state.http_client


def _validate_raw_text(raw_text: str, settings: Settings, *, max_refs: int) -> None:
    if not raw_text or not raw_text.strip():
        raise AppApiError(
            status_code=422,
            code="INVALID_INPUT",
            message="At least one reference must be provided.",
        )
    if len(raw_text) > settings.max_input_chars:
        raise AppApiError(
            status_code=422,
            code="INPUT_TOO_LARGE",
            message=f"Input exceeds maximum length of {settings.max_input_chars} characters.",
            details={"max_input_chars": settings.max_input_chars, "actual_chars": len(raw_text)},
        )
    entries, _ = segment_references(raw_text)
    if not entries:
        raise AppApiError(
            status_code=422,
            code="INVALID_INPUT",
            message="At least one reference must be provided.",
        )
    if len(entries) > max_refs:
        raise AppApiError(
            status_code=422,
            code="TOO_MANY_REFERENCES",
            message=f"Input contains {len(entries)} references; maximum allowed is {max_refs}.",
            details={"max_references": max_refs, "actual_references": len(entries)},
        )


@router.get("/health", response_model=HealthResponse)
async def get_health(settings: Settings = Depends(get_settings)) -> HealthResponse:
    db_ok = check_db_health()
    providers = [
        ProviderHealthItem(provider=ProviderName.crossref, enabled=True, configured=True),
        ProviderHealthItem(provider=ProviderName.openalex, enabled=True, configured=True),
        ProviderHealthItem(provider=ProviderName.arxiv, enabled=True, configured=True),
        ProviderHealthItem(
            provider=ProviderName.semantic_scholar,
            enabled=True,
            configured=bool(settings.semantic_scholar_api_key.strip()),
        ),
    ]
    return HealthResponse(
        status="ok" if db_ok else "degraded",
        database="connected" if db_ok else "error",
        llm_available=settings.llm_available,
        providers=providers,
    )


@router.get("/samples", response_model=SamplesResponse)
async def get_samples() -> SamplesResponse:
    sample_path = BACKEND_ROOT / "data" / "sample_sets.json"
    if not sample_path.exists():
        raise AppApiError(
            status_code=500,
            code="SAMPLES_NOT_FOUND",
            message="Sample datasets file is missing from the backend.",
        )
    data = json.loads(sample_path.read_text(encoding="utf-8"))
    return SamplesResponse.model_validate(data)


@router.post("/parse", response_model=ParseResponse)
async def parse_references(
    payload: ParseRequest,
    settings: Settings = Depends(get_settings),
) -> ParseResponse:
    _validate_raw_text(payload.raw_text, settings, max_refs=settings.max_references_per_run)
    parsed, warnings = await parse_references_pipeline(
        raw_text=payload.raw_text,
        input_mode=payload.input_mode,
        use_llm_extraction=payload.use_llm_extraction,
        settings=settings,
    )
    return ParseResponse(
        count=len(parsed),
        parsed_citations=parsed,
        warnings=warnings,
    )


@router.post("/verify", response_model=RunDetail)
async def verify_references(
    payload: VerificationRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    client: httpx.AsyncClient = Depends(get_http_client),
) -> RunDetail:
    _validate_raw_text(payload.raw_text, settings, max_refs=settings.max_references_per_run)
    providers = payload.providers or [ProviderName.crossref, ProviderName.openalex]
    # Deduplicate providers preserving order
    unique_providers = list(dict.fromkeys(providers))
    repo = RunRepository(db)
    return await execute_verification_run(
        label=payload.label,
        raw_text=payload.raw_text,
        input_mode=payload.input_mode,
        use_llm_extraction=payload.use_llm_extraction,
        providers=unique_providers,
        settings=settings,
        client=client,
        repo=repo,
    )


@router.get("/runs", response_model=RunsResponse)
async def list_runs(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> RunsResponse:
    repo = RunRepository(db)
    return repo.list_runs(limit=limit, offset=offset)


@router.get("/runs/{run_id}", response_model=RunDetail)
async def get_run(
    run_id: str,
    db: Session = Depends(get_db),
) -> RunDetail:
    repo = RunRepository(db)
    run = repo.get_run(run_id)
    if run is None:
        raise AppApiError(
            status_code=404,
            code="RUN_NOT_FOUND",
            message=f"Verification run '{run_id}' was not found.",
            details={"run_id": run_id},
        )
    return run


@router.patch("/runs/{run_id}/references/{ref_id}/review", response_model=ReferenceResult)
async def review_reference(
    run_id: str,
    ref_id: str,
    payload: ReviewRequest,
    db: Session = Depends(get_db),
) -> ReferenceResult:
    repo = RunRepository(db)
    found = repo.get_reference_with_candidates_and_biblio(run_id, ref_id)
    if found is None:
        raise AppApiError(
            status_code=404,
            code="REFERENCE_NOT_FOUND",
            message=f"Reference '{ref_id}' in run '{run_id}' was not found.",
            details={"run_id": run_id, "ref_id": ref_id},
        )
    existing_ref, all_candidates, biblio_map = found

    if payload.selected_candidate_id is not None:
        if not any(c.candidate_id == payload.selected_candidate_id for c in all_candidates):
            raise AppApiError(
                status_code=404,
                code="CANDIDATE_NOT_FOUND",
                message=f"Candidate '{payload.selected_candidate_id}' was not found for this reference.",
                details={"candidate_id": payload.selected_candidate_id},
            )

    if not payload.human_reviewed:
        action = "clear_review"
    elif (
        payload.selected_candidate_id is not None
        and payload.selected_candidate_id != existing_ref.selected_candidate_id
    ):
        action = "select_candidate"
    else:
        action = "mark_reviewed"

    updated_ref = reevaluate_reference_with_review(
        existing_ref=existing_ref,
        all_candidates=all_candidates,
        human_reviewed=payload.human_reviewed,
        human_note=payload.human_note,
        selected_candidate_id=(
            payload.selected_candidate_id
            if payload.selected_candidate_id != existing_ref.selected_candidate_id
            else None
        ),
        biblio_by_candidate=biblio_map,
    )
    saved = repo.apply_review(
        run_id=run_id,
        updated_ref=updated_ref,
        action=action,
        human_reviewed=payload.human_reviewed,
        human_note=payload.human_note,
        selected_candidate_id=updated_ref.selected_candidate_id,
    )
    if saved is None:
        raise AppApiError(
            status_code=404,
            code="RUN_NOT_FOUND",
            message=f"Verification run '{run_id}' was not found.",
        )
    return saved


@router.delete("/runs/{run_id}", response_model=DeleteRunResponse)
async def delete_run(
    run_id: str,
    db: Session = Depends(get_db),
) -> DeleteRunResponse:
    repo = RunRepository(db)
    deleted = repo.delete_run(run_id)
    if not deleted:
        raise AppApiError(
            status_code=404,
            code="RUN_NOT_FOUND",
            message=f"Verification run '{run_id}' was not found.",
            details={"run_id": run_id},
        )
    return DeleteRunResponse(deleted=True, run_id=run_id)


@router.get("/runs/{run_id}/export")
async def export_run(
    run_id: str,
    format: Literal["json", "csv", "pdf"] = Query(default="json"),
    db: Session = Depends(get_db),
) -> Response:
    repo = RunRepository(db)
    run = repo.get_run(run_id)
    if run is None:
        raise AppApiError(
            status_code=404,
            code="RUN_NOT_FOUND",
            message=f"Verification run '{run_id}' was not found.",
            details={"run_id": run_id},
        )

    safe_run_id = "".join(ch for ch in run_id if ch.isalnum() or ch in ("-", "_")) or "run"
    if format == "json":
        content = export_run_json(run)
        return Response(
            content=content,
            media_type="application/json",
            headers={"Content-Disposition": f'attachment; filename="citeguard-{safe_run_id}.json"'},
        )
    if format == "csv":
        content = export_run_csv(run)
        return Response(
            content=content,
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="citeguard-{safe_run_id}.csv"'},
        )
    content = export_run_pdf(run)
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="citeguard-{safe_run_id}.pdf"'},
    )


@router.post("/prompts/compare", response_model=PromptComparisonResponse)
async def compare_prompts(
    payload: PromptComparisonRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    client: httpx.AsyncClient = Depends(get_http_client),
) -> PromptComparisonResponse:
    _validate_raw_text(payload.raw_text, settings, max_refs=settings.max_prompt_lab_references)

    if not payload.dry_run and not settings.llm_available:
        raise AppApiError(
            status_code=503,
            code="LLM_UNAVAILABLE",
            message="Live prompt comparison requires GEMINI_API_KEY and GEMINI_MODEL on the backend. Use dry_run=true or configure Gemini.",
        )

    providers = payload.providers or [ProviderName.crossref, ProviderName.openalex]
    unique_providers = list(dict.fromkeys(providers))
    repo = RunRepository(db)
    return await run_prompt_comparison(
        raw_text=payload.raw_text,
        dry_run=payload.dry_run,
        providers=unique_providers,
        settings=settings,
        client=client,
        repo=repo,
    )
