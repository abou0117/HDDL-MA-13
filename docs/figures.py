"""Figures du document docs/pipeline_explication.pdf.

À lancer depuis projet-robustesse/ :  python docs/figures.py
Besoin de numpy et matplotlib seulement (pas de torch). Lit data/cifar-10-batches-py
et spectres/augmentations.npz s'ils existent.
"""
import os
import pickle

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

OUT = "docs/figures"
os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "savefig.dpi": 200, "savefig.bbox": "tight"})

C = {"data": "#4C78A8", "train": "#F58518", "eval": "#54A24B", "ana": "#B279A2",
     "grey": "#9D9D9D", "high_add": "#E45756", "high_remove": "#F58518", "low": "#4C78A8",
     "mixed": "#9D755D", "adversarial": "#B279A2", "shift": "#54A24B", "clean": "#333333"}


def box(ax, x, y, w, h, text, color, fs=9, alpha=0.18, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc=color, ec=color, alpha=alpha, lw=0))
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc="none", ec=color, lw=1.5))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
            fontweight="bold" if bold else "normal", wrap=True)


def arrow(ax, p, q, color="#555555", style="-|>", lw=1.4, ls="-"):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=12, color=color, lw=lw,
                                 linestyle=ls, shrinkA=2, shrinkB=2))


# ---------------------------------------------------------------- 1. vue d'ensemble
def fig_pipeline():
    fig, ax = plt.subplots(figsize=(11, 6.5))
    ax.set_xlim(0, 11); ax.set_ylim(-0.4, 6.2); ax.axis("off")

    box(ax, 0.1, 4.6, 2.2, 1.3, "CIFAR-10\n50 000 train / 10 000 test\n32×32×3, 10 classes", C["data"])
    box(ax, 0.1, 2.9, 2.2, 1.2, "split fixe\n45 000 train\n5 000 val (500/classe)", C["data"])
    arrow(ax, (1.2, 4.6), (1.2, 4.1))

    box(ax, 2.9, 2.9, 2.0, 1.2, "pretrain.py\nResNet-18 de zéro\n200 epochs, lr 0.1\ncrop + flip", C["train"])
    arrow(ax, (2.3, 3.5), (2.9, 3.5))
    box(ax, 2.9, 1.3, 2.0, 1.0, "M_resnet18_s<seed>.pt\nmodèle de base", C["train"], fs=8.5)
    arrow(ax, (3.9, 2.9), (3.9, 2.3))

    names = ["M0  propre", "M1  bruit gaussien", "M2  flou gaussien", "M3  contraste/lumin.",
             "M4  PGD (adversarial)", "M5  brouillard"]
    for i, n in enumerate(names):
        y = 5.3 - i * 0.82
        box(ax, 5.6, y, 2.2, 0.62, n, C["train"], fs=8.5)
        arrow(ax, (4.9, 1.8), (5.6, y + 0.31), color="#bbbbbb", lw=1)
    ax.text(6.7, 5.98, "finetune.py : 30 epochs, augmentation p = 0.5", ha="center", fontsize=8.5,
            style="italic")

    box(ax, 8.4, 3.2, 2.5, 2.7, "evaluate.py\n\n• test propre\n• CIFAR-10-C\n  19 corr. × 5 sév.\n"
        "• CIFAR-10.1\n• FGSM, PGD-20\n  ε = 1, 2, 4, 8 /255", C["eval"], fs=8.5)
    for i in range(6):
        arrow(ax, (7.8, 5.3 - i * 0.82 + 0.31), (8.4, 4.55), color="#bbbbbb", lw=1)

    box(ax, 8.4, 1.55, 2.5, 1.15, "results/M<k>_s<seed>.csv\n105 lignes / modèle\n→ results.csv (12 runs)",
        C["eval"], fs=8.5)
    arrow(ax, (9.65, 3.2), (9.65, 2.7))
    box(ax, 8.4, 0.1, 2.5, 1.05, "analyse + interprétation\n(02_pipeline.ipynb, rapport)", C["ana"], fs=8.5,
        bold=True)
    arrow(ax, (9.65, 1.55), (9.65, 1.15))

    box(ax, 0.1, 0.35, 4.8, 0.75, "spectra_corruptions.py → spectres/augmentations.npz, corruptions.npz\n"
        "evaluate.py → spectres/M<k>_s<seed>.npz (spectre des attaques)", C["ana"], fs=8)
    arrow(ax, (4.9, 0.72), (8.4, 0.62), color=C["ana"], ls="--")
    ax.text(5.5, -0.3, "tout le pipeline × 2 seeds (0 et 1) = 2 pretrains + 12 finetunes + 12 évaluations",
            fontsize=8.5, ha="left", color="#444444")
    fig.savefig(f"{OUT}/01_pipeline.png"); plt.close(fig)


# ---------------------------------------------------------------- 2. calendrier de calcul
def fig_schedule():
    fig, ax = plt.subplots(figsize=(10, 2.6))
    order = ["pretrain s0", "M0", "M1", "M2", "M3", "M4", "M5", "pretrain s1", "M0 ", "M1 ", "M2 ", "M3 ",
             "M4 ", "M5 "]
    # durées relatives (unités arbitraires) : pretrain 200 ep, finetune 30 ep, M4 ~ 6x plus cher (PGD-10 sur la moitié du batch)
    dur = [200, 30, 30, 30, 30, 30 * 6, 30] * 2
    start = 0
    for i, (n, d) in enumerate(zip(order, dur)):
        col = C["train"] if "pretrain" in n else (C["adversarial"] if n.strip() == "M4" else C["data"])
        ax.barh(0, d, left=start, color=col, edgecolor="white")
        if d >= 30:
            ax.text(start + d / 2, 0, n.strip(), ha="center", va="center", fontsize=7.5, color="white",
                    rotation=0 if d > 60 else 90)
        start += d
    ax.set_yticks([]); ax.set_xlabel("temps (en « epochs propres » équivalentes, ordre de grandeur)")
    ax.set_title("run_all.sh : ordre des runs (seed 0 puis seed 1). M4 coûte bien plus cher à cause de PGD.",
                 fontsize=9.5)
    ax.spines["left"].set_visible(False)
    fig.savefig(f"{OUT}/02_schedule.png"); plt.close(fig)


# ---------------------------------------------------------------- 3. composition des 105 tests
def fig_tests():
    fams = {"high_add": ["gaussian_noise", "shot_noise", "impulse_noise", "speckle_noise"],
            "high_remove": ["gaussian_blur", "defocus_blur", "glass_blur", "motion_blur", "zoom_blur",
                            "pixelate", "jpeg_compression"],
            "low": ["fog", "contrast", "brightness", "saturate"],
            "mixed": ["frost", "snow", "spatter", "elastic_transform"]}
    fig, ax = plt.subplots(figsize=(10, 4.3))
    y = 0
    labels = []
    for fam, perts in fams.items():
        for p in perts:
            ax.barh(y, 5, color=C[fam])
            labels.append(p); y += 1
    ax.barh(y, 4, color=C["adversarial"]); labels.append("fgsm"); y += 1
    ax.barh(y, 4, color=C["adversarial"]); labels.append("pgd (20 pas)"); y += 1
    ax.barh(y, 1, color=C["shift"]); labels.append("cifar10.1"); y += 1
    ax.barh(y, 1, color=C["clean"]); labels.append("clean"); y += 1
    ax.set_yticks(range(len(labels)), labels, fontsize=7.5)
    ax.invert_yaxis()
    ax.set_xlabel("nombre de lignes dans le CSV (sévérités)")
    handles = [plt.Rectangle((0, 0), 1, 1, color=C[f]) for f in
               ["high_add", "high_remove", "low", "mixed", "adversarial", "shift", "clean"]]
    ax.legend(handles, ["high_add (bruits : ajoutent des HF)", "high_remove (flous, JPEG : retirent des HF)",
                        "low (global : brouillard, contraste…)", "mixed", "adversarial",
                        "shift (nouvelles photos)", "clean"], fontsize=7.5, loc="lower right")
    ax.set_title("Les 105 tests par modèle : 1 + 19×5 + 1 + 2×4", fontsize=10)
    fig.savefig(f"{OUT}/03_tests.png"); plt.close(fig)


# ---------------------------------------------------------------- 4. Fourier sur une vraie image
def load_cifar_test(n=10):
    path = "data/cifar-10-batches-py/test_batch"
    if not os.path.exists(path):
        return None
    with open(path, "rb") as f:
        d = pickle.load(f, encoding="bytes")
    return d[b"data"][:n].reshape(-1, 3, 32, 32).transpose(0, 2, 3, 1) / 255.0


def fig_fourier():
    imgs = load_cifar_test()
    if imgs is None:
        print("CIFAR-10 absent : figure Fourier sautée"); return
    img = imgs[1]  # bateau
    gray = img.mean(-1)
    F = np.fft.fftshift(np.fft.fft2(img, axes=(0, 1)), axes=(0, 1))
    c = np.arange(32) - 16
    r = np.sqrt(c[:, None] ** 2 + c[None, :] ** 2)
    low = np.real(np.fft.ifft2(np.fft.ifftshift(F * (r <= 8)[..., None], axes=(0, 1)), axes=(0, 1)))
    high = img - low
    fig, axes = plt.subplots(1, 4, figsize=(12, 3.4))
    axes[0].imshow(img); axes[0].set_title("image", fontsize=9)
    amp = np.abs(np.fft.fftshift(np.fft.fft2(gray)))
    im = axes[1].imshow(np.log(amp + 1e-3), cmap="magma")
    axes[1].add_patch(plt.Circle((16, 16), 8, fill=False, color="cyan", lw=1.5, ls="--"))
    axes[1].set_title("log |FFT| (centre = fréq. 0)\ncercle : rayon 8", fontsize=9)
    axes[2].imshow(np.clip(low, 0, 1)); axes[2].set_title("basses fréquences (r ≤ 8)\nformes, couleurs", fontsize=9)
    axes[3].imshow(np.clip(high * 3 + 0.5, 0, 1)); axes[3].set_title("hautes fréquences (r > 8)\ncontours, texture (×3)", fontsize=9)
    for a in axes:
        a.axis("off")
    fig.savefig(f"{OUT}/04_fourier.png"); plt.close(fig)


# ---------------------------------------------------------------- 5. spectres réels des augmentations
def fig_aug_spectra():
    path = "spectres/augmentations.npz"
    if not os.path.exists(path):
        print("spectres/augmentations.npz absent"); return
    s = dict(np.load(path))
    keys = ["gaussian_noise", "gaussian_blur", "contrast_brightness", "fog"]
    cols = [C["high_add"], C["high_remove"], C["low"], "#72B7B2"]
    fig = plt.figure(figsize=(11, 5.2))
    gs = fig.add_gridspec(2, 4, height_ratios=[1, 1.15], hspace=0.45)
    for j, k in enumerate(keys):
        ax = fig.add_subplot(gs[0, j])
        ax.imshow(np.log(s[f"{k}_map"] + 1e-6), cmap="magma")
        ax.add_patch(plt.Circle((16, 16), 8, fill=False, color="cyan", lw=1, ls="--"))
        ax.set_title(f"{k}\nhf = {float(s[f'{k}_hf']):.2f}", fontsize=9)
        ax.axis("off")
    ax = fig.add_subplot(gs[1, :])
    for k, col in zip(keys, cols):
        prof = s[f"{k}_radial"]
        ax.plot(prof / prof.max(), marker="o", ms=3, color=col, label=k)
    ax.axvline(8, color="grey", ls="--", lw=1); ax.text(8.2, 0.9, "rayon 8 : seuil HF", fontsize=8, color="grey")
    ax.set_yscale("log"); ax.set_xlabel("rayon (0 = fréquence nulle, 16 = plus haute fréquence)")
    ax.set_ylabel("amplitude moyenne (normalisée)")
    ax.legend(fontsize=8)
    fig.suptitle("Spectres réels des 4 augmentations (spectres/augmentations.npz, 2 000 images de val)",
                 fontsize=10)
    fig.savefig(f"{OUT}/05_aug_spectra.png"); plt.close(fig)


# ---------------------------------------------------------------- 6. FGSM / PGD en 2D
def fig_pgd():
    xs = np.linspace(-1.6, 1.6, 300)
    X, Y = np.meshgrid(xs, xs)

    def loss(x, y):
        return 1.2 * x + 0.5 * y + 0.8 * np.sin(2.5 * y) * np.cos(1.5 * x) + 0.3 * x * y

    def grad(x, y, h=1e-4):
        return ((loss(x + h, y) - loss(x - h, y)) / (2 * h), (loss(x, y + h) - loss(x, y - h)) / (2 * h))

    eps, alpha = 1.0, 0.25
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.4))
    for ax, title in zip(axes, ["FGSM : 1 pas de taille ε", "PGD : plusieurs pas de taille α, projetés"]):
        ax.contourf(X, Y, loss(X, Y), levels=25, cmap="Greys", alpha=0.75)
        ax.add_patch(plt.Rectangle((-eps, -eps), 2 * eps, 2 * eps, fill=False, ec=C["eval"], lw=2))
        ax.plot(0, 0, "o", color="#1f77b4", ms=8); ax.text(0.05, -0.17, "x (image propre)", fontsize=8)
        ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
        ax.set_title(title, fontsize=10)
        ax.text(-eps, eps + 0.06, "boule L∞ : |x' − x|∞ ≤ ε", fontsize=8, color=C["eval"])
    gx, gy = grad(0, 0)
    p = (eps * np.sign(gx), eps * np.sign(gy))
    arrow(axes[0], (0, 0), p, color="#d62728", lw=2)
    axes[0].plot(*p, "s", color="#d62728")
    rng = np.random.default_rng(1)
    pt = np.array(rng.uniform(-eps, eps, 2)) * 0.6
    axes[1].plot(*pt, "x", color="#d62728"); axes[1].text(pt[0] - 0.35, pt[1] - 0.2, "départ aléatoire", fontsize=7.5)
    for _ in range(10):
        gx, gy = grad(*pt)
        new = np.clip(pt + alpha * np.sign([gx, gy]), -eps, eps)
        arrow(axes[1], tuple(pt), tuple(new), color="#d62728", lw=1.4)
        pt = new
    axes[1].plot(*pt, "s", color="#d62728")
    fig.text(0.5, 0.01, "fond : loss du modèle (plus foncé = plus grande). L'attaque cherche le point de la boule "
             "où la loss est maximale.", ha="center", fontsize=8.5)
    fig.savefig(f"{OUT}/06_pgd.png"); plt.close(fig)


# ---------------------------------------------------------------- 7. figures ILLUSTRATIVES (données inventées)
def stamp(ax):
    ax.text(0.5, 0.5, "DONNÉES FICTIVES", transform=ax.transAxes, ha="center", va="center", fontsize=26,
            color="red", alpha=0.18, rotation=25, fontweight="bold")


def fig_mock_matrix():
    models = ["M0 propre", "M1 bruit", "M2 flou", "M3 contraste", "M4 PGD", "M5 brouillard"]
    fams = ["clean", "high_add", "high_remove", "low", "mixed", "adversarial", "shift"]
    # forme attendue (Yin et al. 2019), valeurs inventées : gain en points d'accuracy vs M0
    G = np.array([[0, 0, 0, 0, 0, 0, 0],
                  [-1.5, 25, -2, -6, 3, 6, -1],
                  [-1, 8, 12, -4, 2, 2, -1],
                  [0, -1, 0, 9, 2, 0, 0],
                  [-9, 18, 5, -12, -2, 35, -6],
                  [-0.5, -3, -1, 11, 4, -1, 0]])
    fig, ax = plt.subplots(figsize=(8, 4.2))
    v = np.abs(G).max()
    im = ax.imshow(G, cmap="RdBu", vmin=-v, vmax=v)
    for i in range(G.shape[0]):
        for j in range(G.shape[1]):
            ax.text(j, i, f"{G[i, j]:+.0f}", ha="center", va="center", fontsize=8)
    ax.set_xticks(range(len(fams)), fams, rotation=30)
    ax.set_yticks(range(len(models)), models)
    ax.set_xlabel("testé sur (famille)"); ax.set_ylabel("entraîné pour")
    plt.colorbar(im, ax=ax, label="gain vs M0 (points d'accuracy)")
    ax.set_title("Exemple de matrice « entraîné pour × testé sur » (forme attendue)", fontsize=10)
    stamp(ax)
    fig.savefig(f"{OUT}/07_mock_matrix.png"); plt.close(fig)


def fig_mock_pca():
    rng = np.random.default_rng(0)
    groups = {"high_add": (2.2, 0.3, 20), "high_remove": (1.0, -0.6, 35), "low": (-2.0, 0.4, 20),
              "mixed": (0.0, 1.0, 20), "adversarial": (2.6, 1.6, 8), "shift": (-0.3, -1.4, 1)}
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    ax = axes[0]
    for g, (cx, cy, n) in groups.items():
        pts = rng.normal([cx, cy], 0.35, size=(n, 2))
        ax.scatter(pts[:, 0], pts[:, 1], color=C[g], label=g, s=22)
    ax.set_xlabel("PC1 (≈ « hautes vs basses fréquences » ?)"); ax.set_ylabel("PC2")
    ax.legend(fontsize=7.5); ax.set_title("ACP des tests (perturbation × sévérité)", fontsize=10)
    stamp(ax)
    # robustesse effective
    ax = axes[1]
    clean = rng.uniform(0.86, 0.95, 12)
    shift = 0.92 * clean - 0.07 + rng.normal(0, 0.004, 12)
    shift[8:10] += 0.02
    ax.scatter(clean, shift, color=C["shift"])
    xx = np.linspace(0.85, 0.96, 10)
    ax.plot(xx, 0.92 * xx - 0.07, color="grey", ls="--", label="tendance « linéaire » attendue")
    k = int(np.argmax(shift - (0.92 * clean - 0.07)))
    ax.annotate("au-dessus de la droite :\nrobustesse effective", (clean[k], shift[k]), (0.905, 0.735),
                arrowprops=dict(arrowstyle="->"), fontsize=8)
    ax.set_xlabel("accuracy propre (test CIFAR-10)"); ax.set_ylabel("accuracy CIFAR-10.1")
    ax.legend(fontsize=8); ax.set_title("Robustesse effective au changement de distribution", fontsize=10)
    stamp(ax)
    fig.savefig(f"{OUT}/08_mock_pca.png"); plt.close(fig)


def fig_mock_severity():
    sev = np.arange(0, 6)
    fig, ax = plt.subplots(figsize=(7, 3.6))
    curves = {"M0 propre": [94, 80, 65, 50, 38, 28], "M1 bruit": [92, 90, 87, 83, 78, 71],
              "M5 brouillard": [93.5, 81, 66, 51, 39, 29]}
    for (n, cv), col in zip(curves.items(), [C["clean"], C["high_add"], "#72B7B2"]):
        ax.plot(sev, cv, marker="o", label=n, color=col)
    ax.set_xlabel("sévérité (0 = propre)"); ax.set_ylabel("accuracy (%)")
    ax.set_title("Courbe accuracy / sévérité pour gaussian_noise", fontsize=10)
    ax.legend(fontsize=8); stamp(ax)
    fig.savefig(f"{OUT}/09_mock_severity.png"); plt.close(fig)


# ---------------------------------------------------------------- 8. feuille de route
def fig_roadmap():
    tasks = [("Lancer run_all.sh (labo, GPU)", 0, 2, C["train"]),
             ("Vérifier les 12 CSV + concaténer en results.csv", 2, 0.6, C["eval"]),
             ("Tableaux : chute, gain vs M0, matrice familles", 2.6, 1.2, C["ana"]),
             ("Corrélations, clustering, ACP des perturbations", 3.4, 1.4, C["ana"]),
             ("Spectres : familles vérifiées, spectre des attaques par modèle", 3.4, 1.4, C["ana"]),
             ("Interprétation (hypothèse fréquentielle, compromis)", 4.6, 1.4, C["ana"]),
             ("Extensions éventuelles (Fourier heat map, autre arch.)", 5.2, 1.6, C["grey"]),
             ("Rendus : notebook propre, README, executive summary", 6, 1.5, C["data"])]
    fig, ax = plt.subplots(figsize=(10, 3.6))
    for i, (t, s, d, col) in enumerate(tasks):
        ax.barh(i, d, left=s, color=col, alpha=0.85)
        ax.text(s + d + 0.05, i, t, va="center", fontsize=8)
    ax.set_yticks([]); ax.invert_yaxis(); ax.set_xlim(0, 11.5)
    ax.set_xlabel("ordre et durée relative (indicatifs)"); ax.spines["left"].set_visible(False)
    ax.set_title("Ce qui reste à faire", fontsize=10)
    fig.savefig(f"{OUT}/10_roadmap.png"); plt.close(fig)


if __name__ == "__main__":
    for f in [fig_pipeline, fig_schedule, fig_tests, fig_fourier, fig_aug_spectra, fig_pgd,
              fig_mock_matrix, fig_mock_pca, fig_mock_severity, fig_roadmap]:
        f()
        print(f.__name__, "ok")
