import numpy as np


class RuleEngine:
    """基于运动生物力学规则的动作标准度评估引擎"""

    def evaluate(self, action_type: str, keypoints: np.ndarray, angles: dict) -> dict:
        evaluators = {
            "squat": self._evaluate_squat,
            "pushup": self._evaluate_pushup,
            "plank": self._evaluate_plank,
            "lunge": self._evaluate_lunge,
        }
        evaluator = evaluators.get(action_type)
        if not evaluator:
            return {"score": 0, "issues": ["不支持的动作类型"], "details": {}}
        return evaluator(keypoints, angles)

    def _evaluate_squat(self, keypoints: np.ndarray, angles: dict) -> dict:
        """
        深蹲评估规则:
        1. 膝关节角度 (理想: 70-100度)
        2. 膝盖不超过脚尖
        3. 背部挺直 (脊柱倾斜 < 30度)
        4. 左右对称性
        """
        issues = []
        details = {}
        score = 100.0

        avg_knee = (angles["left_knee"] + angles["right_knee"]) / 2
        details["avg_knee_angle"] = avg_knee
        if avg_knee < 70:
            issues.append("蹲得太深，膝关节压力过大")
            score -= 15
        elif avg_knee > 120:
            issues.append("下蹲幅度不够，请继续下蹲")
            score -= 10

        knee_diff = abs(angles["left_knee"] - angles["right_knee"])
        details["knee_symmetry"] = knee_diff
        if knee_diff > 15:
            issues.append("左右膝盖角度不对称，注意均匀发力")
            score -= 10

        spine = angles.get("spine_angle", 0)
        details["spine_angle"] = spine
        if spine > 35:
            issues.append("上身过度前倾，请挺直腰背")
            score -= 20
        elif spine > 25:
            issues.append("上身略微前倾，注意保持腰背挺直")
            score -= 10

        left_knee_x = keypoints[25][0]
        left_ankle_x = keypoints[27][0]
        right_knee_x = keypoints[26][0]
        right_ankle_x = keypoints[28][0]

        knee_over_toe = False
        if left_knee_x < left_ankle_x - 0.02 or right_knee_x > right_ankle_x + 0.02:
            knee_over_toe = True
        details["knee_over_toe"] = knee_over_toe
        if knee_over_toe:
            issues.append("膝盖超过脚尖过多，注意重心后移")
            score -= 15

        avg_hip = (angles["left_hip"] + angles["right_hip"]) / 2
        details["avg_hip_angle"] = avg_hip
        if avg_hip < 60:
            issues.append("髋关节弯曲过大")
            score -= 10

        return {"score": max(0, round(score, 1)), "issues": issues, "details": details}

    def _evaluate_pushup(self, keypoints: np.ndarray, angles: dict) -> dict:
        """
        俯卧撑评估规则:
        1. 肘关节角度 (底部: 80-100度, 顶部: 160-180度)
        2. 身体保持一条直线 (髋关节角度接近 180度)
        3. 头部位置自然
        """
        issues = []
        details = {}
        score = 100.0

        avg_elbow = (angles["left_elbow"] + angles["right_elbow"]) / 2
        details["avg_elbow_angle"] = avg_elbow

        avg_hip = (angles["left_hip"] + angles["right_hip"]) / 2
        details["avg_hip_angle"] = avg_hip
        if avg_hip < 160:
            if avg_hip < 140:
                issues.append("臀部下沉严重，请收紧核心保持身体平直")
                score -= 25
            else:
                issues.append("臀部略微下沉，注意收紧腹部")
                score -= 10

        spine = angles.get("spine_angle", 0)
        details["spine_angle"] = spine
        if spine > 20:
            issues.append("腰部塌陷，注意保持核心收紧")
            score -= 15

        elbow_diff = abs(angles["left_elbow"] - angles["right_elbow"])
        details["elbow_symmetry"] = elbow_diff
        if elbow_diff > 15:
            issues.append("两臂发力不均匀")
            score -= 10

        return {"score": max(0, round(score, 1)), "issues": issues, "details": details}

    def _evaluate_plank(self, keypoints: np.ndarray, angles: dict) -> dict:
        """
        平板支撑评估规则:
        1. 身体保持一条直线
        2. 肩膀在手肘正上方
        3. 头部保持中立位
        """
        issues = []
        details = {}
        score = 100.0

        avg_hip = (angles["left_hip"] + angles["right_hip"]) / 2
        details["avg_hip_angle"] = avg_hip
        if avg_hip < 155:
            issues.append("臀部抬得太高，身体应成一条直线")
            score -= 20
        elif avg_hip > 190:
            issues.append("臀部下沉，请收紧核心")
            score -= 20

        spine = angles.get("spine_angle", 0)
        details["spine_angle"] = spine
        if spine > 15:
            issues.append("腰部塌陷，注意收紧腹部和臀部")
            score -= 20

        shoulder_y = (keypoints[11][1] + keypoints[12][1]) / 2
        elbow_y = (keypoints[13][1] + keypoints[14][1]) / 2
        details["shoulder_elbow_diff"] = abs(shoulder_y - elbow_y)
        if abs(shoulder_y - elbow_y) > 0.05:
            issues.append("肩膀未在手肘正上方，调整手臂位置")
            score -= 10

        nose_y = keypoints[0][1]
        mid_shoulder_y = (keypoints[11][1] + keypoints[12][1]) / 2
        if nose_y > mid_shoulder_y + 0.05:
            issues.append("头部过低，请保持头部与脊柱对齐")
            score -= 10
        elif nose_y < mid_shoulder_y - 0.08:
            issues.append("头部抬得太高，保持自然中立位")
            score -= 10

        return {"score": max(0, round(score, 1)), "issues": issues, "details": details}

    def _evaluate_lunge(self, keypoints: np.ndarray, angles: dict) -> dict:
        """
        弓步蹲评估规则:
        1. 前腿膝关节约90度
        2. 后腿膝关节约90度
        3. 前膝不超过脚尖
        4. 躯干保持直立
        """
        issues = []
        details = {}
        score = 100.0

        left_knee = angles["left_knee"]
        right_knee = angles["right_knee"]
        front_knee = min(left_knee, right_knee)
        back_knee = max(left_knee, right_knee)
        details["front_knee_angle"] = front_knee
        details["back_knee_angle"] = back_knee

        if front_knee < 70:
            issues.append("前腿膝关节弯曲过度")
            score -= 15
        elif front_knee > 110:
            issues.append("前腿下蹲幅度不够")
            score -= 10

        if back_knee < 70:
            issues.append("后腿膝关节过低，小心触地")
            score -= 10
        elif back_knee > 130:
            issues.append("后腿弯曲不够，请进一步下沉")
            score -= 10

        spine = angles.get("spine_angle", 0)
        details["spine_angle"] = spine
        if spine > 20:
            issues.append("上身前倾，请保持躯干直立")
            score -= 15

        hip_diff = abs(angles["left_hip"] - angles["right_hip"])
        details["hip_symmetry"] = hip_diff
        if hip_diff > 20:
            issues.append("骨盆不正，注意保持髋部水平")
            score -= 10

        return {"score": max(0, round(score, 1)), "issues": issues, "details": details}
