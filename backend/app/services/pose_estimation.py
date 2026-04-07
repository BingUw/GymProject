import numpy as np
import cv2
import mediapipe as mp


class PoseEstimator:
    """基于 MediaPipe Pose 的人体姿态估计器"""

    LANDMARK_NAMES = [
        "nose", "left_eye_inner", "left_eye", "left_eye_outer",
        "right_eye_inner", "right_eye", "right_eye_outer",
        "left_ear", "right_ear", "mouth_left", "mouth_right",
        "left_shoulder", "right_shoulder", "left_elbow", "right_elbow",
        "left_wrist", "right_wrist", "left_pinky", "right_pinky",
        "left_index", "right_index", "left_thumb", "right_thumb",
        "left_hip", "right_hip", "left_knee", "right_knee",
        "left_ankle", "right_ankle", "left_heel", "right_heel",
        "left_foot_index", "right_foot_index",
    ]

    IDX = {name: i for i, name in enumerate(LANDMARK_NAMES)}

    def __init__(self, static_image_mode=False, min_detection_confidence=0.5, min_tracking_confidence=0.5):
        self.mp_pose = mp.solutions.pose
        self.pose = self.mp_pose.Pose(
            static_image_mode=static_image_mode,
            model_complexity=1,
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence,
        )
        self.mp_drawing = mp.solutions.drawing_utils

    def detect(self, frame: np.ndarray) -> np.ndarray | None:
        """检测人体关键点，返回 (33, 4) 数组 [x, y, z, visibility]"""
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.pose.process(rgb)

        if not results.pose_landmarks:
            return None

        landmarks = results.pose_landmarks.landmark
        keypoints = np.array([
            [lm.x, lm.y, lm.z, lm.visibility] for lm in landmarks
        ])
        return keypoints

    def calculate_angles(self, keypoints: np.ndarray) -> dict:
        """根据关键点计算核心关节角度"""
        idx = self.IDX
        angles = {}

        angles["left_knee"] = self._angle_3p(
            keypoints[idx["left_hip"]][:3],
            keypoints[idx["left_knee"]][:3],
            keypoints[idx["left_ankle"]][:3],
        )
        angles["right_knee"] = self._angle_3p(
            keypoints[idx["right_hip"]][:3],
            keypoints[idx["right_knee"]][:3],
            keypoints[idx["right_ankle"]][:3],
        )

        angles["left_hip"] = self._angle_3p(
            keypoints[idx["left_shoulder"]][:3],
            keypoints[idx["left_hip"]][:3],
            keypoints[idx["left_knee"]][:3],
        )
        angles["right_hip"] = self._angle_3p(
            keypoints[idx["right_shoulder"]][:3],
            keypoints[idx["right_hip"]][:3],
            keypoints[idx["right_knee"]][:3],
        )

        angles["left_elbow"] = self._angle_3p(
            keypoints[idx["left_shoulder"]][:3],
            keypoints[idx["left_elbow"]][:3],
            keypoints[idx["left_wrist"]][:3],
        )
        angles["right_elbow"] = self._angle_3p(
            keypoints[idx["right_shoulder"]][:3],
            keypoints[idx["right_elbow"]][:3],
            keypoints[idx["right_wrist"]][:3],
        )

        angles["left_shoulder"] = self._angle_3p(
            keypoints[idx["left_hip"]][:3],
            keypoints[idx["left_shoulder"]][:3],
            keypoints[idx["left_elbow"]][:3],
        )
        angles["right_shoulder"] = self._angle_3p(
            keypoints[idx["right_hip"]][:3],
            keypoints[idx["right_shoulder"]][:3],
            keypoints[idx["right_elbow"]][:3],
        )

        angles["spine_angle"] = self._spine_angle(keypoints)

        return {k: round(v, 1) for k, v in angles.items()}

    def _angle_3p(self, a: np.ndarray, b: np.ndarray, c: np.ndarray) -> float:
        """计算三点形成的角度(度)，b 为顶点"""
        ba = a - b
        bc = c - b
        cosine = np.dot(ba, bc) / (np.linalg.norm(ba) * np.linalg.norm(bc) + 1e-8)
        cosine = np.clip(cosine, -1.0, 1.0)
        return float(np.degrees(np.arccos(cosine)))

    def _spine_angle(self, keypoints: np.ndarray) -> float:
        """计算脊柱倾斜角（躯干与垂直方向的夹角）"""
        idx = self.IDX
        mid_shoulder = (keypoints[idx["left_shoulder"]][:2] + keypoints[idx["right_shoulder"]][:2]) / 2
        mid_hip = (keypoints[idx["left_hip"]][:2] + keypoints[idx["right_hip"]][:2]) / 2
        spine_vec = mid_shoulder - mid_hip
        vertical = np.array([0, -1])
        cosine = np.dot(spine_vec, vertical) / (np.linalg.norm(spine_vec) + 1e-8)
        cosine = np.clip(cosine, -1.0, 1.0)
        return float(np.degrees(np.arccos(cosine)))

    def draw_skeleton(self, frame: np.ndarray, keypoints: np.ndarray) -> np.ndarray:
        """在图像上绘制骨骼连线"""
        h, w, _ = frame.shape
        output = frame.copy()

        connections = [
            (11, 13), (13, 15), (12, 14), (14, 16),  # 手臂
            (11, 12), (11, 23), (12, 24), (23, 24),   # 躯干
            (23, 25), (25, 27), (24, 26), (26, 28),   # 腿
            (27, 29), (29, 31), (28, 30), (30, 32),   # 脚
        ]

        for i, j in connections:
            x1, y1 = int(keypoints[i][0] * w), int(keypoints[i][1] * h)
            x2, y2 = int(keypoints[j][0] * w), int(keypoints[j][1] * h)
            cv2.line(output, (x1, y1), (x2, y2), (0, 255, 0), 2)

        for kp in keypoints:
            x, y = int(kp[0] * w), int(kp[1] * h)
            cv2.circle(output, (x, y), 4, (0, 0, 255), -1)

        return output
