"""
从训练视频中提取 MediaPipe 关键点序列
将视频转换为可供模型训练的骨骼数据 JSON 文件

使用方法:
    python video_to_keypoints.py --input_dir ../raw_videos --output_dir ../data/processed
"""
import os
import json
import argparse
import cv2
import numpy as np
import mediapipe as mp


def extract_keypoints_from_video(video_path: str, min_detection_confidence=0.5) -> list:
    """从视频中逐帧提取 33 个关键点坐标"""
    mp_pose = mp.solutions.pose
    pose = mp_pose.Pose(
        static_image_mode=False,
        model_complexity=1,
        min_detection_confidence=min_detection_confidence,
        min_tracking_confidence=0.5,
    )

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"  [ERROR] Cannot open video: {video_path}")
        return []

    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    print(f"  Video: {total_frames} frames @ {fps:.1f} FPS")

    all_keypoints = []
    frame_idx = 0

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = pose.process(rgb)

        if results.pose_landmarks:
            landmarks = results.pose_landmarks.landmark
            frame_kps = [[lm.x, lm.y, lm.z, lm.visibility] for lm in landmarks]
        else:
            frame_kps = [[0.0, 0.0, 0.0, 0.0]] * 33

        all_keypoints.append(frame_kps)
        frame_idx += 1

    cap.release()
    pose.close()
    print(f"  Extracted {len(all_keypoints)} frames with keypoints")
    return all_keypoints


def process_directory(input_dir: str, output_dir: str):
    """
    批量处理目录中的视频文件
    视频命名规范: {action_type}_{scene}_{quality}_{序号}.mp4
    例如: squat_gym_3_001.mp4 表示 健身房场景 深蹲 质量等级3(优)
    """
    os.makedirs(output_dir, exist_ok=True)
    video_exts = ('.mp4', '.avi', '.mov', '.mkv', '.webm')

    video_files = [f for f in os.listdir(input_dir) if f.lower().endswith(video_exts)]
    print(f"Found {len(video_files)} video files in {input_dir}")

    for i, fname in enumerate(sorted(video_files)):
        print(f"\n[{i+1}/{len(video_files)}] Processing: {fname}")
        video_path = os.path.join(input_dir, fname)

        parts = os.path.splitext(fname)[0].split('_')
        if len(parts) >= 3:
            action_type = parts[0]
            scene = parts[1]
            quality_label = int(parts[2]) if parts[2].isdigit() else 2
        else:
            action_type = "unknown"
            scene = "unknown"
            quality_label = 2

        keypoints = extract_keypoints_from_video(video_path)
        if not keypoints:
            continue

        record = {
            "source_video": fname,
            "action_type": action_type,
            "scene": scene,
            "quality_label": quality_label,
            "num_frames": len(keypoints),
            "keypoints": keypoints,
        }

        out_fname = os.path.splitext(fname)[0] + ".json"
        out_path = os.path.join(output_dir, out_fname)
        with open(out_path, 'w') as f:
            json.dump(record, f)
        print(f"  Saved to: {out_path}")

    print(f"\nDone. Processed {len(video_files)} videos.")


def compute_statistics(data_dir: str):
    """统计已处理数据集的分布"""
    stats = {"total": 0, "actions": {}, "qualities": {}, "scenes": {}, "frame_lengths": []}

    for fname in os.listdir(data_dir):
        if not fname.endswith('.json'):
            continue
        with open(os.path.join(data_dir, fname), 'r') as f:
            record = json.load(f)

        stats["total"] += 1
        action = record.get("action_type", "unknown")
        quality = record.get("quality_label", -1)
        scene = record.get("scene", "unknown")
        num_frames = record.get("num_frames", len(record.get("keypoints", [])))

        stats["actions"][action] = stats["actions"].get(action, 0) + 1
        stats["qualities"][str(quality)] = stats["qualities"].get(str(quality), 0) + 1
        stats["scenes"][scene] = stats["scenes"].get(scene, 0) + 1
        stats["frame_lengths"].append(num_frames)

    if stats["frame_lengths"]:
        lengths = stats["frame_lengths"]
        print(f"\n=== Dataset Statistics ===")
        print(f"Total samples: {stats['total']}")
        print(f"Actions:   {stats['actions']}")
        print(f"Qualities: {stats['qualities']}")
        print(f"Scenes:    {stats['scenes']}")
        print(f"Frame lengths: min={min(lengths)}, max={max(lengths)}, "
              f"avg={np.mean(lengths):.1f}, median={np.median(lengths):.0f}")
    else:
        print("No data found.")

    return stats


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Extract keypoints from training videos")
    parser.add_argument("--input_dir", type=str, required=True, help="原始视频目录")
    parser.add_argument("--output_dir", type=str, required=True, help="输出 JSON 目录")
    parser.add_argument("--stats_only", action="store_true", help="仅统计已有数据")
    args = parser.parse_args()

    if args.stats_only:
        compute_statistics(args.output_dir)
    else:
        process_directory(args.input_dir, args.output_dir)
        compute_statistics(args.output_dir)
