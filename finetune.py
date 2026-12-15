import argparse
import json
import os

import torch

from src.attacks import pgd, pgd_on_fraction
from src.augmentations import AUGS, MODEL_NAMES
from src.data import get_train_val, get_val_perturbed
from src.models import build_model
from src.train import fit, get_device, set_seed

EPS = 8 / 255
ALPHA = 2 / 255
N_STEPS = 10


def default_lr():
    # lr choisi dans notebooks/01_lr_search.ipynb, sinon 0.01
    if os.path.exists("configs/finetune.json"):
        with open("configs/finetune.json") as f:
            return json.load(f)["lr"]
    return 0.01


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--arch", default="resnet18")
    parser.add_argument("--aug", required=True, choices=AUGS)
    parser.add_argument("--init", default=None, help="checkpoint de départ (défaut : M_<arch>_s<seed>.pt)")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--epochs", type=int, default=30)
    parser.add_argument("--lr", type=float, default=None)
    parser.add_argument("--batch_size", type=int, default=128)
    parser.add_argument("--subset", type=int, default=None, help="nb d'images de train (tests rapides)")
    parser.add_argument("--num_workers", type=int, default=4)
    args = parser.parse_args()
    if args.init is None:
        args.init = f"checkpoints/M_{args.arch}_s{args.seed}.pt"
    if args.lr is None:
        args.lr = default_lr()

    set_seed(args.seed)
    device = get_device()
    name = f"{MODEL_NAMES[args.aug]}_s{args.seed}"
    print(f"device : {device} | {name} ({args.aug}) depuis {args.init} | lr {args.lr}")

    # on part du modèle pré-entraîné
    model = build_model(args.arch).to(device)
    model.load_state_dict(torch.load(args.init, map_location=device))

    train_loader, clean_val_loader = get_train_val(args.aug, args.batch_size, num_workers=args.num_workers,
                                                   n_train=args.subset)

    # attaque pendant l'entraînement et validation selon le modèle
    attack_fn, val_attack_fn, val_loader = None, None, clean_val_loader
    if args.aug == "pgd":
        attack_fn = lambda m, x, y: pgd_on_fraction(m, x, y, EPS, ALPHA, N_STEPS, p=0.5)
        val_attack_fn = lambda m, x, y: pgd(m, x, y, EPS, ALPHA, N_STEPS, seed=0)
        criterion = "val_pgd10_acc"
    elif args.aug == "clean":
        criterion = "val_clean_acc"
    else:
        val_loader = get_val_perturbed(args.aug)  # validation perturbée, la même à chaque epoch
        criterion = f"val_{args.aug}_acc"

    fit(model, train_loader, val_loader, args.epochs, args.lr, device,
        run_name=name, best_path=f"checkpoints/{name}.pt",
        attack_fn=attack_fn, val_attack_fn=val_attack_fn, clean_val_loader=clean_val_loader,
        extra_config={"args": vars(args), "model": MODEL_NAMES[args.aug], "criterion": criterion})


if __name__ == "__main__":
    main()
