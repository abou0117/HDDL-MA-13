#!/bin/bash
# Lance tout le pipeline : pretrain, puis finetune des 6 modèles, puis évaluation, pour 2 seeds.
# Depuis projet-robustesse/, dans l'environnement python du projet :
#   machine de labo (Linux) : nohup bash run_all.sh &
#   Mac : nohup caffeinate -i bash run_all.sh &
# Autre python : PY=/chemin/vers/python bash run_all.sh
# Un run est considéré fini quand son configs/<nom>.json existe (écrit à la fin de fit).
# Un run coupé reprend tout seul depuis checkpoints/<nom>_last.pt.

PY=${PY:-python}
ARCH=resnet18
AUGS="clean gaussian_noise gaussian_blur contrast_brightness pgd fog"
LOG=logs/run_all.log
mkdir -p logs
set -e

model_name() {
  case $1 in
    clean) echo M0 ;; gaussian_noise) echo M1 ;; gaussian_blur) echo M2 ;;
    contrast_brightness) echo M3 ;; pgd) echo M4 ;; fog) echo M5 ;;
  esac
}

# spectres des perturbations qui ne dépendent pas du modèle (augmentations, CIFAR-10-C)
# ceux des attaques sont écrits par evaluate.py dans spectres/<modèle>_s<seed>.npz
if [ ! -f spectres/augmentations.npz ] || [ ! -f spectres/corruptions.npz ]; then
  echo "$(date) spectres augmentations / corruptions" >> $LOG
  $PY -u spectra_corruptions.py >> $LOG 2>&1
fi

for SEED in 0 1; do
  if [ ! -f configs/pretrain_s$SEED.json ]; then
    echo "$(date) pretrain seed $SEED" >> $LOG
    $PY -u pretrain.py --arch $ARCH --seed $SEED >> $LOG 2>&1
  fi

  for AUG in $AUGS; do
    M=$(model_name $AUG)
    if [ ! -f configs/${M}_s$SEED.json ]; then
      echo "$(date) finetune $M ($AUG) seed $SEED" >> $LOG
      $PY -u finetune.py --arch $ARCH --aug $AUG --seed $SEED >> $LOG 2>&1
    fi
    if [ ! -f results/${M}_s$SEED.csv ]; then
      echo "$(date) evaluate $M seed $SEED" >> $LOG
      $PY -u evaluate.py --arch $ARCH --model $M --seed $SEED >> $LOG 2>&1
    fi
  done
done
echo "$(date) fini" >> $LOG
