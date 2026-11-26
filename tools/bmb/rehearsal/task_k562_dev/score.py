import numpy as np


def score(df, answers_dir):
    ctrl = np.log1p(np.load(answers_dir / "control_mean.npy"))
    p = np.log1p(np.stack(df["expr"])) - ctrl  # predicted delta in log space
    y = np.stack(df["delta_true"])
    rs, aes = [], []
    for a, b in zip(p, y):
        m = np.isfinite(b)
        if m.sum() < 100 or a[m].std() == 0 or b[m].std() == 0:
            continue
        rs.append(np.corrcoef(a[m], b[m])[0, 1])
        aes.append(np.abs(a[m] - b[m]).mean())
    return {
        "pearson_mean": float(np.mean(rs)) if rs else None,
        "mae": min(float(np.mean(aes)) if aes else 50.0, 50.0),
    }
