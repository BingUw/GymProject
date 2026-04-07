import os
import numpy as np
import onnxruntime as ort
from collections import deque

ACTION_LABELS = ["squat", "pushup"]

MODEL_PATH = os.environ.get(
    "STGCN_MODEL_PATH",
    os.path.join(os.path.dirname(__file__), "../../../ai/checkpoints/stgcn.onnx"),
)
SEQ_LEN = 64
INFERENCE_INTERVAL = 16


class STGCNInference:
    """ST-GCN ONNX 推理服务，通过滑动窗口识别动作类型"""

    def __init__(self, model_path: str = MODEL_PATH, seq_len: int = SEQ_LEN):
        self.seq_len = seq_len
        self.session = None
        self._load_model(model_path)

    def _load_model(self, model_path: str):
        resolved = os.path.abspath(model_path)
        if not os.path.exists(resolved):
            print(f"[STGCNInference] Model not found at {resolved}, running in passthrough mode")
            return
        self.session = ort.InferenceSession(
            resolved,
            providers=["CUDAExecutionProvider", "CPUExecutionProvider"],
        )
        print(f"[STGCNInference] Loaded model from {resolved}")

    @property
    def available(self) -> bool:
        return self.session is not None

    def predict(self, keypoints_buffer: list[np.ndarray]) -> dict | None:
        if not self.available:
            return None

        frames = np.array(keypoints_buffer)  # (T, 33, 4)
        frames = frames[:, :, :3]  # x, y, visibility
        T = frames.shape[0]

        if T >= self.seq_len:
            frames = frames[:self.seq_len]
        else:
            pad = np.zeros((self.seq_len - T, 33, 3), dtype=np.float32)
            frames = np.concatenate([frames, pad], axis=0)

        tensor = frames.transpose(2, 0, 1)[np.newaxis].astype(np.float32)

        outputs = self.session.run(None, {"skeleton_sequence": tensor})
        logits = outputs[0][0]
        probs = _softmax(logits)
        pred_idx = int(np.argmax(probs))

        return {
            "action": ACTION_LABELS[pred_idx],
            "confidence": float(probs[pred_idx]),
            "probabilities": {ACTION_LABELS[i]: float(probs[i]) for i in range(len(ACTION_LABELS))},
        }


class SessionBuffer:
    """管理单个实时分析会话的帧缓冲区"""

    def __init__(self, seq_len: int = SEQ_LEN, inference_interval: int = INFERENCE_INTERVAL):
        self.seq_len = seq_len
        self.inference_interval = inference_interval
        self.buffer: deque = deque(maxlen=seq_len)
        self.frame_count = 0
        self.last_result: dict | None = None

    def add_frame(self, keypoints: np.ndarray) -> bool:
        self.buffer.append(keypoints)
        self.frame_count += 1
        return (
            len(self.buffer) >= self.seq_len
            and self.frame_count % self.inference_interval == 0
        )

    def get_sequence(self) -> list[np.ndarray]:
        return list(self.buffer)

    def reset(self):
        self.buffer.clear()
        self.frame_count = 0
        self.last_result = None


def _softmax(x: np.ndarray) -> np.ndarray:
    e = np.exp(x - np.max(x))
    return e / e.sum()
