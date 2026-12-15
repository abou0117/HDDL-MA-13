import os

import numpy as np
import torch

from src.augmentations import AUGS
from src.data import C_DIR, CORRUPTIONS, get_cifar10c, get_test, get_train_val, get_val_perturbed
from src.spectra import spectrum_entries

N_IMAGES = 2000  # assez pour une moyenne stable


def main():
    os.makedirs("spectres", exist_ok=True)

    # 1. augmentations d'entraînement : val perturbée (seed fixe) - val propre, mêmes images
    _, val_loader = get_train_val("clean", num_workers=0)
    clean_val = torch.stack([val_loader.dataset[i][0] for i in range(N_IMAGES)])
    spectra = {}
    for aug in AUGS:
        if aug in ("clean", "pgd"):
            continue  # pas de perturbation fixe (pgd dépend du modèle : voir evaluate.py)
        x_pert = get_val_perturbed(aug).dataset.tensors[0][:N_IMAGES]
        spectra.update(spectrum_entries(aug, x_pert - clean_val))
    np.savez("spectres/augmentations.npz", **spectra)
    print(f"{len(spectra)} clés -> spectres/augmentations.npz")

    # 2. CIFAR-10-C : image corrompue - image de test propre (même ordre que le test)
    if not os.path.exists(os.path.join(C_DIR, "labels.npy")):
        print("CIFAR-10-C absent : spectres/corruptions.npz non créé")
        return
    test_set = get_test(num_workers=0).dataset
    clean_test = torch.stack([test_set[i][0] for i in range(N_IMAGES)])
    spectra = {}
    for corruption in CORRUPTIONS:
        for severity in range(1, 6):
            x_c = get_cifar10c(corruption, severity).dataset.tensors[0][:N_IMAGES]
            spectra.update(spectrum_entries(f"{corruption}_s{severity}", x_c - clean_test))
    np.savez("spectres/corruptions.npz", **spectra)
    print(f"{len(spectra)} clés -> spectres/corruptions.npz")


if __name__ == "__main__":
    main()
