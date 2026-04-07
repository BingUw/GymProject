"""
骨骼关键点时序数据集
将视频中提取的 MediaPipe 关键点序列组织为可训练的数据集
"""
import os
import json
import numpy as np
import torch
from torch.utils.data import Dataset


class SkeletonSequenceDataset(Dataset):
    """
    每条样本: (C, T, V) 张量
      C = 3 (x, y, visibility)
      T = 序列帧数(固定长度，不足补零，超出截断)
      V = 33 (MediaPipe 关键点数量)

    标签: 动作类型 (由 ACTION_TYPES 定义)
    """

    ACTION_TYPES = ["squat", "pushup"]

    def __init__(self, data_dir: str, seq_len: int = 64, transform=None):
        self.seq_len = seq_len
        self.transform = transform
        self.samples = []
        self.labels = []

        for fname in os.listdir(data_dir):
            if not fname.endswith('.json'):
                continue
            filepath = os.path.join(data_dir, fname)
            with open(filepath, 'r') as f:
                record = json.load(f)

            action = record["action_type"]
            if action not in self.ACTION_TYPES:
                continue

            self.samples.append(record["keypoints"])
            self.labels.append(self.ACTION_TYPES.index(action))

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, idx):
        keypoints = np.array(self.samples[idx])  # (T_raw, 33, 4)
        keypoints = keypoints[:, :, :3]  # only x, y, visibility -> (T_raw, 33, 3)
        T_raw = keypoints.shape[0]

        if T_raw >= self.seq_len:
            keypoints = keypoints[:self.seq_len]
        else:
            pad = np.zeros((self.seq_len - T_raw, 33, 3))
            keypoints = np.concatenate([keypoints, pad], axis=0)

        # (T, V, C) -> (C, T, V)
        tensor = torch.FloatTensor(keypoints).permute(2, 0, 1)

        if self.transform:
            tensor = self.transform(tensor)

        label = torch.LongTensor([self.labels[idx]])[0]

        return tensor, label


def generate_synthetic_data(output_dir: str, num_samples: int = 200):
    """生成合成训练数据用于调试模型管线"""
    os.makedirs(output_dir, exist_ok=True)
    action_types = ["squat", "pushup"]

    for i in range(num_samples):
        action = action_types[i % len(action_types)]
        T = np.random.randint(30, 90)
        keypoints = np.random.randn(T, 33, 4).tolist()

        record = {
            "action_type": action,
            "quality_label": 0,
            "keypoints": keypoints,
        }

        with open(os.path.join(output_dir, f"sample_{i:04d}.json"), 'w') as f:
            json.dump(record, f)

    print(f"Generated {num_samples} synthetic samples in {output_dir}")


if __name__ == "__main__":
    generate_synthetic_data("../data/synthetic")
