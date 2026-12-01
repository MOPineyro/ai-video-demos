#!/usr/bin/env python3
"""Tiny 2D DDPM (Ho et al., 2020) on a two-moons dataset.

Intended as a slide-ready, CPU-friendly toy: trains in well under a minute,
then writes figures of the data, the forward noising process, generated
samples, and a few denoising trajectories.

Forward process:  x_t = sqrt(ᾱ_t) x_0 + sqrt(1 - ᾱ_t) ε
Training loss:    L = ||ε - ε_θ(x_t, t)||²
Sampling:         ancestral DDPM step
  x_{t-1} = 1/sqrt(α_t) * (x_t - (1-α_t)/sqrt(1-ᾱ_t) * ε_θ) + σ_t z
"""

from pathlib import Path

import matplotlib.pyplot as plt
import torch
import torch.nn as nn

OUT = Path(__file__).resolve().parent
DEVICE = torch.device("cpu")
T = 100
N_POINTS = 2000
STEPS = 4000
BATCH = 256
SEED = 0

torch.manual_seed(SEED)

# --- data: two moons --------------------------------------------------------
def two_moons(n: int, noise: float = 0.08) -> torch.Tensor:
    n2 = n // 2
    th = torch.linspace(0, torch.pi, n2)
    a = torch.stack([torch.cos(th), torch.sin(th)], 1)
    b = torch.stack([1 - torch.cos(th), 1 - torch.sin(th) - 0.5], 1)
    x = torch.cat([a, b], 0)
    x = x + noise * torch.randn_like(x)
    return x[torch.randperm(n)]


# --- DDPM schedule (linear β) ----------------------------------------------
betas = torch.linspace(1e-4, 0.02, T, device=DEVICE)
alphas = 1.0 - betas
alpha_bars = torch.cumprod(alphas, 0)


def q_sample(x0: torch.Tensor, t: torch.Tensor, eps: torch.Tensor) -> torch.Tensor:
    ab = alpha_bars[t].unsqueeze(-1)
    return ab.sqrt() * x0 + (1.0 - ab).sqrt() * eps


# --- ε_θ: tiny MLP, timestep as a scalar in [0, 1] --------------------------
def timestep_embed(t: torch.Tensor, dim: int = 16) -> torch.Tensor:
    """Sinusoidal timestep features, as in Vaswani et al. / DDPM."""
    half = dim // 2
    freqs = torch.exp(-torch.arange(half, device=t.device) * (torch.log(torch.tensor(10000.0)) / (half - 1)))
    ang = t.float().unsqueeze(-1) * freqs
    return torch.cat([ang.sin(), ang.cos()], -1)


class EpsNet(nn.Module):
    def __init__(self, hidden: int = 128, tdim: int = 16):
        super().__init__()
        self.tdim = tdim
        self.net = nn.Sequential(
            nn.Linear(2 + tdim, hidden), nn.SiLU(),
            nn.Linear(hidden, hidden), nn.SiLU(),
            nn.Linear(hidden, hidden), nn.SiLU(),
            nn.Linear(hidden, 2),
        )

    def forward(self, x: torch.Tensor, t: torch.Tensor) -> torch.Tensor:
        return self.net(torch.cat([x, timestep_embed(t, self.tdim)], -1))


# --- ancestral DDPM sampler -------------------------------------------------
@torch.no_grad()
def sample(model: nn.Module, n: int, traj: bool = False):
    x = torch.randn(n, 2, device=DEVICE)
    path = [x.clone()] if traj else None
    for t in reversed(range(T)):
        tbat = torch.full((n,), t, device=DEVICE, dtype=torch.long)
        eps = model(x, tbat)
        ab, a, b = alpha_bars[t], alphas[t], betas[t]
        mean = (x - (1 - a) / (1 - ab).sqrt() * eps) / a.sqrt()
        if t > 0:
            x = mean + b.sqrt() * torch.randn_like(x)
        else:
            x = mean
        if traj:
            path.append(x.clone())
    return (x, torch.stack(path)) if traj else x


# --- plot helpers -----------------------------------------------------------
LIM = (-2.2, 2.8, -1.4, 2.0)
COLORS = {"data": "#1f4e79", "noise": "#c44e52", "gen": "#2a9d8f", "path": "#e9c46a"}


def style(ax, title):
    ax.set_xlim(LIM[0], LIM[1])
    ax.set_ylim(LIM[2], LIM[3])
    ax.set_aspect("equal")
    ax.set_title(title, fontsize=12)
    ax.tick_params(labelsize=8)
    ax.set_facecolor("#f7f7f5")
    ax.grid(True, alpha=0.25, linewidth=0.5)


def scatter(ax, x, c, s=6, a=0.7, **kw):
    ax.scatter(x[:, 0], x[:, 1], s=s, c=c, alpha=a, linewidths=0, **kw)


def save(fig, name):
    p = OUT / name
    fig.savefig(p, dpi=160, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("wrote", p)


def main():
    data = two_moons(N_POINTS).to(DEVICE)

    fig, ax = plt.subplots(figsize=(5.2, 4.4))
    scatter(ax, data, COLORS["data"], s=8)
    style(ax, r"Training data $x_0$ (two moons)")
    save(fig, "fig_data.png")

    fig, axes = plt.subplots(1, 5, figsize=(13.5, 3.0))
    # Pick t so the injected-noise scale sqrt(1-ᾱ_t) increases gradually.
    targets = torch.tensor([0.0, 0.10, 0.22, 0.45, 0.99])
    sigma = (1.0 - alpha_bars).sqrt().cpu()
    ts = [int((sigma - s).abs().argmin()) for s in targets]
    for ax, t in zip(axes, ts):
        tbat = torch.full((N_POINTS,), t, dtype=torch.long)
        xt = q_sample(data, tbat, torch.randn_like(data))
        scatter(ax, xt, COLORS["noise"] if t else COLORS["data"], s=5, a=0.65)
        style(ax, rf"$t={t}$" + (r"  ($x_0$)" if t == 0 else r"  ($x_t$)"))
    fig.suptitle(r"Forward process  $q(x_t\mid x_0)$  — moons dissolve into noise", fontsize=13, y=1.05)
    fig.tight_layout()
    save(fig, "fig_noised.png")

    model = EpsNet().to(DEVICE)
    opt = torch.optim.Adam(model.parameters(), lr=2e-3)
    model.train()
    for step in range(STEPS):
        idx = torch.randint(0, N_POINTS, (BATCH,))
        x0 = data[idx]
        t = torch.randint(0, T, (BATCH,), device=DEVICE)
        eps = torch.randn_like(x0)
        xt = q_sample(x0, t, eps)
        loss = ((eps - model(xt, t)) ** 2).mean()
        opt.zero_grad()
        loss.backward()
        opt.step()
        if step == 0 or (step + 1) % 500 == 0:
            print(f"step {step+1:4d}/{STEPS}  loss={loss.item():.4f}")

    model.eval()
    gen = sample(model, N_POINTS)
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 4.4))
    scatter(axes[0], data, COLORS["data"], s=8)
    style(axes[0], r"Real data $x_0$")
    scatter(axes[1], gen, COLORS["gen"], s=8)
    style(axes[1], r"Generated samples $\hat x_0$")
    fig.suptitle("After training, ancestral sampling recovers the moons", fontsize=13, y=1.02)
    fig.tight_layout()
    save(fig, "fig_samples.png")

    n_cloud, n_traj = 400, 16
    cloud, path_cloud = sample(model, n_cloud, traj=True)
    _, path = sample(model, n_traj, traj=True)  # path[0] is t=T (noise); path[T] is t=0
    frames = [0, T // 4, T // 2, 3 * T // 4, T]
    labels = [rf"$t={T}$  (noise)", rf"$t={3*T//4}$", rf"$t={T//2}$", rf"$t={T//4}$", r"$t=0$  (sample)"]
    fig, axes = plt.subplots(1, 5, figsize=(13.5, 3.0))
    for ax, i, lab in zip(axes, frames, labels):
        scatter(ax, data, "#cccccc", s=4, a=0.35, zorder=0)
        scatter(ax, path_cloud[i], COLORS["gen"], s=10, a=0.75, zorder=2)
        style(ax, lab)
    fig.suptitle(r"Reverse process  $p_\theta(x_{t-1}\mid x_t)$  — noise becomes moons", fontsize=13, y=1.05)
    fig.tight_layout()
    save(fig, "fig_denoise_steps.png")

    fig, ax = plt.subplots(figsize=(5.6, 4.6))
    scatter(ax, data, "#d0d0d0", s=6, a=0.45, zorder=0)
    p = path.cpu()
    # Early steps are a noisy random walk; emphasize the structured second half.
    mid = T // 2
    for i in range(n_traj):
        ax.plot(p[: mid + 1, i, 0], p[: mid + 1, i, 1], color=COLORS["path"], lw=0.6, alpha=0.25, zorder=1)
        ax.plot(p[mid:, i, 0], p[mid:, i, 1], color=COLORS["path"], lw=1.1, alpha=0.9, zorder=2)
    scatter(ax, p[0], COLORS["noise"], s=18, a=0.9, zorder=3, label=r"$x_T$ (start)")
    scatter(ax, p[-1], COLORS["gen"], s=26, a=0.95, zorder=4, label=r"$\hat x_0$ (end)")
    style(ax, "Denoising trajectories")
    ax.legend(frameon=False, fontsize=9, loc="upper right")
    save(fig, "fig_trajectory.png")
    print("done.")


if __name__ == "__main__":
    main()
