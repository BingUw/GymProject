"""
骨骼序列数据增强
对关键点序列进行在线/离线增强以提升模型泛化能力
"""
import numpy as np
import json
import os
import copy
import argparse


class SkeletonAugmentor:
    """骨骼关键点序列增强器"""

    def __init__(self, seed=42):
        self.rng = np.random.RandomState(seed)

    def random_scale(self, keypoints: np.ndarray, scale_range=(0.85, 1.15)) -> np.ndarray:
        """随机缩放所有关键点坐标"""
        result = keypoints.copy()
        scale = self.rng.uniform(*scale_range)
        result[:, :, :2] *= scale
        return result

    def random_shift(self, keypoints: np.ndarray, shift_range=0.1) -> np.ndarray:
        """随机平移"""
        result = keypoints.copy()
        dx = self.rng.uniform(-shift_range, shift_range)
        dy = self.rng.uniform(-shift_range, shift_range)
        result[:, :, 0] += dx
        result[:, :, 1] += dy
        return result

    def random_rotation(self, keypoints: np.ndarray, max_angle=15) -> np.ndarray:
        """在 xy 平面上随机小角度旋转"""
        result = keypoints.copy()
        angle = np.radians(self.rng.uniform(-max_angle, max_angle))
        cos_a, sin_a = np.cos(angle), np.sin(angle)

        cx = result[:, :, 0].mean()
        cy = result[:, :, 1].mean()

        x = result[:, :, 0] - cx
        y = result[:, :, 1] - cy
        result[:, :, 0] = x * cos_a - y * sin_a + cx
        result[:, :, 1] = x * sin_a + y * cos_a + cy
        return result

    def random_noise(self, keypoints: np.ndarray, noise_std=0.005) -> np.ndarray:
        """添加高斯噪声模拟检测抖动"""
        result = keypoints.copy()
        noise = self.rng.normal(0, noise_std, size=result[:, :, :3].shape)
        result[:, :, :3] += noise
        return result

    def temporal_crop(self, keypoints: np.ndarray, crop_ratio=0.8) -> np.ndarray:
        """随机时序裁剪"""
        T = keypoints.shape[0]
        new_T = int(T * crop_ratio)
        start = self.rng.randint(0, T - new_T + 1)
        return keypoints[start:start + new_T]

    def temporal_resample(self, keypoints: np.ndarray, speed_range=(0.8, 1.2)) -> np.ndarray:
        """随机改变时间速度（模拟不同运动速度）"""
        T = keypoints.shape[0]
        speed = self.rng.uniform(*speed_range)
        new_T = int(T / speed)
        if new_T < 2:
            return keypoints

        indices = np.linspace(0, T - 1, new_T).astype(int)
        return keypoints[indices]

    def mirror_horizontal(self, keypoints: np.ndarray) -> np.ndarray:
        """水平镜像翻转（同时交换左右关键点）"""
        result = keypoints.copy()
        result[:, :, 0] = 1.0 - result[:, :, 0]

        # MediaPipe 左右配对索引
        swap_pairs = [
            (1, 4), (2, 5), (3, 6), (7, 8), (9, 10),
            (11, 12), (13, 14), (15, 16), (17, 18), (19, 20),
            (21, 22), (23, 24), (25, 26), (27, 28), (29, 30), (31, 32),
        ]
        for left, right in swap_pairs:
            result[:, [left, right]] = result[:, [right, left]]
        return result

    def augment(self, keypoints: np.ndarray, n_augments=3) -> list:
        """对一条样本生成多条增强样本"""
        augmented = []
        ops = [
            self.random_scale,
            self.random_shift,
            self.random_rotation,
            self.random_noise,
            self.temporal_crop,
            self.temporal_resample,
            self.mirror_horizontal,
        ]

        for _ in range(n_augments):
            kps = keypoints.copy()
            n_ops = self.rng.randint(1, 4)
            chosen = self.rng.choice(len(ops), n_ops, replace=False)
            for idx in chosen:
                kps = ops[idx](kps)
            augmented.append(kps)

        return augmented


def augment_dataset(input_dir: str, output_dir: str, n_augments: int = 3):
    """离线增强整个数据集"""
    os.makedirs(output_dir, exist_ok=True)
    augmentor = SkeletonAugmentor()

    json_files = [f for f in os.listdir(input_dir) if f.endswith('.json')]
    print(f"Augmenting {len(json_files)} samples, {n_augments} augments each...")

    total_created = 0
    for fname in sorted(json_files):
        with open(os.path.join(input_dir, fname), 'r') as f:
            record = json.load(f)

        # 保留原始样本
        out_path = os.path.join(output_dir, fname)
        with open(out_path, 'w') as f:
            json.dump(record, f)
        total_created += 1

        keypoints = np.array(record["keypoints"])
        augmented_list = augmentor.augment(keypoints, n_augments)

        for i, aug_kps in enumerate(augmented_list):
            aug_record = copy.deepcopy(record)
            aug_record["keypoints"] = aug_kps.tolist()
            aug_record["num_frames"] = len(aug_kps)
            aug_record["augmented"] = True

            aug_fname = os.path.splitext(fname)[0] + f"_aug{i}.json"
            out_path = os.path.join(output_dir, aug_fname)
            with open(out_path, 'w') as f:
                json.dump(aug_record, f)
            total_created += 1

    print(f"Done. Created {total_created} total samples (original + augmented).")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Augment skeleton sequence dataset")
    parser.add_argument("--input_dir", type=str, required=True)
    parser.add_argument("--output_dir", type=str, required=True)
    parser.add_argument("--n_augments", type=int, default=3)
    args = parser.parse_args()
    augment_dataset(args.input_dir, args.output_dir, args.n_augments)
