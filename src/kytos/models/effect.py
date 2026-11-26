"""The shipped effect recipe, as testable code rather than runner internals.

Everything the engine asserts about a target passes through here: the L2
head's `de_prob` weight, the evidence exponent `gamma`, the cross-source sign
gate, and the mass-preserving sparsification. Keeping it in the library means a
numeric regression is caught by a golden test instead of by comparing printed
metrics from two containers days apart.

Conventions that matter (learned the hard way, see experiments/k212):

- `NaN` in a store row means *uncovered*, not zero. It must never enter a mass
  or a ranking, or it silently voids the whole effect.
- The effect vector is a log-space delta on the union gene axis
  (`log1p` CPM deltas), consumed by
  :func:`kytos.models.dual_moment.desired_mean_from_effects`.
- Sparsification is *mass preserving*: the kept genes are rescaled so
  `sum(|effect|)` is unchanged. Total perturbation magnitude is held fixed while
  the number of genes carrying it falls — deliberately not the k206 hard-zero
  interface, which removed the effect entirely.
"""

from __future__ import annotations

import numpy as np

NAN = np.nan


def sign_agreement(votes_pos: np.ndarray, votes_neg: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Cross-source sign unanimity and corroboration count.

    `votes_pos`/`votes_neg` count **sources** that called a gene significant with
    that sign (`|z| > 1.96` in the L1 store). They are *not* on the same scale as
    `n_voting`, which accumulates each source's **sample** count — dividing one
    by the other reads ~0.002 everywhere and is a units error.

    Returns ``(agree, n_sig)`` where `agree` is the majority fraction among the
    voting sources and `n_sig` is how many sources voted at all.
    """
    pos = np.asarray(votes_pos, dtype=np.float64)
    neg = np.asarray(votes_neg, dtype=np.float64)
    n_sig = pos + neg
    agree = np.where(n_sig > 0, np.maximum(pos, neg) / np.maximum(n_sig, 1.0), 0.0)
    return agree, n_sig


def build_effect(
    lfc: np.ndarray,
    *,
    de_prob: np.ndarray | None = None,
    agree: np.ndarray | None = None,
    n_sig: np.ndarray | None = None,
    amplitude: float = 1.0,
    gamma: float = 1.0,
    top_k: int = 0,
    agr_min: float = 0.0,
    min_sig: int = 1,
    rank_by_agr: bool = False,
) -> np.ndarray | None:
    """Per-gene effect for one target on the union gene axis.

    Args:
        lfc: the store row (`lfc_hat`), NaN where uncovered.
        de_prob: L2 head's per-gene probability, when the weighted interface is
            in use. Clipped to [0, 1] and non-finite entries zeroed.
        agree: cross-source sign unanimity, from :func:`sign_agreement`.
        n_sig: number of sources that voted, from :func:`sign_agreement`.
        amplitude: scalar on the effect (the count-domain operating point).
        gamma: exponent on `de_prob`; 1.0 is the k206 interface.
        top_k: keep only the `k` best-evidenced genes; 0 disables.
        agr_min: drop genes whose voting sources agree less than this; 0
            disables. `0.9` means "unanimous among significant sources".
        min_sig: drop genes with fewer than this many voting sources.
        rank_by_agr: rank the `top_k` cut by `agree * |effect|` instead of
            `|effect|`.

    Returns:
        The effect vector, or ``None`` when the row carries no usable effect.
    """
    v = np.asarray(lfc, dtype=np.float64)
    if de_prob is not None:
        dp = np.asarray(de_prob, dtype=np.float64)
        dp = np.where(np.isfinite(dp), np.clip(dp, 0.0, 1.0), 0.0)
        v = v * (dp**gamma)

    if agr_min > 0.0 or min_sig > 1:
        if agree is None or n_sig is None:
            raise ValueError("agr_min/min_sig need the agreement arrays")
        a = np.asarray(agree, dtype=np.float64)
        n = np.asarray(n_sig, dtype=np.float64)
        contested = (a < agr_min) | (n < min_sig)
        if contested.all():
            return None
        v = np.where(contested, 0.0, v)

    if top_k or agr_min > 0.0 or min_sig > 1:
        finite = np.isfinite(v)
        mass = np.abs(np.where(finite, v, 0.0)).sum()
        if mass <= 0:
            return None
        keep = np.flatnonzero(finite & (v != 0.0))
        if top_k and top_k < keep.size:
            weight = np.abs(v[keep])
            if rank_by_agr:
                if agree is None:
                    raise ValueError("rank_by_agr needs the agreement array")
                weight = weight * np.asarray(agree, dtype=np.float64)[keep]
            keep = keep[np.argsort(-weight)[:top_k]]
        sparse = np.zeros_like(v)
        sparse[keep] = v[keep]
        kept = np.abs(sparse).sum()
        if kept <= 0:
            return None
        sparse *= mass / kept
        v = sparse

    return amplitude * v


def null_effect(n_genes: int, amplitude: float = 1.0) -> np.ndarray:
    """The `context_mean` floor arm: no target information at all."""
    return np.zeros(int(n_genes), dtype=np.float64)
