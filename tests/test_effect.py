"""Golden tests for the shipped effect recipe.

The recipe moved out of the Modal runner precisely so a silent numeric
regression fails here instead of showing up as a slightly different metric two
containers later. The digest test at the bottom is the contract: if it changes,
the change is a recipe change and needs a receipt.
"""

import hashlib

import numpy as np
from kytos.models.effect import build_effect, null_effect, sign_agreement


def _digest(vec) -> str:
    return hashlib.sha256(np.ascontiguousarray(vec, dtype=np.float64).tobytes()).hexdigest()


def test_sign_agreement_is_source_level_not_sample_level():
    # votes count sources; n_voting is on a sample scale and must not enter
    pos = np.array([5.0, 3.0, 0.0, 1.0])
    neg = np.array([0.0, 2.0, 0.0, 0.0])
    agree, n_sig = sign_agreement(pos, neg)
    assert n_sig.tolist() == [5.0, 5.0, 0.0, 1.0]
    assert agree.tolist() == [1.0, 0.6, 0.0, 1.0]


def test_null_effect_is_flat_control():
    assert null_effect(4).tolist() == [0.0, 0.0, 0.0, 0.0]


def test_dense_effect_is_a_scaled_copy():
    lfc = np.array([0.5, -0.25, np.nan, 0.0])
    eff = build_effect(lfc, amplitude=4.0)
    assert np.isnan(eff[2])  # uncovered genes pass through untouched
    assert eff[0] == 2.0 and eff[1] == -1.0 and eff[3] == 0.0


def test_gamma_sharpens_the_weight():
    lfc = np.array([1.0, 1.0])
    dp = np.array([0.9, 0.2])
    g1 = build_effect(lfc, de_prob=dp, gamma=1.0)
    g3 = build_effect(lfc, de_prob=dp, gamma=3.0)
    # the low-confidence gene is suppressed much harder than the confident one
    assert g3[1] / g1[1] < g3[0] / g1[0]


def test_top_k_preserves_total_mass_and_count():
    lfc = np.array([3.0, -2.0, 1.0, -0.5, 0.0])
    full = build_effect(lfc, de_prob=np.ones(5), amplitude=1.0)
    cut = build_effect(lfc, de_prob=np.ones(5), amplitude=1.0, top_k=2)
    assert int(np.count_nonzero(cut)) == 2
    assert np.isclose(np.abs(cut).sum(), np.abs(full).sum())
    # the two largest magnitudes survive
    assert cut[0] != 0.0 and cut[1] != 0.0


def test_agreement_gate_drops_contested_genes():
    lfc = np.array([1.0, 1.0, 1.0])
    agree = np.array([1.0, 0.5, 1.0])
    n_sig = np.array([3.0, 2.0, 4.0])
    eff = build_effect(lfc, de_prob=np.ones(3), agree=agree, n_sig=n_sig, agr_min=0.9)
    assert eff[1] == 0.0
    assert eff[0] != 0.0 and eff[2] != 0.0


def test_all_contested_returns_none():
    lfc = np.array([1.0, 1.0])
    agree = np.array([0.5, 0.5])
    n_sig = np.array([2.0, 2.0])
    assert build_effect(lfc, de_prob=np.ones(2), agree=agree, n_sig=n_sig, agr_min=0.9) is None


def test_min_sig_requires_corroboration():
    lfc = np.array([1.0, 1.0])
    agree = np.array([1.0, 1.0])
    n_sig = np.array([1.0, 2.0])
    eff = build_effect(lfc, de_prob=np.ones(2), agree=agree, n_sig=n_sig, agr_min=0.9, min_sig=2)
    assert eff[0] == 0.0 and eff[1] != 0.0


def test_nan_never_enters_mass_or_output():
    # the k212 bug: NaN is "uncovered", not zero, and must not poison the rescale
    lfc = np.array([2.0, np.nan, -1.0, np.nan])
    eff = build_effect(lfc, de_prob=np.ones(4), amplitude=1.0, top_k=2)
    assert np.isfinite(eff).all()
    assert np.isclose(np.abs(eff).sum(), 3.0)  # mass of the finite row is kept


def test_rank_by_agreement_changes_the_kept_set():
    lfc = np.array([1.0, 2.0])
    agree = np.array([1.0, 0.3])
    plain = build_effect(lfc, de_prob=np.ones(2), top_k=1, amplitude=1.0)
    ranked = build_effect(
        lfc,
        de_prob=np.ones(2),
        agree=agree,
        n_sig=np.array([2.0, 2.0]),
        top_k=1,
        rank_by_agr=True,
        amplitude=1.0,
    )
    assert plain[1] != 0.0  # magnitude ranks the larger effect first
    assert ranked[0] != 0.0  # agreement outranks it


def test_golden_recipe_digest():
    """Any change here is a recipe change and needs a receipt."""
    rng = np.random.default_rng(11)
    lfc = rng.normal(0.0, 0.4, 64)
    lfc[[3, 17, 40]] = np.nan
    dp = rng.uniform(0.0, 1.0, 64)
    pos = rng.integers(0, 4, 64).astype(np.float64)
    neg = rng.integers(0, 4, 64).astype(np.float64)
    agree, n_sig = sign_agreement(pos, neg)

    shipped = build_effect(
        lfc, de_prob=dp, agree=agree, n_sig=n_sig, amplitude=4.0, gamma=1.0, top_k=20
    )
    assert shipped is not None
    assert np.isfinite(shipped).all()
    assert _digest(shipped) == "f8c7f92b4f3604a181172e67604ec6672e956f6e952fcfaaca8c706d95ef416a"
