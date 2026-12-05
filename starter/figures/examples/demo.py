"""Illustrative example with simulated data: Pearson's r and Spearman's rho on the same forty points.

The points come from a fixed random seed; they show the method and measure nothing. To try the example, copy this
file to figures/demo.py and demo-scene.js to js/episodes/figures-demo.js, then run

    python3 figures/render.py demo

and add the three script tags listed in demo-scene.js to index.html (guide/python-figures.md, section 5).
Needs numpy, pandas, matplotlib, seaborn and Pillow.
"""
import numpy as np
import pandas as pd
import seaborn as sns

import vlk_figures as V
from vlk_figures import num, tr

SEED, N = 7, 40
STATES = {
    "line": ("Прямая", "Straight line"),
    "curve": ("Монотонная кривая", "Monotone curve"),
    "outlier": ("Прямая и один выброс", "Straight line and one outlier"),
}


def sample(kind):
    """x and y for one state; every state starts from the same seed, so the points differ only by the rule."""
    rng = np.random.default_rng(SEED)
    x = np.sort(rng.uniform(0, 3, N))
    noise = rng.normal(0, 0.35, N)
    if kind == "curve":
        return x, np.exp(1.6 * x) / 12 + 0.1 * noise
    y = x + noise
    if kind == "outlier":
        y = np.where(np.arange(N) == N - 1, -4.0, y)
    return x, y


def coefficients(x, y):
    ranks = pd.Series(x).rank().to_numpy(), pd.Series(y).rank().to_numpy()
    return float(np.corrcoef(x, y)[0, 1]), float(np.corrcoef(*ranks)[0, 1])


def pair(kind):
    """Left: the points with seaborn's least-squares line; right: the same points as ranks."""
    x, y = sample(kind)
    r, rho = coefficients(x, y)
    fig, (a, b) = V.figure(V.SLOT, ncols=2)
    sns.regplot(x=x, y=y, ax=a, ci=None, scatter_kws={"s": 18})
    a.set(title=f"r = {num(r)}", xlabel="x", ylabel="y")
    b.scatter(pd.Series(x).rank(), pd.Series(y).rank(), s=18)
    b.set(title=f"ρ = {num(rho)}", xlabel=tr("ранг x", "rank of x"), ylabel=tr("ранг y", "rank of y"))
    fig.suptitle(tr(*STATES[kind]))
    fig.tight_layout()
    return fig


def cloud():
    """The points of the first state without axes or words: one image serves every language."""
    x, y = sample("line")
    fig, ax = V.figure(V.SLOT)
    ax.scatter(x, y, s=18)
    ax.set_axis_off()
    return fig


def render(saver):
    saver.render("cloud", cloud, neutral=True)
    for kind in STATES:
        r, rho = coefficients(*sample(kind))
        saver.render(kind, lambda kind=kind: pair(kind), info={"r": round(r, 4), "rho": round(rho, 4)})
    return {"n": N, "seed": SEED}
