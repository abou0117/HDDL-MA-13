import torch
import torch.nn.functional as F


def fgsm(model, x, y, eps):
    was_training = model.training
    model.eval()
    x = x.clone().detach().requires_grad_(True)
    loss = F.cross_entropy(model(x), y)
    grad, = torch.autograd.grad(loss, x)
    model.train(was_training)
    return (x + eps * grad.sign()).clamp(0, 1).detach()


def pgd(model, x, y, eps, alpha, n_steps, random_start=True, seed=None):
    was_training = model.training
    model.eval()
    x = x.detach()
    x_adv = x.clone()
    if random_start:
        gen = None
        if seed is not None:
            gen = torch.Generator(device=x.device)
            gen.manual_seed(seed)
        noise = torch.empty_like(x).uniform_(-eps, eps, generator=gen)
        x_adv = (x_adv + noise).clamp(0, 1)
    for _ in range(n_steps):
        x_adv.requires_grad_(True)
        loss = F.cross_entropy(model(x_adv), y)
        grad, = torch.autograd.grad(loss, x_adv)
        x_adv = x_adv.detach() + alpha * grad.sign()
        x_adv = torch.min(torch.max(x_adv, x - eps), x + eps).clamp(0, 1)
    model.train(was_training)
    return x_adv.detach()


def pgd_on_fraction(model, x, y, eps, alpha, n_steps, p=0.5):
    mask = torch.rand(len(x), device=x.device) < p
    x_out = x.clone()
    if mask.any():
        x_out[mask] = pgd(model, x[mask], y[mask], eps, alpha, n_steps)
    return x_out

