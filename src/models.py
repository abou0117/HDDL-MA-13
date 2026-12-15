import torch
import torch.nn as nn
from torchvision.models import resnet18

CIFAR_MEAN = (0.4914, 0.4822, 0.4465)
CIFAR_STD = (0.2470, 0.2435, 0.2616)


class Normalize(nn.Module):
    def __init__(self, mean=CIFAR_MEAN, std=CIFAR_STD):
        super().__init__()
        self.register_buffer("mean", torch.tensor(mean).view(1, 3, 1, 1))
        self.register_buffer("std", torch.tensor(std).view(1, 3, 1, 1))

    def forward(self, x):
        return (x - self.mean) / self.std


def resnet18_cifar(num_classes=10):
    net = resnet18(weights=None, num_classes=num_classes)
    net.conv1 = nn.Conv2d(3, 64, kernel_size=3, stride=1, padding=1, bias=False)
    net.maxpool = nn.Identity()
    return nn.Sequential(Normalize(), net)


ARCHS = {"resnet18": resnet18_cifar}


def build_model(arch, num_classes=10):
    if arch not in ARCHS:
        raise ValueError(f"arch inconnue : {arch}. Choix : {list(ARCHS)}")
    return ARCHS[arch](num_classes)


def load_model(arch, path, device):
    model = build_model(arch)
    model.load_state_dict(torch.load(path, map_location=device))
    return model.to(device)


def count_params(model):
    return sum(p.numel() for p in model.parameters() if p.requires_grad)
