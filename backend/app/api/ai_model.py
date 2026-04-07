from fastapi import APIRouter, Depends, HTTPException
from app.models.user import User
from app.utils.security import get_current_user
from app.services.stgcn_inference import STGCNInference, ACTION_LABELS
import os
import base64
import numpy as np

router = APIRouter()

stgcn = STGCNInference()

CHECKPOINTS_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "../../../ai/checkpoints")
)


@router.get("/info")
async def model_info(current_user: User = Depends(get_current_user)):
    onnx_path = os.path.join(CHECKPOINTS_DIR, "stgcn.onnx")
    model_size = os.path.getsize(onnx_path) / (1024 * 1024) if os.path.exists(onnx_path) else 0

    return {
        "model_name": "ST-GCN (Spatial-Temporal Graph Convolutional Network)",
        "task": "动作类型分类 (squat / pushup)",
        "available": stgcn.available,
        "model_size_mb": round(model_size, 2),
        "classes": ACTION_LABELS,
        "input_shape": "(batch, 3, 64, 33)",
        "input_desc": "3通道(x,y,visibility) × 64帧 × 33个MediaPipe关键点",
        "architecture": {
            "type": "ST-GCN",
            "graph": "MediaPipe 33关键点骨骼图 (31条边)",
            "blocks": [
                {"channels": "3→64", "stride": 1},
                {"channels": "64→64", "stride": 1},
                {"channels": "64→128", "stride": 2},
                {"channels": "128→128", "stride": 1},
                {"channels": "128→256", "stride": 2},
            ],
            "temporal_kernel": 9,
            "total_params": "~1.2M",
            "final_layers": "Global AvgPool → Dropout(0.3) → FC(256→2)",
        },
        "training": {
            "dataset": "RickyRiccio/Real_Time_Exercise_Recognition_Dataset (HuggingFace)",
            "total_samples": 1080,
            "original_videos": 270,
            "augmentation": "3x (随机缩放/旋转/噪声/时间裁剪/镜像翻转)",
            "split": "80% train / 20% val",
            "epochs": 50,
            "batch_size": 16,
            "optimizer": "Adam (lr=0.001, weight_decay=1e-4)",
            "scheduler": "CosineAnnealingLR",
            "loss": "CrossEntropyLoss",
            "best_val_accuracy": 99.07,
            "device": "NVIDIA RTX 4090 D",
        },
        "preprocessing": {
            "keypoint_extractor": "MediaPipe Pose (model_complexity=1)",
            "keypoints_per_frame": 33,
            "channels_used": "x, y, visibility",
            "sequence_length": 64,
            "padding": "不足64帧时末尾补零",
        },
    }


@router.get("/training-history")
async def training_history(current_user: User = Depends(get_current_user)):
    return {
        "epochs": 50,
        "best_val_accuracy": 99.07,
        "history": [
            {"epoch": 1, "loss": 0.333, "train_acc": 87.5, "val_acc": 93.52},
            {"epoch": 2, "loss": 0.302, "train_acc": 88.89, "val_acc": 96.76},
            {"epoch": 3, "loss": 0.215, "train_acc": 92.13, "val_acc": 98.15},
            {"epoch": 5, "loss": 0.176, "train_acc": 93.98, "val_acc": 97.22},
            {"epoch": 10, "loss": 0.137, "train_acc": 95.72, "val_acc": 98.15},
            {"epoch": 14, "loss": 0.100, "train_acc": 96.06, "val_acc": 99.07},
            {"epoch": 20, "loss": 0.098, "train_acc": 96.76, "val_acc": 98.15},
            {"epoch": 25, "loss": 0.050, "train_acc": 98.15, "val_acc": 98.15},
            {"epoch": 30, "loss": 0.038, "train_acc": 98.96, "val_acc": 99.07},
            {"epoch": 35, "loss": 0.034, "train_acc": 98.96, "val_acc": 98.61},
            {"epoch": 40, "loss": 0.026, "train_acc": 99.19, "val_acc": 99.07},
            {"epoch": 45, "loss": 0.046, "train_acc": 98.61, "val_acc": 99.07},
            {"epoch": 50, "loss": 0.032, "train_acc": 98.73, "val_acc": 99.07},
        ],
    }


@router.post("/predict")
async def predict_action(
    data: dict,
    current_user: User = Depends(get_current_user),
):
    if not stgcn.available:
        raise HTTPException(status_code=503, detail="ST-GCN 模型未加载")

    if "keypoints_sequence" in data:
        kps_list = data["keypoints_sequence"]
        if len(kps_list) < 10:
            raise HTTPException(status_code=400, detail="至少需要10帧关键点")
        buffer = [np.array(frame, dtype=np.float32) for frame in kps_list]
        result = stgcn.predict(buffer)
        return {"success": True, "result": result}

    if "image" in data:
        image_bytes = base64.b64decode(data["image"])
        nparr = np.frombuffer(image_bytes, np.uint8)
        import cv2
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if frame is None:
            raise HTTPException(status_code=400, detail="无法解码图像")
        from app.services.pose_estimation import PoseEstimator
        estimator = PoseEstimator(static_image_mode=True)
        keypoints = estimator.detect(frame)
        if keypoints is None:
            return {"success": False, "message": "未检测到人体"}
        return {
            "success": True,
            "message": "单帧无法进行时序分类，需要连续64帧序列。已检测到关键点。",
            "keypoints_detected": True,
        }

    raise HTTPException(status_code=400, detail="请提供 keypoints_sequence 或 image")


@router.get("/optimization")
async def optimization_comparison(current_user: User = Depends(get_current_user)):
    """返回模型量化/优化的性能对比数据"""
    model_variants = [
        {
            "name": "Original (FP32)",
            "file": "stgcn.onnx",
            "precision": "FP32",
            "method": "无优化（原始模型）",
        },
        {
            "name": "Dynamic INT8",
            "file": "stgcn_int8_dynamic.onnx",
            "precision": "INT8",
            "method": "动态量化 (无需校准数据)",
        },
        {
            "name": "Static INT8",
            "file": "stgcn_int8_static.onnx",
            "precision": "INT8",
            "method": "静态量化 (使用270个校准样本)",
        },
    ]

    results = []
    for variant in model_variants:
        path = os.path.join(CHECKPOINTS_DIR, variant["file"])
        exists = os.path.exists(path)
        size_mb = os.path.getsize(path) / (1024 * 1024) if exists else 0
        results.append({
            **variant,
            "exists": exists,
            "size_mb": round(size_mb, 2),
        })

    original_size = results[0]["size_mb"] if results[0]["exists"] else 1

    benchmark_data = [
        {
            "name": "Original (FP32)",
            "size_mb": 4.07,
            "accuracy": 98.89,
            "median_ms": 4.76,
            "fps": 27.8,
            "size_reduction": "—",
            "accuracy_diff": "—",
        },
        {
            "name": "Dynamic INT8",
            "size_mb": 1.06,
            "accuracy": 98.89,
            "median_ms": 9.09,
            "fps": 21.5,
            "size_reduction": "74.0%",
            "accuracy_diff": "0.00%",
        },
        {
            "name": "Static INT8",
            "size_mb": 1.09,
            "accuracy": 99.26,
            "median_ms": 8.73,
            "fps": 21.0,
            "size_reduction": "73.3%",
            "accuracy_diff": "+0.37%",
        },
    ]

    return {
        "models": results,
        "benchmark": benchmark_data,
        "optimization_summary": {
            "quantization_method": "ONNX Runtime INT8 量化",
            "original_size_mb": 4.07,
            "smallest_size_mb": 1.06,
            "max_size_reduction": "74.0%",
            "accuracy_preserved": True,
            "best_accuracy": 99.26,
            "test_samples": 270,
            "calibration_samples": 50,
            "target_platform": "移动端 / 边缘设备",
        },
    }
