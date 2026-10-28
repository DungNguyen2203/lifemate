"""Probe candidate models on a GPU before writing their training/inference code (issue #33).

Prints facts only (classes, parameter counts, module names, prompt formats, timings) for:
- an LLM (default Qwen3.5-4B): loading class, LoRA target candidates, chat template with tools and
  enable_thinking=False, one greedy turn on a real dev prompt, whether the prefix KV cache can be
  cropped (hybrid linear-attention models keep recurrent state that may not support it);
- an ASR (default Qwen3-ASR-0.6B): the transcription prompt for Vietnamese, the decoded output
  format, and where the target text has to start for fine-tuning.
Never writes into the repo; reads one dev record and one clip of the train split.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))


def probe_llm(repo: str, revision: str, data_root: Path, split_file: Path) -> None:
    import torch
    import transformers
    from transformers import AutoConfig, AutoModelForCausalLM, AutoTokenizer

    from lifemate.catalog import tools_for_sample
    from lifemate.context_builder import build_messages, render_prompt, to_chat_tools
    from prepare_planner_data import examples_for_record

    kwargs = dict(revision=revision, local_files_only=True)
    config = AutoConfig.from_pretrained(repo, **kwargs)
    print(json.dumps({"llm_config_class": type(config).__name__, "architectures": config.architectures}))
    tokenizer = AutoTokenizer.from_pretrained(repo, **kwargs)
    torch.backends.cuda.enable_cudnn_sdp(False)
    start = time.time()
    try:
        model = AutoModelForCausalLM.from_pretrained(repo, dtype=torch.bfloat16, **kwargs).cuda().eval()
        how = "AutoModelForCausalLM"
    except Exception as exc:  # noqa: BLE001 - report and fall back
        print(json.dumps({"auto_causal_lm_error": f"{type(exc).__name__}: {str(exc)[:300]}"}))
        cls = getattr(transformers, config.architectures[0])
        model = cls.from_pretrained(repo, dtype=torch.bfloat16, **kwargs).cuda().eval()
        how = config.architectures[0]
    params = sum(p.numel() for p in model.parameters())
    linear_names = Counter(n.rsplit(".", 1)[-1] for n, m in model.named_modules()
                           if isinstance(m, torch.nn.Linear))
    print(json.dumps({"loaded_with": how, "class": type(model).__name__, "params": params,
                      "load_seconds": round(time.time() - start, 1), "linear_module_names": linear_names},
                     default=str))

    split = json.loads(split_file.read_text(encoding="utf-8"))
    with (data_root / "train" / "train.jsonl").open(encoding="utf-8") as stream:
        records = {r["id"]: r for r in map(json.loads, stream)}
    catalog = json.loads((data_root / "train" / "train_tools_catalog.json").read_text(encoding="utf-8"))
    record = records[sorted(split["dev"])[0]]
    example = examples_for_record(record)[0]
    tools = to_chat_tools(tools_for_sample(catalog, record["context"]))
    for kw in ({}, {"enable_thinking": False}):
        try:
            text, count = render_prompt(example["messages"], tools, tokenizer, template_kwargs=kw)
            print(json.dumps({"template_kwargs": kw, "prompt_tokens": count, "tail": text[-300:]}, ensure_ascii=False))
        except Exception as exc:  # noqa: BLE001
            print(json.dumps({"template_kwargs": kw, "render_error": f"{type(exc).__name__}: {str(exc)[:300]}"}))
    ids = tokenizer(text, return_tensors="pt", add_special_tokens=False).to("cuda")
    for attempt in range(2):  # second run is warm
        start = time.time()
        with torch.inference_mode():
            out = model.generate(**ids, do_sample=False, max_new_tokens=128, pad_token_id=tokenizer.eos_token_id)
        torch.cuda.synchronize()
        print(json.dumps({"attempt": attempt, "seconds": round(time.time() - start, 2),
                          "new_tokens": out.shape[1] - ids["input_ids"].shape[1],
                          "completion": tokenizer.decode(out[0, ids["input_ids"].shape[1]:], skip_special_tokens=False)[:300]},
                         ensure_ascii=False))
    try:
        from transformers import DynamicCache
        cache = DynamicCache(config=model.config)
        with torch.inference_mode():
            model(**ids, past_key_values=cache, use_cache=True)
        length = cache.get_seq_length()
        cache.crop(-8)
        print(json.dumps({"prefix_cache_crop": "ok", "cache_type": type(cache).__name__,
                          "before": length, "after": cache.get_seq_length()}))
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"prefix_cache_crop": f"{type(exc).__name__}: {str(exc)[:300]}"}))
    print(json.dumps({"max_vram_gb": round(torch.cuda.max_memory_allocated() / 2**30, 2)}))


def probe_asr(repo: str, revision: str, data_root: Path) -> None:
    import torch
    from transformers import AutoProcessor, Qwen3ASRForConditionalGeneration

    from lifemate.asr import _pcm, read_wav

    kwargs = dict(revision=revision, local_files_only=True)
    processor = AutoProcessor.from_pretrained(repo, **kwargs)
    model = Qwen3ASRForConditionalGeneration.from_pretrained(repo, dtype=torch.bfloat16, **kwargs).cuda().eval()
    with (data_root / "train" / "train.jsonl").open(encoding="utf-8") as stream:
        record = json.loads(stream.readline())
    audio = _pcm(read_wav(data_root / "train" / record["audio"]))
    inputs = processor.apply_transcription_request(audio=[audio], language=["Vietnamese"])
    ids = inputs["input_ids"][0].tolist()
    print(json.dumps({"asr_input_keys": list(inputs.keys()), "prompt_tokens": len(ids),
                      "prompt_tail": processor.tokenizer.decode(ids[-24:])}, ensure_ascii=False))
    inputs = inputs.to(model.device, model.dtype)
    with torch.inference_mode():
        out = model.generate(**inputs, do_sample=False, max_new_tokens=128)
    new = out[:, inputs["input_ids"].shape[1]:]
    print(json.dumps({"raw": processor.decode(new)[0][:200],
                      "transcription_only": processor.decode(new, return_format="transcription_only")[0][:200],
                      "new_token_tail": processor.tokenizer.convert_ids_to_tokens(new[0].tolist()[-4:]),
                      "eos": processor.tokenizer.eos_token, "pad": processor.tokenizer.pad_token},
                     ensure_ascii=False))
    trainable = Counter(n.split(".")[1] if n.count(".") > 1 else n for n, _ in model.named_parameters())
    print(json.dumps({"asr_param_groups": trainable, "asr_params": sum(p.numel() for p in model.parameters())}))


def probe_whisper_nbest(asr_config: Path, data_root: Path, split_file: Path, n: int = 30) -> None:
    """Why do beam hypotheses rarely differ (#24)? Compare plain beam N-best, diverse beam search
    and sampling on `n` dev final clips: distinct texts per clip after case/punctuation folding."""
    import torch

    from lifemate.asr import OfflineTranscriber, _pcm, read_wav
    from lifemate.text_normalize import _key

    asr = OfflineTranscriber.from_config(asr_config)
    asr.load()
    split = json.loads(split_file.read_text(encoding="utf-8"))
    with (data_root / "train" / "train.jsonl").open(encoding="utf-8") as stream:
        records = {r["id"]: r for r in map(json.loads, stream)}
    ids = sorted(split["dev"])[:n]
    feats = asr._processor([_pcm(read_wav(data_root / "train" / records[i]["audio"])) for i in ids],
                           sampling_rate=16000, return_tensors="pt").input_features.to(asr.device, asr._model.dtype)
    variants = {"beam5_ret5": dict(num_beams=5, num_return_sequences=5),
                "beam10_ret5": dict(num_beams=10, num_return_sequences=5),
                "sample_t07_ret5": dict(do_sample=True, temperature=0.7, num_return_sequences=5)}
    for name, kw in variants.items():
        torch.manual_seed(0)
        try:
            with torch.inference_mode():
                ids_out = asr._model.generate(feats, language="vi", task="transcribe", max_new_tokens=225, **kw)
            texts = asr._processor.batch_decode(ids_out, skip_special_tokens=True)
            groups = [texts[i * 5:(i + 1) * 5] for i in range(len(ids))]
            raw = [len(set(g)) for g in groups]
            folded = [len({_key(t) for t in g}) for g in groups]
            print(json.dumps({"variant": name, "returned": len(texts), "distinct_raw_mean": sum(raw) / len(raw),
                              "clips_with_word_alternatives": sum(f > 1 for f in folded), "of": len(ids),
                              "example": groups[0][:3]}, ensure_ascii=False))
        except Exception as exc:  # noqa: BLE001
            print(json.dumps({"variant": name, "error": f"{type(exc).__name__}: {str(exc)[:300]}"}))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python training/probe_models.py")
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--split-file", type=Path, required=True)
    parser.add_argument("--llm", default="Qwen/Qwen3.5-4B@851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a")
    parser.add_argument("--asr", default="Qwen/Qwen3-ASR-0.6B-hf@7f1569a48a89f3e3f4dc3a5c9d28bddd903bc76c")
    parser.add_argument("--whisper-config", type=Path, help="fine-tuned Whisper asr-config.json for the N-best probe")
    args = parser.parse_args(argv)
    if args.whisper_config:
        probe_whisper_nbest(args.whisper_config, args.data_root, args.split_file)
    if args.asr:
        probe_asr(*args.asr.split("@"), args.data_root)
    if args.llm:
        probe_llm(*args.llm.split("@"), args.data_root, args.split_file)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
