from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from app.models.training import ActionType, SceneType


class TrainingRecordCreate(BaseModel):
    action_type: ActionType
    scene: SceneType = SceneType.HOME
    video_url: Optional[str] = ""
    duration: int = 0
    rep_count: int = 0
    overall_score: float = 0.0
    feedback_summary: str = ""
    detail_scores: dict = {}


class TrainingRecordResponse(BaseModel):
    id: int
    user_id: int
    action_type: ActionType
    scene: SceneType
    video_url: str
    duration: int
    rep_count: int
    overall_score: float
    feedback_summary: str
    detail_scores: dict
    created_at: datetime

    model_config = {"from_attributes": True}


class TrainingStats(BaseModel):
    total_sessions: int
    total_duration: int
    avg_score: float
    action_distribution: dict
    score_trend: list


class FrameAnalysisResult(BaseModel):
    frame_index: int
    keypoints: dict
    angles: dict
    score: float
    issues: list[str]
    suggestions: list[str]
