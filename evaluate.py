import argparse
import os

import numpy as np
import pandas as pd
import torch
from torch.utils.data import DataLoader, Subset

from src.attacks import fgsm, pgd
from src.data import C_DIR, CORRUPTIONS, get_cifar10_1, get_cifar10c, get_test
from src.models import load_model
from src.spectra import spectrum_entries
from src.train import evaluate, get_device

EPS_LEVELS = [1 / 255, 2 / 255, 4 / 255, 8 / 255]  # severity 1 à 4
PGD_STEPS = 20

FAMILIES = {
    "high_add": ["gaussian_noise", "shot_noise", "impulse_noise", "speckle_noise"],
    "high_remove": ["gaussian_blur", "defocus_blur", "glass_blur", "motion_blur", "zoom_blur",
                    "pixelate", "jpeg_compression"],
    "low": ["fog", "contrast", "brightness", "saturate"],
    "mixed": ["frost", "snow", "spatter", "elastic_transform"],
    "adversarial": ["fgsm", "pgd"],
    "clean": ["clean"],
    "shift": ["cifar10.1"],
}
FAMILY_OF = {p: fam for fam, perts in FAMILIES.items() for p in perts}

# perturbations vues à l'entraînement par chaque modèle
SEEN = {"M0": [], "M1": ["gaussian_noise"], "M2": ["gaussian_blur"], "M3": ["contrast", "brightness"],
        "M4": ["pgd"], "M5": ["fog"]}


def evaluate_model(model, arch, name, seed, device, n_attack=1000, skip_c=False):
    """Renvoie (DataFrame avec une ligne par perturbation x sévérité, spectres des attaques)."""
    rows = []

    def add(perturbation, severity, acc, eps=0.0, n_steps=0):
        rows.append({"arch": arch, "model": name, "seed": seed, "perturbation": perturbation,
                     "family": FAMILY_OF[perturbation], "severity": severity, "eps": round(eps, 5),
                     "n_steps": n_steps, "accuracy": acc,
                     "seen_in_training": int(perturbation in SEEN.get(name, []))})

    # 1. test propre
    test_loader = get_test(num_workers=0)
    add("clean", 0, evaluate(model, test_loader, device))

    # 2. CIFAR-10-C : 19 corruptions x 5 sévérités
    if skip_c or not os.path.exists(os.path.join(C_DIR, "labels.npy")):
        print("CIFAR-10-C ignoré (absent ou --skip-c)")
    else:
        for corruption in CORRUPTIONS:
            for severity in range(1, 6):
                add(corruption, severity, evaluate(model, get_cifar10c(corruption, severity), device))
            print(f"  {corruption} ok")

    # 3. CIFAR-10.1 : changement de distribution
    add("cifar10.1", 0, evaluate(model, get_cifar10_1(), device))

    # 4. attaques, sur les mêmes n_attack premières images de test pour tous les modèles
    attack_loader = DataLoader(Subset(test_loader.dataset, range(n_attack)), batch_size=250)
    spectra = {}
    for severity, eps in enumerate(EPS_LEVELS, start=1):
        attacks = {"fgsm": (lambda m, x, y: fgsm(m, x, y, eps), 1),
                   "pgd": (lambda m, x, y: pgd(m, x, y, eps, alpha=eps / 4, n_steps=PGD_STEPS, seed=0),
                           PGD_STEPS)}
        for attack_name, (attack, n_steps) in attacks.items():
            deltas = []

            def attack_fn(m, x, y):
                x_adv = attack(m, x, y)
                deltas.append((x_adv - x).cpu())  # on garde la perturbation pour son spectre
                return x_adv

            add(attack_name, severity, evaluate(model, attack_loader, device, attack_fn), eps, n_steps)
            spectra.update(spectrum_entries(f"{attack_name}_eps{eps * 255:.0f}", torch.cat(deltas)))
        print(f"  attaques eps={eps * 255:.0f}/255 ok")

    return pd.DataFrame(rows), spectra


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--arch", default="resnet18")
    parser.add_argument("--model", required=True, help="M0 à M5")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--n_attack", type=int, default=1000)
    parser.add_argument("--skip-c", action="store_true")
    args = parser.parse_args()

    device = get_device()
    name = f"{args.model}_s{args.seed}"
    model = load_model(args.arch, f"checkpoints/{name}.pt", device).eval()
    print(f"évaluation de {name} sur {device}")

    df, spectra = evaluate_model(model, args.arch, args.model, args.seed, device, args.n_attack, args.skip_c)
    os.makedirs("results", exist_ok=True)
    os.makedirs("spectres", exist_ok=True)
    df.to_csv(f"results/{name}.csv", index=False)
    np.savez(f"spectres/{name}.npz", **spectra)
    print(f"{len(df)} lignes -> results/{name}.csv | spectres des attaques -> spectres/{name}.npz")
    print(df[df.family.isin(["clean", "shift", "adversarial"])][["perturbation", "severity", "accuracy"]]
          .to_string(index=False))


if __name__ == "__main__":
    main()
