"""#108: vLLM smoke for hpc/setup_vllm.sbatch: load a pinned model on this MIG slice and generate greedily.
A file (not stdin) because vLLM's engine starts with multiprocessing 'spawn', which re-imports __main__."""
import os
import sys

os.environ.setdefault("VLLM_WORKER_MULTIPROC_METHOD", "spawn")
os.environ.setdefault("VLLM_USE_FLASHINFER_SAMPLER", "0")  # flashinfer sampler JIT needs nvcc (7287)


def main() -> int:
    from vllm import LLM, SamplingParams

    llm = LLM(model=sys.argv[1], max_model_len=4096, gpu_memory_utilization=0.85, seed=0)
    out = llm.chat([[{"role": "user", "content": "Trả lời đúng một từ: thủ đô Việt Nam?"}]],
                   SamplingParams(temperature=0, max_tokens=8), use_tqdm=False)
    text = out[0].outputs[0].text.strip()
    sampled = llm.chat([[{"role": "user", "content": "Kể tên một thành phố ở Việt Nam."}]],  # the path teachers use
                       SamplingParams(temperature=0.8, top_p=0.95, max_tokens=8, seed=0), use_tqdm=False)
    print("smoke:", text, "| sampled:", sampled[0].outputs[0].text.strip())
    return 0 if text and sampled[0].outputs[0].text.strip() else 1


if __name__ == "__main__":
    raise SystemExit(main())
