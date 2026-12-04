"""Reproduces the negative result on synthetic augmentation (Section VI of the paper).

Usage:  python augmentation_check.py animal_condition_class.csv
The argument is the earlier file = 871 original Kaggle rows followed by 150 AI-generated
non-emergency rows. The production system does NOT use these rows.
"""
import sys
import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold

import backend as B

N_ORIGINAL = 871
MILD = {"dullness", "eye discharge", "fatigue", "hair loss", "itching", "lesion", "limping", "restlessness",
        "scratching", "shaking head", "skin rashes", "sneezing", "tiredness", "watery eye"}


def profiles(frame):
    f = frame.copy()
    f.columns = f.columns.str.strip().str.lower()
    f = f.dropna(subset=["dangerous"])
    for c in ["dangerous"] + B.sc:
        f[c] = f[c].map(B.norm)
    f["y"] = (f["dangerous"] == "yes").astype(int)
    f["s"] = f.apply(lambda r: tuple(sorted({B.SYN.get(r[c], r[c]) for c in B.sc} - B.EMPTY)), axis=1)
    return f


def main(path):
    raw = pd.read_csv(path)
    raw["added"] = [0] * N_ORIGINAL + [1] * (len(raw) - N_ORIGINAL)
    f = profiles(raw).sort_values(["y", "added"], ascending=[False, True]).drop_duplicates("s").reset_index(drop=True)
    S, y, added = f["s"].tolist(), f["y"].values, f["added"].values
    red = np.array([any(q in s for s in t for q in B.RED_PATTERNS) for t in S])
    print(f"profiles {len(f)}: emergencies {y.sum()}, non-emergencies {(y == 0).sum()} ({added.sum()} added)")

    trivial = np.array([not set(t) <= MILD for t in S])
    print(f"One-line 'all-mild' rule: missed {((y == 1) & ~trivial).sum()}/{y.sum()}, "
          f"cleared {((y == 0) & ~trivial).sum()}/{(y == 0).sum()}")

    def cv(train_mask_extra):
        """5x5 CV over the evaluation set; optionally add the synthetic rows to every training fold."""
        ev = np.where(added == 0)[0] if train_mask_extra else np.arange(len(y))
        extra = np.where(added == 1)[0] if train_mask_extra else np.array([], int)
        miss, tn = [], []
        for sd in range(5):
            flag = np.zeros(len(y), bool)
            for tr, te in StratifiedKFold(5, shuffle=True, random_state=sd).split(ev, y[ev]):
                tr_idx = np.r_[ev[tr], extra]
                vocab = B.vocabulary([S[i] for i in ev[tr]])
                enc = B.encoder(vocab)
                m = B.make_rf().fit(enc([S[i] for i in tr_idx]), y[tr_idx])
                te_idx = ev[te]
                flag[te_idx] = (m.predict_proba(enc([S[i] for i in te_idx]))[:, 1] >= B.RISK_CUTOFF) | red[te_idx]
            miss.append(((y[ev] == 1) & ~flag[ev]).sum())
            tn.append(((y[ev] == 0) & ~flag[ev]).sum())
        return np.mean(miss), np.mean(tn), (y[ev] == 1).sum(), (y[ev] == 0).sum()

    m, t, p, n = cv(False)
    print(f"RF + rules, CV on augmented data: missed {m:.1f}/{p}, cleared {t:.1f}/{n} ({t / n:.1%})")
    m, t, p, n = cv(True)
    print(f"RF + rules trained WITH synthetic rows, tested on original only: missed {m:.1f}/{p}, cleared {t:.1f}/{n}")


if __name__ == "__main__":
    main(sys.argv[1])


