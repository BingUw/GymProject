from datetime import datetime
from sqlalchemy import String, Integer, DateTime, Float, ForeignKey, JSON, Text, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base
import enum


class ActionType(str, enum.Enum):
    SQUAT = "squat"
    PUSHUP = "pushup"
    PLANK = "plank"
    LUNGE = "lunge"


class SceneType(str, enum.Enum):
    GYM = "gym"
    HOME = "home"
    OUTDOOR = "outdoor"


class TrainingRecord(Base):
    __tablename__ = "training_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), index=True)
    action_type: Mapped[ActionType] = mapped_column(SAEnum(ActionType))
    scene: Mapped[SceneType] = mapped_column(SAEnum(SceneType), default=SceneType.HOME)
    video_url: Mapped[str] = mapped_column(String(500), default="")
    duration: Mapped[int] = mapped_column(Integer, default=0, comment="训练时长(秒)")
    rep_count: Mapped[int] = mapped_column(Integer, default=0, comment="动作次数")
    overall_score: Mapped[float] = mapped_column(Float, default=0.0, comment="总评分 0-100")
    feedback_summary: Mapped[str] = mapped_column(Text, default="")
    detail_scores: Mapped[dict] = mapped_column(JSON, default=dict, comment="各维度评分详情")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="training_records")
    frames = relationship("TrainingFrame", back_populates="training_record", cascade="all, delete-orphan")


class TrainingFrame(Base):
    """每帧的姿态关键点和分析数据"""
    __tablename__ = "training_frames"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    record_id: Mapped[int] = mapped_column(Integer, ForeignKey("training_records.id"), index=True)
    frame_index: Mapped[int] = mapped_column(Integer, comment="帧序号")
    timestamp_ms: Mapped[int] = mapped_column(Integer, comment="帧时间戳(ms)")
    keypoints: Mapped[dict] = mapped_column(JSON, comment="33个关键点坐标")
    angles: Mapped[dict] = mapped_column(JSON, comment="关节角度数据")
    score: Mapped[float] = mapped_column(Float, default=0.0, comment="该帧评分")
    issues: Mapped[dict] = mapped_column(JSON, default=list, comment="检测到的问题列表")

    training_record = relationship("TrainingRecord", back_populates="frames")
