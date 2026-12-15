import csv
import json
import os
import random
import time

import numpy as np
import torch
import torch.nn as nn
import torchvision


def get_device():
    if torch.cuda.is_available():
        return torch.device("cuda")
    if torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


def set_seed(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def train_epoch(model, loader, optimizer, device, scaler=None, attack_fn=None):
    """Une epoch d'entraînement : renvoie (loss, accuracy) moyennes."""
    criterion = nn.CrossEntropyLoss()
    use_amp = scaler is not None
    model.train()
    running_loss, correct, n = 0.0, 0, 0
    for x, y in loader:
        x, y = x.to(device), y.to(device)
        if attack_fn is not None:
            x = attack_fn(model, x, y)  # M4 : une partie du batch est remplacée par des images PGD

        optimizer.zero_grad(set_to_none=True)
        with torch.autocast(device_type=device.type, enabled=use_amp):
            logits = model(x)
            loss = criterion(logits, y)
        if use_amp:
            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()
        else:
            loss.backward()
            optimizer.step()

        running_loss += loss.item() * x.size(0)
        correct += (logits.argmax(1) == y).sum().item()
        n += x.size(0)
    return running_loss / n, correct / n


def evaluate(model, loader, device, attack_fn=None, max_images=None):
    """Accuracy sur un loader, éventuellement après une attaque."""
    model.eval()
    correct, n = 0, 0
    for x, y in loader:
        x, y = x.to(device), y.to(device)
        if attack_fn is not None:
            x = attack_fn(model, x, y)  # l'attaque a besoin des gradients, donc hors no_grad
        with torch.no_grad():
            correct += (model(x).argmax(1) == y).sum().item()
        n += x.size(0)
        if max_images is not None and n >= max_images:
            break
    return correct / n


def fit(model, train_loader, val_loader, epochs, lr, device, run_name, best_path,
        attack_fn=None, val_attack_fn=None, clean_val_loader=None, weight_decay=5e-4,
        resume=True, ckpt_dir="checkpoints", log_dir="logs", config_dir="configs",
        extra_config=None, verbose=True):
    """Entraîne model et garde les poids de la meilleure epoch (val_acc).

    val_loader + val_attack_fn : validation qui sert à choisir best.pt
    clean_val_loader           : validation propre, juste pour suivre (si None : val_loader)
    """
    for d in (ckpt_dir, log_dir, config_dir, os.path.dirname(best_path)):
        if d:
            os.makedirs(d, exist_ok=True)
    last_path = os.path.join(ckpt_dir, f"{run_name}_last.pt")
    log_path = os.path.join(log_dir, f"{run_name}.csv")

    optimizer = torch.optim.SGD(model.parameters(), lr=lr, momentum=0.9, weight_decay=weight_decay)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs)
    scaler = torch.amp.GradScaler("cuda") if device.type == "cuda" else None  # AMP seulement sur GPU nvidia

    history = {"loss": [], "accuracy": [], "val_accuracy": [], "val_clean_accuracy": [], "lr": []}
    start_epoch, best_acc, best_epoch = 0, -1.0, -1

    # reprise d'un entraînement coupé
    if resume and os.path.exists(last_path):
        ckpt = torch.load(last_path, map_location=device, weights_only=False)
        model.load_state_dict(ckpt["model"])
        optimizer.load_state_dict(ckpt["optimizer"])
        scheduler.load_state_dict(ckpt["scheduler"])
        start_epoch, best_acc, best_epoch = ckpt["epoch"] + 1, ckpt["best_acc"], ckpt["best_epoch"]
        history = ckpt["history"]
        print(f"reprise de {last_path} à l'epoch {start_epoch + 1}")
    else:
        with open(log_path, "w", newline="") as f:
            csv.writer(f).writerow(["epoch", "train_loss", "train_acc", "val_acc",
                                    "val_clean_acc", "lr", "seconds"])

    for epoch in range(start_epoch, epochs):
        t0 = time.time()
        current_lr = optimizer.param_groups[0]["lr"]
        loss, acc = train_epoch(model, train_loader, optimizer, device, scaler, attack_fn)
        scheduler.step()

        val_acc = evaluate(model, val_loader, device, val_attack_fn)
        if clean_val_loader is not None:
            val_clean_acc = evaluate(model, clean_val_loader, device)
        elif val_attack_fn is None:
            val_clean_acc = val_acc
        else:
            val_clean_acc = evaluate(model, val_loader, device)
        seconds = time.time() - t0

        for key, value in zip(history, (loss, acc, val_acc, val_clean_acc, current_lr)):
            history[key].append(value)
        with open(log_path, "a", newline="") as f:
            csv.writer(f).writerow([epoch + 1, f"{loss:.4f}", f"{acc:.4f}", f"{val_acc:.4f}",
                                    f"{val_clean_acc:.4f}", f"{current_lr:.5f}", f"{seconds:.1f}"])

        # best.pt : uniquement les poids, à chaque amélioration stricte
        if val_acc > best_acc:
            best_acc, best_epoch = val_acc, epoch + 1
            torch.save(model.state_dict(), best_path)

        # last.pt : tout ce qu'il faut pour reprendre
        torch.save({"model": model.state_dict(), "optimizer": optimizer.state_dict(),
                    "scheduler": scheduler.state_dict(), "epoch": epoch, "best_acc": best_acc,
                    "best_epoch": best_epoch, "history": history}, last_path)

        if verbose:
            print(f"Epoch {epoch + 1:3d}/{epochs} - {seconds:5.1f}s - loss: {loss:.4f} - acc: {acc:.4f}"
                  f" - val_acc: {val_acc:.4f} - val_clean_acc: {val_clean_acc:.4f} - lr: {current_lr:.4f}")

    # on repart des meilleurs poids, comme restore_best_weights dans le TP
    model.load_state_dict(torch.load(best_path, map_location=device))

    config = {"run_name": run_name, "best_path": best_path, "epochs": epochs, "lr": lr,
              "weight_decay": weight_decay, "batch_size": train_loader.batch_size,
              "n_train": len(train_loader.dataset), "best_epoch": best_epoch,
              "best_val_acc": best_acc, "torch": torch.__version__,
              "torchvision": torchvision.__version__, "device": device.type}
    config.update(extra_config or {})
    with open(os.path.join(config_dir, f"{run_name}.json"), "w") as f:
        json.dump(config, f, indent=2)
    return history
