from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import Optional
from app.database import get_db
from app.models.user import User
from app.models.training import TrainingRecord, ActionType
from app.schemas.training import TrainingRecordCreate, TrainingRecordResponse, TrainingStats
from app.utils.security import get_current_user

router = APIRouter()


@router.post("/records", response_model=TrainingRecordResponse)
async def create_training_record(
    record_data: TrainingRecordCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    record = TrainingRecord(
        user_id=current_user.id,
        **record_data.model_dump(),
    )
    db.add(record)
    await db.flush()
    await db.refresh(record)
    return record


@router.get("/records", response_model=list[TrainingRecordResponse])
async def list_training_records(
    action_type: Optional[ActionType] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(TrainingRecord).where(TrainingRecord.user_id == current_user.id)
    if action_type:
        query = query.where(TrainingRecord.action_type == action_type)
    query = query.order_by(TrainingRecord.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    return result.scalars().all()


@router.get("/records/{record_id}", response_model=TrainingRecordResponse)
async def get_training_record(
    record_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(TrainingRecord).where(
            TrainingRecord.id == record_id,
            TrainingRecord.user_id == current_user.id,
        )
    )
    record = result.scalar_one_or_none()
    if not record:
        raise HTTPException(status_code=404, detail="训练记录不存在")
    return record


@router.get("/stats", response_model=TrainingStats)
async def get_training_stats(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    base_query = select(TrainingRecord).where(TrainingRecord.user_id == current_user.id)
    result = await db.execute(base_query)
    records = result.scalars().all()

    total_sessions = len(records)
    total_duration = sum(r.duration for r in records)
    avg_score = sum(r.overall_score for r in records) / total_sessions if total_sessions else 0

    action_dist = {}
    for r in records:
        key = r.action_type.value
        action_dist[key] = action_dist.get(key, 0) + 1

    score_trend = [
        {"date": r.created_at.strftime("%Y-%m-%d"), "score": r.overall_score}
        for r in sorted(records, key=lambda x: x.created_at)[-30:]
    ]

    return TrainingStats(
        total_sessions=total_sessions,
        total_duration=total_duration,
        avg_score=round(avg_score, 1),
        action_distribution=action_dist,
        score_trend=score_trend,
    )


@router.post("/upload-video")
async def upload_training_video(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
):
    if not file.content_type.startswith("video/"):
        raise HTTPException(status_code=400, detail="请上传视频文件")

    import os
    from app.config import get_settings
    settings = get_settings()
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

    filename = f"{current_user.id}_{file.filename}"
    filepath = os.path.join(settings.UPLOAD_DIR, filename)
    content = await file.read()
    with open(filepath, "wb") as f:
        f.write(content)

    return {"url": f"/uploads/{filename}", "filename": filename}
