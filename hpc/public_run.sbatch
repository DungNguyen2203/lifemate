#!/bin/bash
# Public-test inference on GPU (AUTHORIZATION §15a/§16): same ASR/LLM config builder as e2e_dev.sbatch,
# no scoring (public has no gold). Output runs/public_<job>/submission.jsonl for the operator to upload.
# Submit: ASR_RUN=runs/asr_ft_6462 LLM_RUN=runs/planner_6619 \
#         sbatch --chdir=/datastore/$USER/lifemate --export=ALL -J <user>_<issue>_public src/hpc/public_run.sbatch
# Optional: BEAMS, HISTORY_BEAMS, DIGITS, ASR_PROMPT, PROMPT, BUDGET as in e2e_dev.sbatch.
# DATA_SPLIT=private_test (#405, AUTHORIZATION §17) runs the private kit in data/private_test/ -> runs/private_<job>/;
# pass -o/-e .../logs/private_%j.* so its logs are not named public_*.
#SBATCH --job-name=lifemate_public
#SBATCH --account=uit
#SBATCH --partition=small
#SBATCH --qos=mig1-18
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=40G
#SBATCH --time=08:00:00
#SBATCH --gres=gpu:1g.18gb:1
#SBATCH --output=/datastore/%u/lifemate/logs/public_%j.out
#SBATCH --error=/datastore/%u/lifemate/logs/public_%j.err

set -euo pipefail
[[ -n "${SLURM_JOB_ID:-}" && -f "${ASR_RUN:-}/asr-config.json" && -d "${LLM_RUN:-}/merged" ]] \
  || { echo 'BLOCKED: run inside Slurm with ASR_RUN, LLM_RUN (has merged/)' >&2; exit 2; }
split=${DATA_SPLIT:-public_test}
[[ $split == public_test || $split == private_test ]] || { echo "BLOCKED: DATA_SPLIT=$split" >&2; exit 2; }
source src/hpc/env.sh
export HF_HUB_OFFLINE=1 PYTHONPATH=$PWD/src/src${PYTHONPATH:+:$PYTHONPATH}
out=$PWD/runs/${split%_test}_${RUN_ID:-$SLURM_JOB_ID}  # RUN_ID: see planner_train.sbatch
mkdir -p "$out"
python - "$(realpath "$ASR_RUN")" "$(realpath "$LLM_RUN")" "$out" "${BEAMS:-5}" "${HISTORY_BEAMS:-1}" \
  "${DIGITS:-0}" "${ASR_PROMPT:-0}" "${PROMPT:-v1}" "${NBEST:-1}" <<'PY'
import json, os, sys
asr_run, llm_run, out, beams, history_beams, digits, prompt, version, nbest = sys.argv[1:]
a = json.load(open(asr_run + "/asr-config.json"))
a.update(num_beams=int(beams), history_num_beams=int(history_beams), normalize_digits=digits == "1",
         context_prompt=prompt == "1", nbest=int(nbest))
json.dump(a, open(out + "/asr.json", "w"), indent=1)
l = json.load(open(os.environ.get("LLM_BASE_CONFIG", "src/configs/container/llm.json")))
l.update(repo=llm_run + "/merged", prompt_version=version)
if os.environ.get("SNAP") == "1":  # v2.1 #4: query snapping
    l["snap_queries"] = True
if os.environ.get("SNAPS"):  # R1 (31/10 audit): e.g. SNAPS=date,minutes,free_text,email
    l["value_snaps"] = os.environ["SNAPS"].split(",")
if os.environ.get("ASK_BIAS"):  # v2.1 #5: logit bias on starting an ask (tune on fold half 1, gate on half 2)
    l["ask_bias"] = float(os.environ["ASK_BIAS"])
if os.environ.get("QUEUE") == "0":  # #359: queue OFF A/B (one call per generation)
    l["queue_turns"] = False
json.dump(l, open(out + "/llm.json", "w"), indent=1)
PY
cd src
set +e
python -m lifemate infer --data-root ../data --split "$split" --asr-config "$out/asr.json" \
  --llm-config "$out/llm.json" --out "$out/run" --budget-seconds "${BUDGET:-30}" --partial-rows
echo "infer exit=$?"
set -e
cp "$out/run/predictions.jsonl" "$out/submission.jsonl"
python -m lifemate validate --data-root ../data --split "$split" --submission "$out/submission.jsonl"
