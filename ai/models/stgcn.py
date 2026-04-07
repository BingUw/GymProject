"""
简化版 ST-GCN (Spatial-Temporal Graph Convolutional Network)
用于骨骼序列的动作质量分类
"""
import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np


def build_mediapipe_graph():
    """构建 MediaPipe 33 关键点的邻接矩阵"""
    num_nodes = 33
    edges = [
        (0, 1), (1, 2), (2, 3), (3, 7),   # left face
        (0, 4), (4, 5), (5, 6), (6, 8),   # right face
        (9, 10),                             # mouth
        (11, 12),                            # shoulders
        (11, 13), (13, 15),                 # left arm
        (12, 14), (14, 16),                 # right arm
        (15, 17), (15, 19), (15, 21),       # left hand
        (16, 18), (16, 20), (16, 22),       # right hand
        (11, 23), (12, 24), (23, 24),       # torso
        (23, 25), (25, 27),                 # left leg
        (24, 26), (26, 28),                 # right leg
        (27, 29), (29, 31),                 # left foot
        (28, 30), (30, 32),                 # right foot
    ]

    A = np.zeros((num_nodes, num_nodes), dtype=np.float32)
    for i, j in edges:
        A[i, j] = 1
        A[j, i] = 1
    np.fill_diagonal(A, 1)

    D = np.diag(A.sum(axis=1) ** (-0.5))
    A_hat = D @ A @ D
    return torch.FloatTensor(A_hat)


class GraphConv(nn.Module):
    def __init__(self, in_channels: int, out_channels: int, A: torch.Tensor):
        super().__init__()
        self.register_buffer('A', A)
        self.conv = nn.Conv2d(in_channels, out_channels, kernel_size=1)
        self.bn = nn.BatchNorm2d(out_channels)

    def forward(self, x):
        # x: (N, C, T, V)
        x = torch.einsum('nctv,vw->nctw', x, self.A)
        x = self.conv(x)
        x = self.bn(x)
        return F.relu(x)


class STGCNBlock(nn.Module):
    def __init__(self, in_channels: int, out_channels: int, A: torch.Tensor, stride: int = 1):
        super().__init__()
        self.gcn = GraphConv(in_channels, out_channels, A)
        self.tcn = nn.Sequential(
            nn.Conv2d(out_channels, out_channels, kernel_size=(9, 1), padding=(4, 0), stride=(stride, 1)),
            nn.BatchNorm2d(out_channels),
        )
        self.relu = nn.ReLU(inplace=True)

        self.residual = nn.Sequential(
            nn.Conv2d(in_channels, out_channels, kernel_size=1, stride=(stride, 1)),
            nn.BatchNorm2d(out_channels),
        ) if in_channels != out_channels or stride != 1 else nn.Identity()

    def forward(self, x):
        res = self.residual(x)
        x = self.gcn(x)
        x = self.tcn(x)
        return self.relu(x + res)


class STGCN(nn.Module):
    """
    轻量化 ST-GCN 模型
    输入: (N, 3, T, 33) - 3通道(x,y,vis), T帧, 33个关键点
    输出: (N, num_classes) - 动作质量分类
    """

    def __init__(self, num_classes: int = 4, in_channels: int = 3):
        super().__init__()
        A = build_mediapipe_graph()

        self.data_bn = nn.BatchNorm1d(in_channels * 33)

        self.layers = nn.Sequential(
            STGCNBlock(in_channels, 64, A),
            STGCNBlock(64, 64, A),
            STGCNBlock(64, 128, A, stride=2),
            STGCNBlock(128, 128, A),
            STGCNBlock(128, 256, A, stride=2),
        )

        self.fc = nn.Linear(256, num_classes)
        self.dropout = nn.Dropout(0.3)

    def forward(self, x):
        # x: (N, C, T, V)
        N, C, T, V = x.shape
        x = x.permute(0, 3, 1, 2).contiguous().view(N, V * C, T)
        x = self.data_bn(x)
        x = x.view(N, V, C, T).permute(0, 2, 3, 1)  # (N, C, T, V)

        x = self.layers(x)

        x = F.adaptive_avg_pool2d(x, 1).squeeze(-1).squeeze(-1)
        x = self.dropout(x)
        return self.fc(x)


if __name__ == "__main__":
    model = STGCN(num_classes=4)
    dummy = torch.randn(2, 3, 64, 33)
    out = model(dummy)
    print(f"Model output shape: {out.shape}")
    total_params = sum(p.numel() for p in model.parameters())
    print(f"Total parameters: {total_params:,}")
