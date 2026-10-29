"""Train-holdout ASR evaluation. Gold is read train-only here, never by the agent path."""
from __future__ import annotations

import argparse
import json
import statistics
import time
import unicodedata
from collections import Counter
from pathlib import Path

from .data import Dataset


def normalize(text: str) -> list[str]:
    """NFC, lowercase, every Unicode punctuation char -> space. Numbers are NOT verbalized."""
    text = unicodedata.normalize("NFC", text).lower()
    return "".join(" " if unicodedata.category(c).startswith("P") else c for c in text).split()


def edit_distance(ref: list[str], hyp: list[str]) -> int:
    row = list(range(len(hyp) + 1))
    for i, r in enumerate(ref, 1):
        prev, row[0] = row[0], i
        for j, h in enumerate(hyp, 1):
            prev, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, prev + (r != h))
    return row[-1]


def corpus_wer(pairs) -> dict:
    errors = words = 0
    for ref, hyp in pairs:
        ref_words = normalize(ref)
        errors += edit_distance(ref_words, normalize(hyp))
        words += len(ref_words)
    if not words:
        raise ValueError("reference corpus is empty")
    return {"errors": errors, "reference_words": words, "wer": round(errors / words, 4)}


def load_train_records(root: Path, ids) -> dict[str, dict]:
    """Train records for the given IDs only (scoring side; never the agent path)."""
    wanted = set(ids)
    path = Dataset(root, "train")._input_file("train.jsonl")
    records = {}
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            if line.strip():
                item = json.loads(line)
                if item["id"] in wanted:
                    records[item["id"]] = item
    if wanted - set(records):
        raise ValueError(f"missing gold for {len(wanted - set(records))} IDs")
    return records


def load_train_gold(root: Path, ids) -> dict[str, str]:
    """Final-turn `audio_text` for the given train IDs only (history turns carry no gold)."""
    return {k: v["audio_text"] for k, v in load_train_records(root, ids).items()}


# A3: single-syllable action verbs; swapping one changes the call even when every slot is heard right.
ACTION_VERBS = frozenset("bật tắt mở đóng đặt hủy gửi nhắn gọi xóa thêm tạo sửa đổi chuyển tìm dừng "
                         "phát tăng giảm hẹn mua nạp rút".split())
OLD_TONE_PLACEMENT = {"huỷ": "hủy", "xoá": "xóa"}


def _spoken(words: list[str], value: list[str]) -> bool:
    return f" {' '.join(value)} " in f" {' '.join(words)} "


def _verbs(words: list[str]) -> Counter:
    return Counter(v for v in (OLD_TONE_PLACEMENT.get(w, w) for w in words) if v in ACTION_VERBS)


def _spoken_values(ref_w: list[str], calls: list[dict], fuzzy: dict[str, set[str]]) -> list[list[str]]:
    """Non-fuzzy string slots of the gold calls that are said in the reference."""
    found = []
    for call in calls:
        for name, value in call["arguments"].items():
            if name not in fuzzy.get(call["name"], set()):
                for v in value if isinstance(value, list) else [value]:
                    words = normalize(v) if isinstance(v, str) else []
                    if words and _spoken(ref_w, words):
                        found.append(words)
    return found


def _spoken_l1(text: str, calls: list[dict], now) -> set:
    """Gold numbers (money: "hai trăm" = 200,000) and, given `now`, date/times that R5 reads in `text`."""
    from .vi_itn import find_vi_numbers, find_vi_times

    numbers = find_vi_numbers(text)
    numbers += [n * 1000 for n in numbers if n < 1000]
    times = {t.isoformat(timespec="seconds") for t in find_vi_times(text, now) if t is not None} if now else set()
    found = set()
    for call in calls:
        for value in call["arguments"].values():
            if isinstance(value, (int, float)) and not isinstance(value, bool) and value in numbers:
                found.add(value)
            elif isinstance(value, str) and value in times:
                found.add(value)
    return found


def entity_error(ref: str, hyp: str, calls: list[dict], fuzzy: dict[str, set[str]], now=None) -> bool:
    """A3: a spoken non-fuzzy slot value missing from `hyp` (strings verbatim; numbers and times as R5
    reads them, times only with the sample's `now`), or a changed action verb."""
    ref_w, hyp_w = normalize(ref), normalize(hyp)
    return (any(not _spoken(hyp_w, v) for v in _spoken_values(ref_w, calls, fuzzy))
            or bool(_spoken_l1(ref, calls, now) - _spoken_l1(hyp, calls, now))
            or _verbs(ref_w) != _verbs(hyp_w))


def entity_report(rows, fuzzy: dict[str, set[str]]) -> dict:
    """rows: (ref, hyp, gold calls[, now]). Share of samples with a decisive-token error, plus pooled CER."""
    rows = list(rows)
    errors = with_entities = chars = char_errors = 0
    for ref, hyp, calls, *now in rows:
        now = now[0] if now else None
        errors += entity_error(ref, hyp, calls, fuzzy, now)
        ref_w = normalize(ref)
        with_entities += bool(_spoken_values(ref_w, calls, fuzzy) or _spoken_l1(ref, calls, now) or _verbs(ref_w))
        ref_c, hyp_c = " ".join(ref_w), " ".join(normalize(hyp))
        char_errors += edit_distance(list(ref_c), list(hyp_c))
        chars += len(ref_c)
    return {"entity_errors": errors, "samples": len(rows), "samples_with_entities": with_entities,
            "entity_error_rate": round(errors / len(rows), 4), "cer": round(char_errors / chars, 4)}


def _write(args, rows: list[dict], summary: dict) -> None:
    """Join gold only after every hypothesis exists; WER (+ A3 entity metrics) into summary.json."""
    records = load_train_records(args.data_root, [r["id"] for r in rows])
    gold = {k: v["audio_text"] for k, v in records.items()}
    summary.update(corpus_wer((gold[r["id"]], r["hyp"]) for r in rows))
    per_sample = [{**r, "ref": gold[r["id"]],
                   "errors": edit_distance(normalize(gold[r["id"]]), normalize(r["hyp"])),
                   "ref_words": len(normalize(gold[r["id"]]))} for r in rows]
    if args.entity:
        from .evaluation import fuzzy_fields

        fuzzy = fuzzy_fields(Dataset(args.data_root, "train").load_catalog())
        from datetime import datetime

        calls = {k: v["label"]["tool_calls"] for k, v in records.items()}
        now = {k: datetime.fromisoformat(v["context"]["current_time"]) for k, v in records.items()}
        summary["entity"] = entity_report(((gold[r["id"]], r["hyp"], calls[r["id"]], now[r["id"]]) for r in rows),
                                          fuzzy)
        for row in per_sample:
            row["entity_error"] = entity_error(row["ref"], row["hyp"], calls[row["id"]], fuzzy, now[row["id"]])
    (args.out / "per_sample.json").write_text(json.dumps(per_sample, ensure_ascii=False, indent=1), encoding="utf-8")
    (args.out / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))


def _rescore(args, dev: list[str]) -> int:
    with args.hypotheses.open(encoding="utf-8") as stream:
        rows = [json.loads(line) for line in stream if line.strip()]
    if {r["id"] for r in rows} != set(dev):
        raise ValueError("hypotheses do not cover exactly the dev IDs")
    args.out.mkdir(parents=True, exist_ok=False)
    _write(args, rows, {"source": str(args.hypotheses), "coverage": f"{len(rows)}/{len(dev)}"})
    return 0


def main(argv=None) -> int:
    from .asr import transcriber_from_config

    parser = argparse.ArgumentParser(prog="python -m lifemate.evaluate_asr")
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--split-file", type=Path, required=True, help="P02 split.json")
    parser.add_argument("--config", type=Path, default=Path("configs/asr-model.example.json"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--whole-sample", action="store_true",
                        help="P32: transcribe each sample like inference (history clips + final clip with the "
                             "config's context prompt); seconds then cover the whole sample's ASR")
    parser.add_argument("--hypotheses", type=Path, help="A3: rescore this hypotheses.jsonl instead of running ASR")
    parser.add_argument("--entity", action="store_true", help="A3: add decisive-token error rate and CER")
    args = parser.parse_args(argv)
    dev = json.loads(args.split_file.read_text(encoding="utf-8"))["dev"]
    if args.hypotheses:
        return _rescore(args, dev)
    samples = {s.id: s for s in Dataset(args.data_root, "train").load_samples() if s.id in set(dev)}
    transcriber = transcriber_from_config(args.config)
    transcriber.load()
    args.out.mkdir(parents=True, exist_ok=False)
    rows = []
    with (args.out / "hypotheses.jsonl").open("x", encoding="utf-8") as stream:
        for sample_id in dev:  # hypotheses first; gold is joined only after all ASR is done
            start = time.perf_counter()
            sample = samples[sample_id]
            if args.whole_sample:
                user_audio = [t["audio"] for t in sample.history if t["role"] == "user"]
                _, text = transcriber.transcribe_sample(sample.audio, user_audio,
                                                        [t for t in sample.history if t["role"] != "user"],
                                                        sample.context.get("user_profile"))
            else:
                text = transcriber.transcribe(sample.audio)
            rows.append({"id": sample_id, "hyp": text, "seconds": round(time.perf_counter() - start, 3)})
            stream.write(json.dumps(rows[-1], ensure_ascii=False) + "\n")
    seconds = sorted(r["seconds"] for r in rows)
    summary = {
        "repo": transcriber.repo, "revision": transcriber.revision, "device": transcriber.device,
        "scope": "final-turn audio of P02 dev IDs (history turns have no gold)",
        "mode": "whole-sample (inference path)" if args.whole_sample else "final clip only",
        "options": {k: getattr(transcriber, k) for k in ("num_beams", "history_num_beams", "context_prompt",
                                                          "normalize_digits")},
        "coverage": f"{len(rows)}/{len(dev)}",
        "latency_s": {"p50": statistics.median(seconds), "p95": seconds[int(0.95 * (len(seconds) - 1))],
                      "max": seconds[-1]},
        "normalization": "NFC, lowercase, Unicode punctuation -> space; digits not verbalized",
    }
    _write(args, rows, summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
