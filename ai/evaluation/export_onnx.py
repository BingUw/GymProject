"""
将训练好的 PyTorch ST-GCN 模型导出为 ONNX 格式
支持后续量化和跨平台部署
"""
import os
import sys
import argparse
import torch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from models.stgcn import STGCN


def export(args):
    model = STGCN(num_classes=args.num_classes)
    state_dict = torch.load(args.model_path, map_location="cpu")
    model.load_state_dict(state_dict)
    model.eval()

    dummy_input = torch.randn(1, 3, args.seq_len, 33)

    os.makedirs(os.path.dirname(args.output_path) or '.', exist_ok=True)
    torch.onnx.export(
        model,
        dummy_input,
        args.output_path,
        input_names=["skeleton_sequence"],
        output_names=["action_scores"],
        dynamic_axes={
            "skeleton_sequence": {0: "batch_size"},
            "action_scores": {0: "batch_size"},
        },
        opset_version=17,
    )
    print(f"Model exported to {args.output_path}")

    file_size = os.path.getsize(args.output_path) / (1024 * 1024)
    print(f"ONNX model size: {file_size:.2f} MB")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Export ST-GCN to ONNX")
    parser.add_argument("--model_path", type=str, required=True, help="PyTorch 模型路径")
    parser.add_argument("--output_path", type=str, default="../checkpoints/stgcn.onnx")
    parser.add_argument("--seq_len", type=int, default=64)
    parser.add_argument("--num_classes", type=int, default=2)
    args = parser.parse_args()
    export(args)
