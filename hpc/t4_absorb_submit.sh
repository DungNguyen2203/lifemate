#!/bin/bash
# T4 #249: submit the absorb graph behind the teacher job T (run on the login node from a tree root):
#   gather (small) -> students with teacher rationales, fold + 1545, 2 seeds each (normal, adapter only) -> soups
#   -> fold soup: e2e 453 (ASR 6462) + fold 291 (ASR 7244, 66 clips unheard) ; 1545 soup: public with ASR 7244 and all
#   t4_absorb.sbatch (large, 27B KD dumps -> KD students -> soups) -> same evals/publics for the KD soups
#   baseline now: soup of final v5 B's fold seeds (8326 + 8504) on fold 291 with ASR 7244.
# Usage: T=8656 ASR_ALL=runs/asr_ft_8662 T3_RUNS="runs/e2e_8507 ..." bash src/hpc/t4_absorb_submit.sh
set -euo pipefail
: "${T:?teacher job id}" "${ASR_ALL:?all-data ASR run}"
RAT=runs/rft27b_$T/rationales.json
TR="--parsable --chdir=$PWD --export=ALL -p normal --qos=mig2-35 --gres=gpu:2g.35gb:1 --cpus-per-task=8 --mem=64G"
EV="--parsable --chdir=$PWD --export=ALL -p normal --qos=mig2-35 --gres=gpu:2g.35gb:1 --cpus-per-task=4 --mem=40G --time=01:45:00"
SM="--parsable --chdir=$PWD --export=ALL -p small --qos=mig1-18 --gres=gpu:1g.18gb:1 --cpus-per-task=4 --mem=40G"
R4="--config configs/llm-qwen35-4b-think0.json --rationales ../$RAT --rationale-max-step 0 --think-max-step 0 --target-format xml --prompt-version v3 --epochs 2 --lr 2e-4 --noisy-fraction 0.7 --rename-prob 0.3 --shuffle-tools --drop-app-prob 0.3 --recovery-prob 0.15 --transcripts ../data/crossfit_transcripts.json ../runs/asr_dev_v2/transcripts.json --no-merge"
EVB="LIFEMATE_FLA=1 PROMPT=v3 LLM_BASE_CONFIG=runs/e2e_8264/llm.json"
PUBB="LIFEMATE_FLA=1 PROMPT=v3 SNAPS=date,minutes,free_text,email LLM_BASE_CONFIG=src/configs/container/llm.json"
soup() { ADAPTERS="$2" ALPHA=1 LLM_BASE_CONFIG=configs/llm-qwen35-4b.json sbatch $SM --time=00:30:00 ${1:+-d $1} -J DungNguyen2203_249_$3 src/hpc/wise_ft.sbatch; }
evals() {  # $1 dep, $2 llm run, $3 name
  echo -n " $(env $EVB ASR_RUN=runs/asr_ft_6462 IDS=data/app_holdout10_rest453/split.json LLM_RUN=$2 sbatch $EV -d $1 -J DungNguyen2203_249_$3-453 src/hpc/e2e_dev.sbatch)"
  echo -n " $(env $EVB ASR_RUN=runs/asr_ft_7244 IDS=data/app_holdout10/split.json LLM_RUN=$2 sbatch $EV -d $1 -J DungNguyen2203_249_$3-f291 src/hpc/e2e_dev.sbatch)"; }
publics() {
  for asr in runs/asr_ft_7244 $ASR_ALL; do
    echo -n " $(env $PUBB ASR_RUN=$asr LLM_RUN=$2 sbatch --parsable --chdir=$PWD --export=ALL --time=03:00:00 -d $1 -J DungNguyen2203_249_$3-pub${asr##*_} src/hpc/public_run.sbatch)"
  done; }
runs=""; for r in ${T3_RUNS:-}; do runs="$runs ../$r"; done
G=$(sbatch $SM --time=00:30:00 -d afterany:$T -J DungNguyen2203_249_rft27b-gather --output=$PWD/logs/rft27b_%j.out --error=$PWD/logs/rft27b_%j.err \
  --wrap "bash -c 'source src/hpc/env.sh && cd src && R=\$(for d in ../runs/e2e_${T}_s*; do [ -s \$d/eval.json ] && echo \$d; done; for d in$runs; do [ -s \$d/eval.json ] && echo \$d; done; true) && mkdir -p ../runs/rft27b_$T && python training/rft_rationales.py --data-root ../data --runs \$R --base ../runs/synth_7910/rationales.json --out ../$RAT'")
L=$(T=$T sbatch --parsable --chdir=$PWD --export=ALL -d afterany:$T -p large --qos=mig3-71 --gres=gpu:3g.71gb:1 --cpus-per-task=16 --mem=112G --time=72:00:00 -J DungNguyen2203_249_t4-absorb src/hpc/t4_absorb.sbatch)
echo "gather $G large $L"
for set in fold:../data/app_holdout10/split.json:03:30:00 all:../data/split_all.json:05:00:00; do
  name=${set%%:*} rest=${set#*:}; split=${rest%%:*} time=${rest#*:}
  a=$(SPLIT=$split sbatch $TR --time=$time -d afterok:$G -J DungNguyen2203_249_${name}rft-20261027 src/hpc/planner_train.sbatch $R4 --seed 20261027)
  b=$(SPLIT=$split sbatch $TR --time=$time -d afterok:$G -J DungNguyen2203_249_${name}rft-20261028 src/hpc/planner_train.sbatch $R4 --seed 20261028)
  s=$(soup afterok:$a:$b "runs/planner_$a/adapter runs/planner_$b/adapter" ${name}rftsoup)
  echo -n "$name rft $a $b soup $s ->"
  if [[ $name == fold ]]; then evals afterok:$s runs/wise_$s foldrftsoup; evals afterok:$L runs/wise_${L}_foldrftkdsoup foldrftkdsoup
  else publics afterok:$s runs/wise_$s allrftsoup; publics afterok:$L runs/wise_${L}_allrftkdsoup allrftkdsoup; fi
  echo
done
B=$(soup "" "runs/planner_8326/adapter runs/planner_8504/adapter" t0soup-fold-base)
echo "baseline soup $B -> $(env $EVB ASR_RUN=runs/asr_ft_7244 IDS=data/app_holdout10/split.json LLM_RUN=runs/wise_$B sbatch $EV -d afterok:$B -J DungNguyen2203_249_t0soup-f291 src/hpc/e2e_dev.sbatch)"
