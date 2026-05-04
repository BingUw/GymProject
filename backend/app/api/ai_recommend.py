"""AI 智能健身计划推荐 — 调用 DeepSeek LLM (OpenAI 兼容接口)
未配置 KEY 时自动回退到本地启发式规则，保证接口在任何部署环境下都可用。
"""
import json
from datetime import date, timedelta
from typing import Optional, List

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.config import get_settings
from app.models.user import User
from app.models.training import TrainingRecord
from app.utils.security import get_current_user

router = APIRouter()
settings = get_settings()


class RecommendRequest(BaseModel):
    goal: str = Field(default="塑形", description="训练目标: 增肌/减脂/塑形/康复/体能")
    weeks: int = Field(default=4, ge=1, le=24, description="计划周期(周)")
    days_per_week: int = Field(default=3, ge=1, le=7, description="每周训练天数")
    focus_areas: Optional[List[str]] = Field(default=None, description="重点部位: 腿/胸/核心/全身")
    extra_requirements: Optional[str] = Field(default=None, description="额外说明")


class PlanItemOut(BaseModel):
    day_of_week: int
    action_type: str
    target_sets: int
    target_reps: int
    target_duration: int = 0
    rest_seconds: int = 60
    notes: str = ""


class RecommendResponse(BaseModel):
    name: str
    description: str
    start_date: str
    end_date: str
    items: List[PlanItemOut]
    weekly_overview: List[str]
    progression: str
    cautions: List[str]
    source: str  # "deepseek" or "fallback"


SYSTEM_PROMPT = """你是一位资深运动康复+健身教练，精通运动生物力学，会根据用户身体数据和最近训练表现，制定科学、安全、可执行的健身计划。

【可用动作池（仅这4个，不要使用其他动作）】
- squat (深蹲)：练腿/臀/核心，按次数
- pushup (俯卧撑)：练胸/三头/肩，按次数
- plank (平板支撑)：练核心，按时长(秒)
- lunge (弓步蹲)：练腿/臀/平衡，按次数

【必须严格输出 JSON】结构如下：
{
  "name": "计划名称(简短)",
  "description": "1-2句计划目标说明",
  "weekly_overview": ["第1周描述", "第2周描述", ...],
  "progression": "渐进负荷策略(1-2句)",
  "cautions": ["注意事项1", "注意事项2", ...],
  "items": [
    {
      "day_of_week": 1-7的整数,
      "action_type": "squat|pushup|plank|lunge",
      "target_sets": 组数(1-10),
      "target_reps": 每组次数(1-100,plank填0),
      "target_duration": plank时长秒数(其他动作填0),
      "rest_seconds": 组间休息秒数(15-180),
      "notes": "动作要点1句话"
    }
  ]
}

【约束】
1. items 数量 = days_per_week，每个 day_of_week 唯一
2. 新手每组次数减少、休息加长；高阶则相反
3. 减脂目标 → 增加复合动作组数；增肌 → 适当增加每组次数；康复 → 减量并强化核心
4. 必须返回严格合法的 JSON，不要任何 markdown 代码块标记
"""


def _build_user_prompt(user: User, stats: dict, req: RecommendRequest) -> str:
    bmi = None
    if user.height and user.weight:
        bmi = round(user.weight / ((user.height / 100) ** 2), 1)
    profile = {
        "昵称": user.nickname or user.username,
        "等级": user.level.value if user.level else "beginner",
        "身高cm": user.height,
        "体重kg": user.weight,
        "年龄": user.age,
        "BMI": bmi,
    }
    payload = {
        "用户画像": profile,
        "近30天训练统计": stats,
        "本次需求": {
            "训练目标": req.goal,
            "周期(周)": req.weeks,
            "每周天数": req.days_per_week,
            "重点部位": req.focus_areas or [],
            "额外说明": req.extra_requirements or "",
        },
    }
    return (
        "请根据以下信息制定个性化健身计划，严格输出 JSON：\n\n"
        + json.dumps(payload, ensure_ascii=False, indent=2)
    )


async def _gather_user_stats(db: AsyncSession, user_id: int) -> dict:
    cutoff = date.today() - timedelta(days=30)
    result = await db.execute(
        select(TrainingRecord)
        .where(TrainingRecord.user_id == user_id)
        .where(TrainingRecord.created_at >= cutoff)
    )
    records = result.scalars().all()
    if not records:
        return {"训练次数": 0, "说明": "近30天暂无训练记录，按新手默认推荐"}

    total_seconds = sum(r.duration for r in records)
    avg_score = sum(r.overall_score for r in records) / len(records)
    action_dist: dict[str, int] = {}
    score_by_action: dict[str, list[float]] = {}
    for r in records:
        k = r.action_type.value
        action_dist[k] = action_dist.get(k, 0) + 1
        score_by_action.setdefault(k, []).append(r.overall_score)
    weakness = sorted(
        [(k, sum(v) / len(v)) for k, v in score_by_action.items()],
        key=lambda x: x[1],
    )[:2]

    return {
        "训练次数": len(records),
        "总时长秒": total_seconds,
        "平均评分": round(avg_score, 1),
        "动作分布": action_dist,
        "薄弱动作": [{"动作": k, "平均评分": round(s, 1)} for k, s in weakness],
    }


def _fallback_plan(user: User, req: RecommendRequest) -> dict:
    """无 LLM 时的本地启发式回退方案"""
    level = user.level.value if user.level else "beginner"
    base_reps = {"beginner": 10, "intermediate": 15, "advanced": 20}.get(level, 12)
    base_sets = {"beginner": 3, "intermediate": 4, "advanced": 5}.get(level, 3)
    plank_sec = {"beginner": 30, "intermediate": 60, "advanced": 90}.get(level, 30)

    rotation = ["squat", "pushup", "lunge", "plank"]
    items = []
    for i in range(req.days_per_week):
        action = rotation[i % len(rotation)]
        is_plank = action == "plank"
        items.append({
            "day_of_week": i + 1,
            "action_type": action,
            "target_sets": base_sets,
            "target_reps": 0 if is_plank else base_reps,
            "target_duration": plank_sec if is_plank else 0,
            "rest_seconds": 60 if level == "beginner" else 45,
            "notes": "保持动作标准，宁慢勿快",
        })

    return {
        "name": f"{req.goal} · {req.weeks}周计划",
        "description": f"基于你的{level}等级和{req.goal}目标自动生成的{req.weeks}周{req.days_per_week}练计划",
        "weekly_overview": [f"第{w + 1}周：动作熟练度优先，组数稳定" for w in range(req.weeks)],
        "progression": "每完成1周可将每组次数+1或休息时间-5秒",
        "cautions": [
            "训练前充分热身5-10分钟",
            "动作疼痛立即停止",
            "保证每天7小时睡眠以利恢复",
        ],
        "items": items,
    }


def _call_deepseek(user: User, stats: dict, req: RecommendRequest) -> dict:
    """调 DeepSeek LLM；任何异常向上抛出由调用方决定回退"""
    from openai import OpenAI
    client = OpenAI(
        api_key=settings.DEEPSEEK_API_KEY,
        base_url=settings.DEEPSEEK_BASE_URL,
        timeout=60.0,
    )
    resp = client.chat.completions.create(
        model=settings.DEEPSEEK_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": _build_user_prompt(user, stats, req)},
        ],
        response_format={"type": "json_object"},
        temperature=0.7,
        max_tokens=2000,
    )
    content = resp.choices[0].message.content
    return json.loads(content)


@router.post("/recommend-plan", response_model=RecommendResponse)
async def recommend_plan(
    req: RecommendRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stats = await _gather_user_stats(db, current_user.id)

    plan_dict = None
    source = "fallback"
    if settings.DEEPSEEK_API_KEY:
        try:
            plan_dict = _call_deepseek(current_user, stats, req)
            source = "deepseek"
        except Exception as e:
            print(f"[ai_recommend] DeepSeek 调用失败，回退到本地规则: {e}")

    if plan_dict is None:
        plan_dict = _fallback_plan(current_user, req)

    items_raw = plan_dict.get("items") or []
    items: list[PlanItemOut] = []
    valid_actions = {"squat", "pushup", "plank", "lunge"}
    for it in items_raw[: req.days_per_week]:
        action = it.get("action_type", "squat")
        if action not in valid_actions:
            action = "squat"
        items.append(PlanItemOut(
            day_of_week=int(it.get("day_of_week", 1)),
            action_type=action,
            target_sets=int(it.get("target_sets", 3)),
            target_reps=int(it.get("target_reps", 12)),
            target_duration=int(it.get("target_duration", 0)),
            rest_seconds=int(it.get("rest_seconds", 60)),
            notes=str(it.get("notes", "")),
        ))

    today = date.today()
    return RecommendResponse(
        name=str(plan_dict.get("name", f"AI {req.goal}计划")),
        description=str(plan_dict.get("description", "")),
        start_date=today.isoformat(),
        end_date=(today + timedelta(weeks=req.weeks)).isoformat(),
        items=items,
        weekly_overview=list(plan_dict.get("weekly_overview", [])),
        progression=str(plan_dict.get("progression", "")),
        cautions=list(plan_dict.get("cautions", [])),
        source=source,
    )


@router.get("/recommend-status")
async def recommend_status(current_user: User = Depends(get_current_user)):
    """前端用来判断 LLM 是否可用，便于显示 badge"""
    return {
        "llm_enabled": bool(settings.DEEPSEEK_API_KEY),
        "model": settings.DEEPSEEK_MODEL if settings.DEEPSEEK_API_KEY else None,
        "fallback_available": True,
    }
