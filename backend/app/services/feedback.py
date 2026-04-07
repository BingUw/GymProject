class FeedbackGenerator:
    """根据评估结果生成多模态反馈"""

    VOICE_PROMPTS = {
        "蹲得太深，膝关节压力过大": "注意，蹲得太深了，膝盖压力太大！",
        "下蹲幅度不够，请继续下蹲": "再蹲深一点！",
        "左右膝盖角度不对称，注意均匀发力": "注意左右均匀发力！",
        "上身过度前倾，请挺直腰背": "挺直腰背！不要前倾！",
        "上身略微前倾，注意保持腰背挺直": "注意挺直腰部！",
        "膝盖超过脚尖过多，注意重心后移": "膝盖不要超过脚尖！重心往后移！",
        "髋关节弯曲过大": "注意髋关节角度！",
        "臀部下沉严重，请收紧核心保持身体平直": "收紧核心！臀部不要下沉！",
        "臀部略微下沉，注意收紧腹部": "注意收紧腹部！",
        "腰部塌陷，注意保持核心收紧": "腰部塌了，收紧核心！",
        "两臂发力不均匀": "注意两臂均匀发力！",
        "臀部抬得太高，身体应成一条直线": "臀部太高了，身体保持一条线！",
        "臀部下沉，请收紧核心": "臀部在下沉，收紧核心！",
        "腰部塌陷，注意收紧腹部和臀部": "收紧腹部和臀部，不要塌腰！",
        "肩膀未在手肘正上方，调整手臂位置": "调整手臂位置，肩膀对齐手肘！",
        "头部过低，请保持头部与脊柱对齐": "抬起头，保持自然！",
        "头部抬得太高，保持自然中立位": "头不要抬太高！",
        "前腿膝关节弯曲过度": "前腿弯曲太多了！",
        "前腿下蹲幅度不够": "前腿再蹲深一点！",
        "后腿膝关节过低，小心触地": "后腿膝盖不要碰地！",
        "后腿弯曲不够，请进一步下沉": "后腿再弯曲一点！",
        "上身前倾，请保持躯干直立": "上身挺直，不要前倾！",
        "骨盆不正，注意保持髋部水平": "保持髋部水平！",
    }

    SUGGESTIONS_MAP = {
        "squat": {
            "general": [
                "双脚与肩同宽，脚尖略微外展",
                "下蹲时重心放在脚跟",
                "保持膝盖与脚尖方向一致",
                "全程保持核心收紧",
            ],
        },
        "pushup": {
            "general": [
                "双手略宽于肩，手指朝前",
                "下降时肘部向身体两侧45度展开",
                "全程保持身体成一条直线",
                "呼吸节奏：下降吸气，推起呼气",
            ],
        },
        "plank": {
            "general": [
                "肘部在肩膀正下方",
                "从头到脚保持一条直线",
                "收紧腹部和臀部",
                "保持正常呼吸，不要憋气",
            ],
        },
        "lunge": {
            "general": [
                "前脚跨出一大步",
                "两膝同时弯曲至约90度",
                "前膝不超过脚尖",
                "保持上身挺直，目视前方",
            ],
        },
    }

    def generate(self, action_type: str, evaluation: dict) -> dict:
        issues = evaluation.get("issues", [])
        score = evaluation.get("score", 0)

        voice_prompt = ""
        if issues:
            most_critical = issues[0]
            voice_prompt = self.VOICE_PROMPTS.get(most_critical, most_critical)

        suggestions = []
        if score >= 90:
            suggestions.append("动作标准，继续保持！")
        elif score >= 70:
            suggestions.append("动作基本标准，注意以下细节：")
        else:
            suggestions.append("动作需要改进，请注意：")

        for issue in issues:
            suggestions.append(f"- {issue}")

        action_tips = self.SUGGESTIONS_MAP.get(action_type, {}).get("general", [])
        if score < 80 and action_tips:
            suggestions.append("\n动作要领提醒：")
            suggestions.extend([f"- {tip}" for tip in action_tips])

        return {
            "score": score,
            "suggestions": suggestions,
            "voice_prompt": voice_prompt,
            "issues_count": len(issues),
        }
