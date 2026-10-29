"""#108: vLLM smoke for hpc/setup_vllm.sbatch: load a pinned model on this MIG slice and generate greedily.
A file (not stdin) because vLLM's engine starts with multiprocessing 'spawn', which re-imports __main__."""
import os
import sys

os.environ.setdefault("VLLM_WORKER_MULTIPROC_METHOD", "spawn")


def main() -> int:
    from vllm import LLM, SamplingParams

    llm = LLM(model=sys.argv[1], max_model_len=4096, gpu_memory_utilization=0.85, seed=0)
    out = llm.chat([[{"role": "user", "content": "Trả lời đúng một từ: thủ đô Việt Nam?"}]],
                   SamplingParams(temperature=0, max_tokens=8), use_tqdm=False)
    text = out[0].outputs[0].text.strip()
    print("smoke:", text)
    return 0 if text else 1


if __name__ == "__main__":
    raise SystemExit(main())
