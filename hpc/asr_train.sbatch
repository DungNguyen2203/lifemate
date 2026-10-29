#!/bin/bash
# P21: fine-tune PhoWhisper-medium on train-side clips, then dev WER with the P07 evaluator.
# Submit: sbatch --chdir=/datastore/$USER/lifemate src/hpc/asr_train.sbatch [extra train_asr.py args]
# Final model: SPLIT=../data/split_all.json (dev empty) trains on all clips and skips the dev eval.
# FLEURS=1 adds FLEURS vi (data/external/fleurs_vi, see docs/architecture/data-ledger.md) via --extra-pairs.
#SBATCH --job-name=lifemate_asr_ft
#SBATCH --account=uit
#SBATCH --partition=small
#SBATCH --qos=mig1-18
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=12:00:00
#SBATCH --gres=gpu:1g.18gb:1
#SBATCH --output=/datastore/%u/lifemate/logs/asr_ft_%j.out
#SBATCH --error=/datastore/%u/lifemate/logs/asr_ft_%j.err

set -euo pipefail
[[ -n "${SLURM_JOB_ID:-}" ]] || { echo 'BLOCKED: run inside Slurm' >&2; exit 2; }
source src/hpc/env.sh
export HF_HUB_OFFLINE=1 PYTHONPATH=$PWD/src/src
out=$PWD/runs/asr_ft_$SLURM_JOB_ID
cfg=${ASR_CONFIG:-configs/asr-model.example.json}
cd src
HF_HUB_OFFLINE=0 python - "$cfg" <<'PY'
import json, sys
from huggingface_hub import snapshot_download
c = json.load(open(sys.argv[1])); print(snapshot_download(c["repo"], revision=c["revision"]))
PY
if [[ ${FLEURS:-0} == 1 ]]; then  # A1/A2 (#66, #73): FLEURS vi as --extra-pairs, extracted + converted once
  fl=../data/external/fleurs_vi
  ( flock 9
    [[ -s $fl/pairs.jsonl ]] || {
      for s in train dev test; do [[ -d $fl/$s ]] || tar -xzf "$fl/$s.tar.gz" -C "$fl"; done
      python training/external_asr_data.py --fleurs-dir "$fl"
    } ) 9>"$fl/.lock"
  set -- "$@" --extra-pairs "$fl/pairs.jsonl"
fi
python training/train_asr.py --data-root ../data --split-file "${SPLIT:-../data/split.json}" --config "$cfg" --out "$out" "$@"
# asr-config.json (final) + asr-config_epochN.json (A2 --save-every-epoch); eval/ copies use beam EVAL_BEAMS
python - "$out" "$cfg" "${EVAL_BEAMS:-5}" <<'EOF'
import json, pathlib, sys
out = pathlib.Path(sys.argv[1]); (out / "eval").mkdir()
for ckpt in sorted(out.glob("checkpoint*")):
    base = json.load(open(sys.argv[2]))
    base.update(repo=str(ckpt), note="fine-tuned from base revision; local dir")
    name = "asr-config" + ckpt.name[len("checkpoint"):] + ".json"
    json.dump(base, open(out / name, "w"), indent=1)
    json.dump({**base, "num_beams": int(sys.argv[3])}, open(out / "eval" / name, "w"), indent=1)
EOF
[[ -z ${SPLIT:-} ]] || exit 0
for c in "$out"/eval/asr-config*.json; do  # A3 entity-error; 6462 baseline at beam 5: 17.18%
  name=$(basename "$c" .json)
  epoch=${name#asr-config_epoch}  # final checkpoint has no number and is always scored
  [[ $epoch == "$name" || $epoch -ge ${EVAL_FROM:-3} ]] || continue  # ~5 min per beam-5 eval; early epochs never win
  python -m lifemate.evaluate_asr --data-root ../data --split-file ../data/split.json \
    --config "$c" --out "$out/dev_eval${name#asr-config}" --entity
done
