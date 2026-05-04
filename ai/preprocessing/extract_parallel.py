"""
并行版 video → keypoints 提取
仅在数据预处理阶段使用; 单线程版仍保留在 video_to_keypoints.py
依赖: multiprocessing (标准库) + mediapipe + opencv
"""
import os
import json
import argparse
import multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor, as_completed


def _extract_one(args):
    video_path, out_path, video_idx, total = args
    import cv2
    import mediapipe as mp_lib
    import numpy as np

    fname = os.path.basename(video_path)
    parts = os.path.splitext(fname)[0].split('_')
    if len(parts) >= 4:
        action_type = parts[0]
        scene = parts[1]
        try:
            quality_label = int(parts[2])
        except Exception:
            quality_label = 2
    elif len(parts) >= 3:
        action_type = parts[0]
        scene = parts[1]
        try:
            quality_label = int(parts[2])
        except Exception:
            quality_label = 2
    else:
        action_type = "unknown"
        scene = "unknown"
        quality_label = 2

    pose = mp_lib.solutions.pose.Pose(
        static_image_mode=False,
        model_complexity=1,
        min_detection_confidence=0.5,
        min_tracking_confidence=0.5,
    )

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return (False, fname, "cannot open")

    all_kps = []
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        res = pose.process(rgb)
        if res.pose_landmarks:
            lm = res.pose_landmarks.landmark
            all_kps.append([[p.x, p.y, p.z, p.visibility] for p in lm])
        else:
            all_kps.append([[0.0, 0.0, 0.0, 0.0]] * 33)
    cap.release()
    pose.close()

    record = {
        "source_video": fname,
        "action_type": action_type,
        "scene": scene,
        "quality_label": quality_label,
        "num_frames": len(all_kps),
        "keypoints": all_kps,
    }
    with open(out_path, 'w') as f:
        json.dump(record, f)
    return (True, fname, len(all_kps))


def run(input_dir: str, output_dir: str, workers: int):
    os.makedirs(output_dir, exist_ok=True)
    exts = ('.mp4', '.avi', '.mov', '.mkv', '.webm')
    files = sorted([f for f in os.listdir(input_dir) if f.lower().endswith(exts)])
    print(f"Found {len(files)} videos in {input_dir}")
    print(f"Using {workers} workers")

    jobs = []
    for i, fname in enumerate(files):
        out = os.path.join(output_dir, os.path.splitext(fname)[0] + '.json')
        if os.path.exists(out):
            continue
        jobs.append((os.path.join(input_dir, fname), out, i, len(files)))

    print(f"  {len(jobs)} pending (skipped {len(files) - len(jobs)} already done)")
    if not jobs:
        return

    done = 0
    failed = 0
    with ProcessPoolExecutor(max_workers=workers) as ex:
        futures = [ex.submit(_extract_one, j) for j in jobs]
        for fut in as_completed(futures):
            ok, fname, info = fut.result()
            done += 1
            if not ok:
                failed += 1
                print(f"  [{done}/{len(jobs)}] FAIL {fname}: {info}")
            else:
                if done % 10 == 0 or done == len(jobs):
                    print(f"  [{done}/{len(jobs)}] {fname} -> {info} frames")

    print(f"\nDone. Success={done - failed}, Failed={failed}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument('--input_dir', required=True)
    ap.add_argument('--output_dir', required=True)
    ap.add_argument('--workers', type=int, default=max(2, mp.cpu_count() // 2))
    args = ap.parse_args()
    run(args.input_dir, args.output_dir, args.workers)
