from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.database import get_db
from app.models.user import User
from app.models.plan import TrainingPlan, PlanItem
from app.schemas.plan import PlanCreate, PlanResponse, PlanItemCreate
from app.utils.security import get_current_user

router = APIRouter()


@router.post("/", response_model=PlanResponse)
async def create_plan(
    plan_data: PlanCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    plan = TrainingPlan(
        user_id=current_user.id,
        name=plan_data.name,
        description=plan_data.description,
        start_date=plan_data.start_date,
        end_date=plan_data.end_date,
    )
    db.add(plan)
    await db.flush()

    for item_data in plan_data.items:
        item = PlanItem(plan_id=plan.id, **item_data.model_dump())
        db.add(item)

    await db.flush()
    result = await db.execute(
        select(TrainingPlan)
        .options(selectinload(TrainingPlan.items))
        .where(TrainingPlan.id == plan.id)
    )
    return result.scalar_one()


@router.get("/", response_model=list[PlanResponse])
async def list_plans(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(TrainingPlan)
        .options(selectinload(TrainingPlan.items))
        .where(TrainingPlan.user_id == current_user.id)
        .order_by(TrainingPlan.created_at.desc())
    )
    return result.scalars().all()


@router.get("/{plan_id}", response_model=PlanResponse)
async def get_plan(
    plan_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(TrainingPlan)
        .options(selectinload(TrainingPlan.items))
        .where(TrainingPlan.id == plan_id, TrainingPlan.user_id == current_user.id)
    )
    plan = result.scalar_one_or_none()
    if not plan:
        raise HTTPException(status_code=404, detail="训练计划不存在")
    return plan


@router.delete("/{plan_id}")
async def delete_plan(
    plan_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(TrainingPlan).where(
            TrainingPlan.id == plan_id, TrainingPlan.user_id == current_user.id
        )
    )
    plan = result.scalar_one_or_none()
    if not plan:
        raise HTTPException(status_code=404, detail="训练计划不存在")
    await db.delete(plan)
    return {"message": "删除成功"}


@router.patch("/{plan_id}/items/{item_id}/complete")
async def complete_plan_item(
    plan_id: int,
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(PlanItem)
        .join(TrainingPlan)
        .where(
            PlanItem.id == item_id,
            PlanItem.plan_id == plan_id,
            TrainingPlan.user_id == current_user.id,
        )
    )
    item = result.scalar_one_or_none()
    if not item:
        raise HTTPException(status_code=404, detail="计划项不存在")
    item.is_completed = True
    return {"message": "已完成"}
