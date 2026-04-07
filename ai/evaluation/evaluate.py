"""
模型评估脚本
在测试集上评估 ST-GCN 模型性能，生成混淆矩阵和分类报告
"""
import os
import sys
import argparse
import numpy as np
import torch
from torch.utils.data import DataLoader
from sklearn.metrics import classification_report, confusion_matrix
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from models.stgcn import STGCN
from training.dataset import SkeletonSequenceDataset


ACTION_LABELS = ["squat", "pushup"]


def evaluate(args):
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    dataset = SkeletonSequenceDataset(args.data_dir, seq_len=args.seq_len)
    loader = DataLoader(dataset, batch_size=args.batch_size, shuffle=False, num_workers=2)

    model = STGCN(num_classes=args.num_classes).to(device)
    state_dict = torch.load(args.model_path, map_location=device)
    model.load_state_dict(state_dict)
    model.eval()

    all_preds = []
    all_labels = []
    all_probs = []

    with torch.no_grad():
        for batch_x, batch_y in loader:
            batch_x = batch_x.to(device)
            outputs = model(batch_x)
            probs = torch.softmax(outputs, dim=1)
            _, predicted = outputs.max(1)

            all_preds.extend(predicted.cpu().numpy())
            all_labels.extend(batch_y.numpy())
            all_probs.extend(probs.cpu().numpy())

    all_preds = np.array(all_preds)
    all_labels = np.array(all_labels)

    print("\n" + "=" * 60)
    print("Classification Report")
    print("=" * 60)
    report = classification_report(
        all_labels, all_preds,
        target_names=ACTION_LABELS[:args.num_classes],
        digits=4,
    )
    print(report)

    accuracy = (all_preds == all_labels).mean()
    print(f"Overall Accuracy: {accuracy:.4f}")

    cm = confusion_matrix(all_labels, all_preds)
    print("\nConfusion Matrix:")
    print(cm)

    os.makedirs(args.output_dir, exist_ok=True)
    plot_confusion_matrix(cm, ACTION_LABELS[:args.num_classes], args.output_dir)
    plot_per_class_accuracy(cm, ACTION_LABELS[:args.num_classes], args.output_dir)

    with open(os.path.join(args.output_dir, "eval_report.txt"), 'w') as f:
        f.write(f"Model: {args.model_path}\n")
        f.write(f"Data:  {args.data_dir}\n")
        f.write(f"Overall Accuracy: {accuracy:.4f}\n\n")
        f.write(report)
        f.write(f"\nConfusion Matrix:\n{cm}\n")

    print(f"\nResults saved to {args.output_dir}")


def plot_confusion_matrix(cm, labels, output_dir):
    fig, ax = plt.subplots(figsize=(8, 6))
    im = ax.imshow(cm, interpolation='nearest', cmap=plt.cm.Blues)
    ax.set_title("Confusion Matrix", fontsize=14)
    plt.colorbar(im)

    ax.set_xticks(range(len(labels)))
    ax.set_yticks(range(len(labels)))
    ax.set_xticklabels(labels)
    ax.set_yticklabels(labels)
    ax.set_xlabel("Predicted")
    ax.set_ylabel("True")

    for i in range(len(labels)):
        for j in range(len(labels)):
            color = "white" if cm[i, j] > cm.max() / 2 else "black"
            ax.text(j, i, str(cm[i, j]), ha="center", va="center", color=color, fontsize=12)

    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, "confusion_matrix.png"), dpi=150)
    plt.close()


def plot_per_class_accuracy(cm, labels, output_dir):
    per_class_acc = cm.diagonal() / cm.sum(axis=1).clip(min=1)

    fig, ax = plt.subplots(figsize=(8, 5))
    bars = ax.bar(labels, per_class_acc, color=['#f56c6c', '#e6a23c', '#409eff', '#67c23a'])
    ax.set_ylim(0, 1.1)
    ax.set_ylabel("Accuracy")
    ax.set_title("Per-Class Accuracy")

    for bar, acc in zip(bars, per_class_acc):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.02,
                f"{acc:.2%}", ha='center', fontsize=11)

    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, "per_class_accuracy.png"), dpi=150)
    plt.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Evaluate ST-GCN model")
    parser.add_argument("--model_path", type=str, required=True, help="模型权重路径")
    parser.add_argument("--data_dir", type=str, required=True, help="测试数据目录")
    parser.add_argument("--output_dir", type=str, default="../eval_results", help="评估结果输出目录")
    parser.add_argument("--batch_size", type=int, default=16)
    parser.add_argument("--seq_len", type=int, default=64)
    parser.add_argument("--num_classes", type=int, default=2)
    args = parser.parse_args()
    evaluate(args)
