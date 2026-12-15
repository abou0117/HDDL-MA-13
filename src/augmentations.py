import torch
import torch.nn as nn
import torch.nn.functional as F
from torchvision.transforms import v2

AUGS = ("clean", "gaussian_noise", "gaussian_blur", "contrast_brightness", "fog", "pgd")
MODEL_NAMES = {"clean": "M0", "gaussian_noise": "M1", "gaussian_blur": "M2",
               "contrast_brightness": "M3", "pgd": "M4", "fog": "M5"}


class RandomGaussianNoise(nn.Module):
    def __init__(self, sigma_max=0.15):
        super().__init__()
        self.sigma_max = sigma_max

    def forward(self, x):
        sigma = torch.rand(1).item() * self.sigma_max
        return (x + sigma * torch.randn_like(x)).clamp(0, 1)


class RandomFog(nn.Module):
    def __init__(self, strength_max=0.6, grid=4):
        super().__init__()
        self.strength_max = strength_max
        self.grid = grid

    def forward(self, x):
        a = torch.rand(1).item() * self.strength_max
        field = torch.rand(1, 1, self.grid, self.grid)
        haze = F.interpolate(field, size=x.shape[-2:], mode="bicubic", align_corners=False)[0]
        haze = (haze - haze.min()) / (haze.max() - haze.min() + 1e-8)
        haze = 0.6 + 0.4 * haze
        return ((1 - a) * x + a * haze).clamp(0, 1)


def make_perturbation(aug):
    if aug in ("clean", "pgd"):
        return None
    if aug == "gaussian_noise":
        return RandomGaussianNoise(sigma_max=0.15)
    if aug == "gaussian_blur":
        return v2.GaussianBlur(kernel_size=5, sigma=(0.1, 2.0))
    if aug == "contrast_brightness":
        return v2.ColorJitter(brightness=(0.5, 1.5), contrast=(0.2, 1.5))
    if aug == "fog":
        return RandomFog(strength_max=0.6)
    raise ValueError(f"augmentation inconnue : {aug}. Choix : {AUGS}")


def get_eval_transform():
    return v2.Compose([v2.ToImage(), v2.ToDtype(torch.float32, scale=True)])


def get_train_transform(aug, p=0.5):
    steps = [
        v2.ToImage(),
        v2.ToDtype(torch.float32, scale=True),
        v2.RandomCrop(32, padding=4),
        v2.RandomHorizontalFlip(),
    ]
    pert = make_perturbation(aug)
    if pert is not None:
        steps.append(v2.RandomApply([pert], p=p))
    return v2.Compose(steps)
