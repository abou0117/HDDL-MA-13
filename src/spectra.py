import numpy as np
import torch

HF_RADIUS = 8  # au-delà du rayon 8 (sur 16) on parle de hautes fréquences


def mean_spectrum(delta):
    """delta (N, 3, 32, 32) -> carte 32x32 de |FFT2| moyenne, fréquence nulle au centre."""
    amp = torch.fft.fftshift(torch.fft.fft2(delta.float().cpu()), dim=(-2, -1)).abs()
    return amp.mean(dim=(0, 1)).numpy()


def _radius(size=32):
    # distance de chaque case au centre (fréquence nulle) de la carte
    coords = np.arange(size) - size // 2
    return np.sqrt(coords[:, None] ** 2 + coords[None, :] ** 2)


def radial_profile(spec_map):
    """Moyenne de la carte sur les anneaux de rayon entier 0 à 16."""
    r = np.round(_radius(spec_map.shape[0])).astype(int)
    return np.array([spec_map[r == k].mean() for k in range(spec_map.shape[0] // 2 + 1)])


def high_freq_share(spec_map):
    """Part de l'énergie (amplitude au carré) au-delà de HF_RADIUS."""
    energy = spec_map ** 2
    return float(energy[_radius(spec_map.shape[0]) > HF_RADIUS].sum() / energy.sum())


def spectrum_entries(prefix, delta):
    """Les 3 clés sauvegardées dans les .npz pour une perturbation."""
    spec_map = mean_spectrum(delta)
    return {f"{prefix}_map": spec_map, f"{prefix}_radial": radial_profile(spec_map),
            f"{prefix}_hf": np.array(high_freq_share(spec_map))}
