# Robustesses : sont-elles liées ?

Projet HDDL, groupe 13 (IMG5).

But : étudier si la robustesse aux corruptions et la robustesse adversariale
d'un réseau sont liées, en partant de modèles de base pré-entraînés puis
fine-tunés avec différentes augmentations, et en comparant leurs spectres
de Fourier.

## Organisation

- `src/` : code commun (données, modèles, augmentations, attaques, entraînement, spectres)
- `pretrain.py` : pré-entraînement d'un modèle de base
- `finetune.py` : fine-tuning d'un modèle de base avec une augmentation
- `evaluate.py` : évaluation (précision propre, corruptions, attaques) et spectres
- `spectra_corruptions.py` : spectres des corruptions
- `run_all.sh` : lance toute la suite d'expériences
- `notebooks/` : vérification des données, recherche du learning rate, vue du pipeline
- `splits/` : indices de validation fixés
- `docs/pipeline_explication.pdf` : le pipeline expliqué en détail (figures, suite du projet, pistes d'interprétation)

## Ordre d'exécution

```bash
pip install -r requirements.txt
python -m src.data          # télécharge les datasets et crée les splits
python pretrain.py --seed 0
# puis notebooks/01_lr_search.ipynb pour choisir le learning rate
nohup bash run_all.sh &
```
