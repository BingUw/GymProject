from datetime import datetime, date
from sqlalchemy import String, Integer, DateTime, Date, ForeignKey, Boolean, Text, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base
from app.models.training import ActionType


class TrainingPlan(Base):
    __tablename__ = "training_plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), index=True)
    name: Mapped[str] = mapped_column(String(100))
    description: Mapped[str] = mapped_column(Text, default="")
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="training_plans")
    items = relationship("PlanItem", back_populates="plan", cascade="all, delete-orphan")


class PlanItem(Base):
    __tablename__ = "plan_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    plan_id: Mapped[int] = mapped_column(Integer, ForeignKey("training_plans.id"), index=True)
    day_of_week: Mapped[int] = mapped_column(Integer, comment="星期几 1-7")
    action_type: Mapped[ActionType] = mapped_column(SAEnum(ActionType))
    target_sets: Mapped[int] = mapped_column(Integer, default=3, comment="目标组数")
    target_reps: Mapped[int] = mapped_column(Integer, default=12, comment="每组目标次数")
    target_duration: Mapped[int] = mapped_column(Integer, default=0, comment="目标时长(秒),用于平板支撑")
    rest_seconds: Mapped[int] = mapped_column(Integer, default=60, comment="组间休息时间")
    is_completed: Mapped[bool] = mapped_column(Boolean, default=False)
    notes: Mapped[str] = mapped_column(Text, default="")

    plan = relationship("TrainingPlan", back_populates="items")
