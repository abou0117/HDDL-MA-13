import argparse
import os
import tarfile
import urllib.request

import numpy as np
import torch
from torch.utils.data import DataLoader, Subset, TensorDataset
from torchvision.datasets import CIFAR10

from src.augmentations import get_eval_transform, get_train_transform, make_perturbation

ROOT = "data"
SPLIT_PATH = "splits/val_idx.npy"
C_DIR = "data/CIFAR-10-C"
V101_DIR = "data/CIFAR-10.1"
C_URL = "https://zenodo.org/records/2535967/files/CIFAR-10-C.tar?download=1"
V101_URLS = [
    "https://github.com/modestyachts/CIFAR-10.1/raw/master/datasets/cifar10.1_v6_data.npy",
    "https://github.com/modestyachts/CIFAR-10.1/raw/master/datasets/cifar10.1_v6_labels.npy",
]
N_VAL_PER_CLASS = 500

CORRUPTIONS = [
    "gaussian_noise", "shot_noise", "impulse_noise", "defocus_blur", "glass_blur",
    "motion_blur", "zoom_blur", "snow", "frost", "fog", "brightness", "contrast",
    "elastic_transform", "pixelate", "jpeg_compression",
    "speckle_noise", "gaussian_blur", "spatter", "saturate",
]


def _to_float(x_uint8):
    return torch.from_numpy(np.ascontiguousarray(x_uint8)).permute(0, 3, 1, 2).float() / 255


def get_train_val(aug="clean", batch_size=128, root=ROOT, split_path=SPLIT_PATH,
                  num_workers=4, p=0.5, n_train=None):
    val_idx = np.load(split_path)
    train_idx = np.setdiff1d(np.arange(50000), val_idx)[:n_train]
    train_set = Subset(CIFAR10(root, train=True, transform=get_train_transform(aug, p)), train_idx)
    val_set = Subset(CIFAR10(root, train=True, transform=get_eval_transform()), val_idx)
    train_loader = DataLoader(train_set, batch_size, shuffle=True, drop_last=True,
                              num_workers=num_workers, pin_memory=torch.cuda.is_available(),
                              persistent_workers=num_workers > 0)  # workers lancés une seule fois
    val_loader = DataLoader(val_set, batch_size, shuffle=False)  # pas d'augmentation : pas besoin de workers
    return train_loader, val_loader


def get_val_perturbed(aug, batch_size=500, root=ROOT, split_path=SPLIT_PATH, seed=0):
    pert = make_perturbation(aug)
    if pert is None:
        return None
    val_idx = np.load(split_path)
    val_set = Subset(CIFAR10(root, train=True, transform=get_eval_transform()), val_idx)
    with torch.random.fork_rng():
        torch.manual_seed(seed)
        x = torch.stack([pert(img) for img, _ in val_set])
    y = torch.tensor([label for _, label in val_set])
    return DataLoader(TensorDataset(x, y), batch_size, shuffle=False)


def get_test(batch_size=500, root=ROOT, num_workers=4):
    test_set = CIFAR10(root, train=False, transform=get_eval_transform())
    return DataLoader(test_set, batch_size, shuffle=False, num_workers=num_workers)


def get_cifar10c(corruption, severity, batch_size=500, c_dir=C_DIR):
    start, end = (severity - 1) * 10000, severity * 10000
    x = np.load(f"{c_dir}/{corruption}.npy", mmap_mode="r")[start:end]
    y = np.load(f"{c_dir}/labels.npy")[start:end]
    dataset = TensorDataset(_to_float(x), torch.from_numpy(y).long())
    return DataLoader(dataset, batch_size, shuffle=False)


def get_cifar10_1(batch_size=500, v101_dir=V101_DIR):
    x = np.load(f"{v101_dir}/cifar10.1_v6_data.npy")
    y = np.load(f"{v101_dir}/cifar10.1_v6_labels.npy")
    dataset = TensorDataset(_to_float(x), torch.from_numpy(y).long())
    return DataLoader(dataset, batch_size, shuffle=False)


def make_split(root=ROOT, seed=0, out=SPLIT_PATH):
    labels = np.array(CIFAR10(root, train=True, download=True).targets)
    rng = np.random.default_rng(seed)
    val_idx = []
    for c in range(10):
        idx_c = np.where(labels == c)[0]
        val_idx.extend(rng.choice(idx_c, N_VAL_PER_CLASS, replace=False))
    val_idx = np.sort(np.array(val_idx))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    np.save(out, val_idx)
    return val_idx


def _download(url, dest):
    if os.path.exists(dest):
        return
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    print(f"téléchargement : {url}")
    urllib.request.urlretrieve(url, dest + ".part")
    os.replace(dest + ".part", dest)


def prepare_data(root=ROOT, seed=0, with_c=True, with_v101=True):
    CIFAR10(root, train=False, download=True)
    if not os.path.exists(SPLIT_PATH):
        make_split(root, seed)
        print(f"split de validation créé : {SPLIT_PATH}")
    if with_v101:
        for url in V101_URLS:
            _download(url, os.path.join(V101_DIR, os.path.basename(url)))
    if with_c and not os.path.exists(os.path.join(C_DIR, "labels.npy")):
        tar_path = os.path.join(root, "CIFAR-10-C.tar")
        _download(C_URL, tar_path)
        with tarfile.open(tar_path) as tar:
            tar.extractall(root, filter="data")
        os.remove(tar_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=ROOT)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--skip-c", action="store_true")
    parser.add_argument("--skip-v101", action="store_true")
    args = parser.parse_args()
    prepare_data(args.root, args.seed, not args.skip_c, not args.skip_v101)
