#!/bin/bash
#SBATCH --job-name=lifemate_profile
#SBATCH --account=uit
#SBATCH --partition=small
#SBATCH --qos=mig1-18
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=00:30:00
#SBATCH --gres=gpu:1g.18gb:1
#SBATCH --output=/datastore/%u/lifemate/logs/profile_%j.out
#SBATCH --error=/datastore/%u/lifemate/logs/profile_%j.err
set -euo pipefail
source src/hpc/env.sh
export HF_HUB_OFFLINE=1
cd src
python hpc/generate_profile.py ../data/train/train.jsonl
