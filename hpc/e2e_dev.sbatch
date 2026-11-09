#!/bin/bash
# End-to-end dev run on GPU (AUTHORIZATION §14): ASR -> LLM -> official train SDK, then proxy score + error buckets.
# Submit: ASR_RUN=runs/asr_ft_6462 LLM_RUN=runs/planner_6619 IDS=data/dev30.json \
#         sbatch --chdir=/datastore/$USER/lifemate --export=ALL src/hpc/e2e_dev.sbatch
# Optional: BEAMS (ASR, default 5), BUDGET (s/sample, default 30). Timeouts are kept as partial rows.
# IDS may be a JSON list (dev30.json) or a split.json (its "dev" list, i.e. all 291 dev IDs; IDS_KEY to change).
# One-variable A/B switches (defaults keep the ASR/LLM settings of the 72.22 run; P30 runtime guards are always on): DIGITS=1 (spoken digits -> numerals),
# ASR_PROMPT=1 (profile + history context prompt for the final clip), HISTORY_BEAMS (default 1, as the container),
# LLM_BASE_CONFIG=src/configs/llm-qwen35-4b.json LIFEMATE_FLA=1 for a Qwen3.5 run (#33), PROMPT=v2 (only with an adapter trained on v2 data), NBEST=3 (final-clip N-best, decision #24; only with an adapter trained on N-best data), ORACLE=1 (gold transcripts instead of ASR, diagnostic only; TRANSCRIPTS="<json> ..." puts e.g. cross-fit ASR text first, v5 T3), THINK_STEPS=N [THINK_BUDGET=128] (think at steps <= N), TRACES=1 (with ORACLE=1 SAMPLE_SEED: teacher episodes on records it trained on, as SFT data for the student, #249), NO_RAILS=1 (rails off, A/B for #56), ASR_CACHE=1 (reuse identical ASR decodes, runs/asr_cache/; planner-only comparisons, no timing.json, #108), SAMPLE_SEED=<int> [SAMPLE_TEMP=0.7] (dev-only sampled planner for pass@k, v5 T0-a; never a submission), VOTE_K=<k> [VOTE_TEMP=0.7] (dev-only step vote, #368). Job name: <github-user>_<issue>_<task> via sbatch -J.
#SBATCH --job-name=lifemate_e2e
#SBATCH --account=uit
#SBATCH --partition=small
#SBATCH --qos=mig1-18
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=40G
#SBATCH --time=08:00:00
#SBATCH --gres=gpu:1g.18gb:1
#SBATCH --output=/datastore/%u/lifemate/logs/e2e_%j.out
#SBATCH --error=/datastore/%u/lifemate/logs/e2e_%j.err

set -euo pipefail
[[ -n "${SLURM_JOB_ID:-}" && -f "${ASR_RUN:-}/asr-config.json" && ( -d "${LLM_RUN:-}/merged" || -d "${LLM_RUN:-}/adapter" ) && -f "${IDS:-}" ]] \
  || { echo 'BLOCKED: run inside Slurm with ASR_RUN, LLM_RUN (has merged/), IDS (JSON list or split.json)' >&2; exit 2; }
source src/hpc/env.sh
python -c "import bitsandbytes" 2>/dev/null || pip install -q --no-index --no-deps wheels/bitsandbytes-0.50.2-py3-none-manylinux_2_24_x86_64.whl  # T4 NF4 teacher
export HF_HUB_OFFLINE=1 PYTHONPATH=$PWD/src/src${PYTHONPATH:+:$PYTHONPATH}
out=$PWD/runs/e2e_${RUN_ID:-$SLURM_JOB_ID}  # RUN_ID: see planner_train.sbatch
mkdir -p "$out"
python - "$(realpath "$ASR_RUN")" "$(realpath "$LLM_RUN")" "$out" "${BEAMS:-5}" "${HISTORY_BEAMS:-1}" \
  "${DIGITS:-0}" "${ASR_PROMPT:-0}" "${PROMPT:-v1}" "${NBEST:-1}" <<'PY'
import json, os, sys
asr_run, llm_run, out, beams, history_beams, digits, prompt, version, nbest = sys.argv[1:]
a = json.load(open(asr_run + "/asr-config.json"))
a.update(num_beams=int(beams), history_num_beams=int(history_beams), normalize_digits=digits == "1",
         context_prompt=prompt == "1", nbest=int(nbest))
if os.environ.get("ASR_CACHE") == "1":  # #108: reuse identical earlier decodes; keyed on every option
    a["cache"] = os.path.realpath("runs/asr_cache/" + os.path.basename(asr_run) + ".jsonl")
json.dump(a, open(out + "/asr.json", "w"), indent=1)
l = json.load(open(os.environ.get("LLM_BASE_CONFIG", "src/configs/container/llm.json")))  # same planner contract the image ships (P30)
if os.path.isdir(llm_run + "/merged"):
    l.update(repo=llm_run + "/merged", prompt_version=version)
else:  # T4: 4-bit teacher saved as adapter only; base repo/revision come from LLM_BASE_CONFIG
    l.update(adapter=llm_run + "/adapter", prompt_version=version)
if os.environ.get("SNAP") == "1":  # v2.1 #4: query snapping
    l["snap_queries"] = True
if os.environ.get("SNAPS"):  # R1 (31/10 audit): e.g. SNAPS=date,minutes,free_text,email
    l["value_snaps"] = os.environ["SNAPS"].split(",")
if os.environ.get("ASK_BIAS"):  # v2.1 #5: logit bias on starting an ask (tune on fold half 1, gate on half 2)
    l["ask_bias"] = float(os.environ["ASK_BIAS"])
if os.environ.get("QUEUE") == "0":  # #359: queue OFF A/B (one call per generation)
    l["queue_turns"] = False
if os.environ.get("SAMPLE_SEED"):  # v5 T0-a: dev-only sampled run for pass@k (needs LIFEMATE_DEV_SAMPLING=1 below)
    l["dev_sampling"] = {"temperature": float(os.environ.get("SAMPLE_TEMP", "0.7")), "seed": int(os.environ["SAMPLE_SEED"])}
if os.environ.get("VOTE_K"):  # #368: dev-only step-level self-consistency (greedy + K-1 samples per step, majority)
    l["dev_vote"] = {"k": int(os.environ["VOTE_K"]), "temperature": float(os.environ.get("VOTE_TEMP", "0.7")), "seed": 20261109, "batched": os.environ.get("VOTE_BATCHED") == "1"}
if os.environ.get("THINK_STEPS"):  # v5 T3: think at steps <= N with THINK_BUDGET tokens (rationales land in the journal)
    l["think_max_step"], l["think_budget"] = int(os.environ["THINK_STEPS"]), int(os.environ.get("THINK_BUDGET", "128"))
json.dump(l, open(out + "/llm.json", "w"), indent=1)
PY
ids_file=$(realpath "$IDS")
if [[ ${TRACES:-0} == 1 ]]; then  # #249: teacher episodes on TRAIN records as SFT data (not a score); gold only filters
  [[ ${ORACLE:-0} == 1 && -n ${SAMPLE_SEED:-} ]] || { echo 'BLOCKED: TRACES=1 needs ORACLE=1 and SAMPLE_SEED' >&2; exit 2; }
else
python src/training/check_eval_ids.py --llm-run "$(realpath "$LLM_RUN")" --ids "$ids_file" --key "${IDS_KEY:-dev}" --src src   || exit 2
fi  # 31/10: never score a planner on records it trained on (7896/7897 lost SPLIT)
[[ -n ${SAMPLE_SEED:-} || -n ${VOTE_K:-} ]] && export LIFEMATE_DEV_SAMPLING=1
cd src
set +e
if [[ ${ORACLE:-0} == 1 ]]; then  # diagnostic: gold transcripts instead of ASR (ceiling of ASR work), never a submission
  python training/oracle_e2e.py --data-root ../data --ids-file "$ids_file" --ids-key "${IDS_KEY:-dev}" \
    --llm-config "$out/llm.json" --out "$out/run" --budget-seconds "${BUDGET:-30}"     ${TRANSCRIPTS:+--transcripts $TRANSCRIPTS} \
    ${SYNTH:+--synthetic $PWD/../$SYNTH}  # #325: records on app variants (synth_apps.py dir); TRANSCRIPTS only if it kept the words (KEEP_WORDS)
else
python -m lifemate infer --data-root ../data --split train --ids-file "$ids_file" --ids-key "${IDS_KEY:-dev}" \
  --asr-config "$out/asr.json" \
  --llm-config "$out/llm.json" --out "$out/run" --budget-seconds "${BUDGET:-30}" --partial-rows \
  ${NO_RAILS:+--no-rails}
fi
echo "infer exit=$?"
set -e
python -m lifemate.evaluation --data-root ../data --predictions "$out/run/predictions.jsonl" --out "$out/eval.json"
python training/analyze_errors.py --data-root ../data --predictions "$out/run/predictions.jsonl" --out "$out/errors.json"
if [[ -s $out/run/journal.jsonl && ${ASR_CACHE:-0} != 1 ]]; then  # timing p50/p95/max (not with cached ASR)
  python -m lifemate.benchmark "$out/run/journal.jsonl" --hardware "H200 MIG ${SLURM_JOB_PARTITION} (not the BTC A30)" \
    > "$out/timing.json" || echo "timing summary failed" >&2
fi
