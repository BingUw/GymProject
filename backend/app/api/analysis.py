from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.user import User
from app.schemas.training import FrameAnalysisResult
from app.utils.security import get_current_user
from app.services.pose_estimation import PoseEstimator
from app.services.rule_engine import RuleEngine
from app.services.feedback import FeedbackGenerator
from app.services.stgcn_inference import STGCNInference, SessionBuffer
import base64
import numpy as np

router = APIRouter()

pose_estimator = PoseEstimator()
rule_engine = RuleEngine()
feedback_gen = FeedbackGenerator()
stgcn = STGCNInference()

STGCN_ACTIONS = {"squat", "pushup"}


@router.post("/analyze-frame")
async def analyze_single_frame(
    frame_data: dict,
    current_user: User = Depends(get_current_user),
):
    """分析单帧图像，返回姿态评估结果"""
    action_type = frame_data.get("action_type", "squat")
    image_b64 = frame_data.get("image")
    if not image_b64:
        raise HTTPException(status_code=400, detail="缺少图像数据")

    image_bytes = base64.b64decode(image_b64)
    nparr = np.frombuffer(image_bytes, np.uint8)

    import cv2
    frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if frame is None:
        raise HTTPException(status_code=400, detail="无法解码图像")

    keypoints = pose_estimator.detect(frame)
    if keypoints is None:
        return {"detected": False, "message": "未检测到人体"}

    if action_type == "auto":
        action_type = "squat"

    angles = pose_estimator.calculate_angles(keypoints)
    evaluation = rule_engine.evaluate(action_type, keypoints, angles)
    feedback = feedback_gen.generate(action_type, evaluation)

    return {
        "detected": True,
        "keypoints": keypoints.tolist() if hasattr(keypoints, 'tolist') else keypoints,
        "angles": angles,
        "score": evaluation["score"],
        "issues": evaluation["issues"],
        "suggestions": feedback["suggestions"],
        "voice_prompt": feedback["voice_prompt"],
    }


@router.websocket("/ws/realtime")
async def realtime_analysis(websocket: WebSocket):
    """WebSocket 实时体态分析（支持 ST-GCN 自动识别 squat/pushup）"""
    await websocket.accept()

    try:
        init_msg = await websocket.receive_json()
        action_type = init_msg.get("action_type", "squat")
        use_model = init_msg.get("use_model", "rule")
        use_stgcn = use_model == "stgcn" or action_type == "auto"
        session_buf = SessionBuffer() if use_stgcn and stgcn.available else None
        recognized_action = action_type if action_type != "auto" else None

        await websocket.send_json({
            "type": "ready",
            "message": "实时分析已就绪",
            "stgcn_enabled": session_buf is not None,
            "model": "stgcn" if session_buf else "rule",
        })

        frame_count = 0
        while True:
            data = await websocket.receive_bytes()
            nparr = np.frombuffer(data, np.uint8)

            import cv2
            frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            if frame is None:
                continue

            keypoints = pose_estimator.detect(frame)
            if keypoints is None:
                await websocket.send_json({
                    "type": "no_detection",
                    "frame": frame_count,
                })
                frame_count += 1
                continue

            if session_buf is not None:
                should_infer = session_buf.add_frame(keypoints)
                if should_infer:
                    result = stgcn.predict(session_buf.get_sequence())
                    if result and result["confidence"] > 0.6:
                        recognized_action = result["action"]
                        session_buf.last_result = result

            current_action = recognized_action or "squat"
            angles = pose_estimator.calculate_angles(keypoints)
            evaluation = rule_engine.evaluate(current_action, keypoints, angles)
            feedback = feedback_gen.generate(current_action, evaluation)

            response = {
                "type": "analysis",
                "frame": frame_count,
                "keypoints": keypoints.tolist() if hasattr(keypoints, 'tolist') else keypoints,
                "angles": angles,
                "score": evaluation["score"],
                "issues": evaluation["issues"],
                "suggestions": feedback["suggestions"],
                "voice_prompt": feedback["voice_prompt"],
                "action_type": current_action,
            }
            if session_buf and session_buf.last_result:
                response["recognized_action"] = session_buf.last_result

            await websocket.send_json(response)
            frame_count += 1

    except WebSocketDisconnect:
        pass
    except Exception as e:
        await websocket.close(code=1011, reason=str(e))
