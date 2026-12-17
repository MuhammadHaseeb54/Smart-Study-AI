from __future__ import annotations

import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.permissions import require_admin
from app.models.ai_tutor import (
    AiFeedbackType,
    AiMessage,
    AiMessageFeedback,
    DocumentProcessingStatus,
)
from app.models.user import User
from app.schemas.ai_tutor import (
    AdminAiFeedbackItemResponse,
    AdminKbResourceDetailResponse,
    AdminKbResourceItemResponse,
    AdminKbStatisticsResponse,
    AdminKbToggleRequest,
    AdminKbTriggerResponse,
)
from app.services.ingestion_service import (
    DocumentIngestionService,
    run_ingestion_job_in_background,
)

router = APIRouter(
    prefix="/admin/ai-knowledge-base",
    tags=["Admin AI Knowledge Base"],
)


@router.get("/statistics", response_model=AdminKbStatisticsResponse)
def get_kb_statistics(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminKbStatisticsResponse:
    return DocumentIngestionService(db).get_kb_statistics()


@router.get("/resources", response_model=list[AdminKbResourceItemResponse])
def list_kb_resources(
    processing_status: DocumentProcessingStatus | None = Query(default=None),
    include_unpublished: bool = Query(default=False),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[AdminKbResourceItemResponse]:
    return DocumentIngestionService(db).list_kb_resources(
        status_filter=processing_status,
        include_unpublished=include_unpublished,
    )


@router.get("/resources/{resource_id}", response_model=AdminKbResourceDetailResponse)
def get_kb_resource_detail(
    resource_id: uuid.UUID,
    resource_type: str | None = Query(default=None),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminKbResourceDetailResponse:
    return DocumentIngestionService(db).get_kb_resource_detail(
        resource_id, resource_type=resource_type
    )


@router.post(
    "/resources/{resource_id}/index",
    response_model=AdminKbTriggerResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def index_kb_resource(
    resource_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    resource_type: str | None = Query(default=None),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminKbTriggerResponse:
    resp, job_id = DocumentIngestionService(db).enqueue_indexing_job(
        resource_id=resource_id,
        actor=current_user,
        resource_type=resource_type,
    )
    background_tasks.add_task(run_ingestion_job_in_background, db.get_bind(), job_id)
    return resp


@router.post(
    "/resources/{resource_id}/retry",
    response_model=AdminKbTriggerResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def retry_kb_resource(
    resource_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    resource_type: str | None = Query(default=None),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminKbTriggerResponse:
    resp, job_id = DocumentIngestionService(db).enqueue_indexing_job(
        resource_id=resource_id,
        actor=current_user,
        resource_type=resource_type,
        is_retry=True,
    )
    background_tasks.add_task(run_ingestion_job_in_background, db.get_bind(), job_id)
    return resp


@router.post(
    "/resources/{resource_id}/reprocess",
    response_model=AdminKbTriggerResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def reprocess_kb_resource(
    resource_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    resource_type: str | None = Query(default=None),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminKbTriggerResponse:
    resp, job_id = DocumentIngestionService(db).enqueue_indexing_job(
        resource_id=resource_id,
        actor=current_user,
        resource_type=resource_type,
        force_reprocess=True,
    )
    background_tasks.add_task(run_ingestion_job_in_background, db.get_bind(), job_id)
    return resp


@router.patch(
    "/resources/{resource_id}/toggle",
    response_model=AdminKbResourceDetailResponse,
)
def toggle_kb_resource(
    resource_id: uuid.UUID,
    payload: AdminKbToggleRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminKbResourceDetailResponse:
    return DocumentIngestionService(db).toggle_resource_ai_access(
        resource_id,
        ai_enabled=payload.ai_enabled,
        resource_type=payload.resource_type,
    )


@router.get("/feedback", response_model=list[AdminAiFeedbackItemResponse])
def list_ai_feedback(
    feedback_type: AiFeedbackType | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[AdminAiFeedbackItemResponse]:
    stmt = (
        select(AiMessageFeedback)
        .options(joinedload(AiMessageFeedback.message))
        .order_by(AiMessageFeedback.created_at.desc())
        .limit(limit)
    )
    if feedback_type is not None:
        stmt = stmt.where(AiMessageFeedback.feedback_type == feedback_type)
    rows = list(db.scalars(stmt).unique().all())
    results: list[AdminAiFeedbackItemResponse] = []
    for row in rows:
        msg: AiMessage | None = row.message
        if msg is None:
            continue
        results.append(
            AdminAiFeedbackItemResponse(
                id=row.id,
                message_id=row.message_id,
                conversation_id=msg.conversation_id,
                feedback_type=row.feedback_type,
                optional_comment=row.optional_comment,
                response_language=msg.response_language,
                tutor_mode=msg.tutor_mode,
                grounding_status=msg.grounding_status,
                assistant_preview=msg.content[:220],
                created_at=row.created_at,
            )
        )
    return results
