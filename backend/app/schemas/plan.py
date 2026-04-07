from pydantic import BaseModel
from typing import Optional
from datetime import date, datetime
from app.models.training import ActionType


class PlanItemCreate(BaseModel):
    day_of_week: int
    action_type: ActionType
    target_sets: int = 3
    target_reps: int = 12
    target_duration: int = 0
    rest_seconds: int = 60
    notes: Optional[str] = ""


class PlanItemResponse(BaseModel):
    id: int
    day_of_week: int
    action_type: ActionType
    target_sets: int
    target_reps: int
    target_duration: int
    rest_seconds: int
    is_completed: bool
    notes: str

    model_config = {"from_attributes": True}


class PlanCreate(BaseModel):
    name: str
    description: Optional[str] = ""
    start_date: date
    end_date: date
    items: list[PlanItemCreate] = []


class PlanResponse(BaseModel):
    id: int
    user_id: int
    name: str
    description: str
    start_date: date
    end_date: date
    is_active: bool
    created_at: datetime
    items: list[PlanItemResponse] = []

    model_config = {"from_attributes": True}
