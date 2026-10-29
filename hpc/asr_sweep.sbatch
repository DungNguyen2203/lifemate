#!/bin/bash
# #120: lower ASR entity-error/WER with decoding and averaging only (no training), scored like A2.
# Every variant is a dev291 eval with --entity of RUN's checkpoint; ranked by entity-error, then WER.
# VARIANTS (space separated): beam<N>  |  prompt<N> (context prompt, whole-sample, beam N)  |
#   avg<a>-<b>... (average checkpoint_epoch<a>.. and "f" = final checkpoint, beam 5)
# Submit: RUN=runs/asr_ft_7244 VARIANTS="beam5 beam8 beam10 prompt5 avg5-f avg4-5-f" \
#         sbatch --chdir=/datastore/$USER/lifemate --export=ALL -J <user>_<issue>_asr-sweep src/hpc/asr_sweep.sbatch
#SBATCH --job-name=lifemate_asr_sweep
#SBATCH --account=uit
#SBATCH --partition=small
#SBATCH --qos=mig1-18
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=06:00:00
#SBATCH --gres=gpu:1g.18gb:1
#SBATCH --output=/datastore/%u/lifemate/logs/asr_sweep_%j.out
#SBATCH --error=/datastore/%u/lifemate/logs/asr_sweep_%j.err

set -euo pipefail
[[ -n "${SLURM_JOB_ID:-}" && -f "${RUN:-}/asr-config.json" && -n "${VARIANTS:-}" ]] \
  || { echo 'BLOCKED: run inside Slurm with RUN=<asr run dir>, VARIANTS' >&2; exit 2; }
source src/hpc/env.sh
export HF_HUB_OFFLINE=1 PYTHONPATH=$PWD/src/src
run=$(realpath "$RUN")
out=$PWD/runs/asr_sweep_$SLURM_JOB_ID
mkdir -p "$out"
cd src
evals=()
for v in $VARIANTS; do
  repo=$run/checkpoint beams=5 prompt=false whole=()
  case $v in
    beam*) beams=${v#beam} ;;
    prompt*) beams=${v#prompt}; prompt=true; whole=(--whole-sample) ;;
    avg*)
      ckpts=()
      IFS=- read -ra parts <<< "${v#avg}"
      for p in "${parts[@]}"; do [[ $p == f ]] && ckpts+=("$run/checkpoint") || ckpts+=("$run/checkpoint_epoch$p"); done
      repo=$out/$v.ckpt
      python training/average_asr.py --checkpoints "${ckpts[@]}" --out "$repo" ;;
    *) echo "unknown variant $v" >&2; exit 2 ;;
  esac
  python - "$run/asr-config.json" "$out/$v.json" "$repo" "$beams" "$prompt" <<'PY'
import json, sys
c = json.load(open(sys.argv[1])); c.update(repo=sys.argv[3], num_beams=int(sys.argv[4]), context_prompt=sys.argv[5] == "true")
json.dump(c, open(sys.argv[2], "w"), indent=1)
PY
  python -m lifemate.evaluate_asr --data-root ../data --split-file ../data/split.json --config "$out/$v.json" \
    --out "$out/$v" --entity "${whole[@]}"
  evals+=("$out/$v")
done
python training/compare_asr.py --rank "${evals[@]}" | tee "$out/rank.json"
