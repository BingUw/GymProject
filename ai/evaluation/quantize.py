"""
模型量化脚本
将 ONNX 模型进行 INT8 量化以提升推理速度，适配移动端/边缘设备部署

支持:
  1. ONNX Runtime 动态量化
  2. ONNX Runtime 静态量化 (需要校准数据)
  3. 性能对比基准测试
"""
import os
import sys
import time
import argparse
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def dynamic_quantize(input_model: str, output_model: str):
    """动态量化 - 不需要校准数据，简单快速"""
    from onnxruntime.quantization import quantize_dynamic, QuantType

    quantize_dynamic(
        input_model,
        output_model,
        weight_type=QuantType.QUInt8,
    )

    orig_size = os.path.getsize(input_model) / (1024 * 1024)
    quant_size = os.path.getsize(output_model) / (1024 * 1024)
    print(f"Dynamic quantization complete:")
    print(f"  Original:  {orig_size:.2f} MB")
    print(f"  Quantized: {quant_size:.2f} MB")
    print(f"  Reduction: {(1 - quant_size / orig_size) * 100:.1f}%")


def static_quantize(input_model: str, output_model: str, calibration_dir: str, seq_len: int = 64):
    """静态量化 - 需要校准数据集，精度更高"""
    import onnxruntime
    from onnxruntime.quantization import quantize_static, CalibrationDataReader, QuantType

    class SkeletonCalibrationReader(CalibrationDataReader):
        def __init__(self, data_dir, seq_len, max_samples=50):
            import json
            self.data = []
            files = [f for f in os.listdir(data_dir) if f.endswith('.json')][:max_samples]
            for fname in files:
                with open(os.path.join(data_dir, fname), 'r') as f:
                    record = json.load(f)
                kps = np.array(record["keypoints"])[:, :, :3]
                if len(kps) >= seq_len:
                    kps = kps[:seq_len]
                else:
                    pad = np.zeros((seq_len - len(kps), 33, 3))
                    kps = np.concatenate([kps, pad], axis=0)
                tensor = kps.transpose(2, 0, 1).astype(np.float32)
                self.data.append({"skeleton_sequence": np.expand_dims(tensor, 0)})
            self.idx = 0

        def get_next(self):
            if self.idx >= len(self.data):
                return None
            result = self.data[self.idx]
            self.idx += 1
            return result

    reader = SkeletonCalibrationReader(calibration_dir, seq_len)

    quantize_static(
        input_model,
        output_model,
        reader,
        quant_format=onnxruntime.quantization.QuantFormat.QDQ,
        per_channel=True,
        weight_type=QuantType.QInt8,
    )

    orig_size = os.path.getsize(input_model) / (1024 * 1024)
    quant_size = os.path.getsize(output_model) / (1024 * 1024)
    print(f"Static quantization complete:")
    print(f"  Original:  {orig_size:.2f} MB")
    print(f"  Quantized: {quant_size:.2f} MB")
    print(f"  Reduction: {(1 - quant_size / orig_size) * 100:.1f}%")


def benchmark(model_path: str, seq_len: int = 64, n_runs: int = 100):
    """推理速度基准测试"""
    import onnxruntime as ort

    session = ort.InferenceSession(model_path, providers=['CPUExecutionProvider'])
    input_name = session.get_inputs()[0].name
    dummy = np.random.randn(1, 3, seq_len, 33).astype(np.float32)

    # Warmup
    for _ in range(10):
        session.run(None, {input_name: dummy})

    latencies = []
    for _ in range(n_runs):
        start = time.perf_counter()
        session.run(None, {input_name: dummy})
        latencies.append((time.perf_counter() - start) * 1000)

    latencies = np.array(latencies)
    model_name = os.path.basename(model_path)
    model_size = os.path.getsize(model_path) / (1024 * 1024)

    print(f"\n=== Benchmark: {model_name} ({model_size:.2f} MB) ===")
    print(f"  Runs:   {n_runs}")
    print(f"  Mean:   {latencies.mean():.2f} ms")
    print(f"  Median: {np.median(latencies):.2f} ms")
    print(f"  Std:    {latencies.std():.2f} ms")
    print(f"  Min:    {latencies.min():.2f} ms")
    print(f"  Max:    {latencies.max():.2f} ms")
    print(f"  FPS:    {1000 / latencies.mean():.1f}")

    return {
        "model": model_name,
        "size_mb": model_size,
        "mean_ms": latencies.mean(),
        "median_ms": np.median(latencies),
        "fps": 1000 / latencies.mean(),
    }


def compare_models(original_path: str, quantized_path: str, seq_len: int = 64):
    """对比原始模型和量化模型的性能"""
    print("\n" + "=" * 60)
    print("Model Performance Comparison")
    print("=" * 60)

    orig_stats = benchmark(original_path, seq_len)
    quant_stats = benchmark(quantized_path, seq_len)

    speedup = orig_stats["mean_ms"] / quant_stats["mean_ms"]
    size_reduction = 1 - quant_stats["size_mb"] / orig_stats["size_mb"]

    print(f"\n--- Summary ---")
    print(f"  Speedup:        {speedup:.2f}x")
    print(f"  Size reduction: {size_reduction * 100:.1f}%")
    print(f"  Original FPS:   {orig_stats['fps']:.1f}")
    print(f"  Quantized FPS:  {quant_stats['fps']:.1f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Quantize and benchmark ONNX model")
    subparsers = parser.add_subparsers(dest="command")

    dq_parser = subparsers.add_parser("dynamic", help="动态量化")
    dq_parser.add_argument("--input", type=str, required=True)
    dq_parser.add_argument("--output", type=str, default=None)

    sq_parser = subparsers.add_parser("static", help="静态量化")
    sq_parser.add_argument("--input", type=str, required=True)
    sq_parser.add_argument("--output", type=str, default=None)
    sq_parser.add_argument("--calibration_dir", type=str, required=True, help="校准数据目录")
    sq_parser.add_argument("--seq_len", type=int, default=64)

    bench_parser = subparsers.add_parser("benchmark", help="基准测试")
    bench_parser.add_argument("--model", type=str, required=True)
    bench_parser.add_argument("--seq_len", type=int, default=64)
    bench_parser.add_argument("--n_runs", type=int, default=100)

    cmp_parser = subparsers.add_parser("compare", help="对比原始与量化模型")
    cmp_parser.add_argument("--original", type=str, required=True)
    cmp_parser.add_argument("--quantized", type=str, required=True)
    cmp_parser.add_argument("--seq_len", type=int, default=64)

    args = parser.parse_args()

    if args.command == "dynamic":
        output = args.output or args.input.replace(".onnx", "_int8_dynamic.onnx")
        dynamic_quantize(args.input, output)

    elif args.command == "static":
        output = args.output or args.input.replace(".onnx", "_int8_static.onnx")
        static_quantize(args.input, output, args.calibration_dir, args.seq_len)

    elif args.command == "benchmark":
        benchmark(args.model, args.seq_len, args.n_runs)

    elif args.command == "compare":
        compare_models(args.original, args.quantized, args.seq_len)

    else:
        parser.print_help()
