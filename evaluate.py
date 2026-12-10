"""Reproduces every number reported in the paper.

Run:  python evaluate.py      (writes results.json)

Protocol: 5-fold stratified cross-validation repeated over 5 seeds on the
de-duplicated ORIGINAL Kaggle profiles. The symptom vocabulary is rebuilt
inside each training fold (no vocabulary leakage). The decision rule mirrors
backend.assess(): rules fire -> EMERGENCY; no usable symptom -> UNAVAILABLE;
otherwise p >= tau -> EMERGENCY, else POSSIBLY NOT AN EMERGENCY.
"""
import json
import numpy as np
import pandas as pd
from scipy.stats import beta
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold

import backend as B

SEEDS, FOLDS = 5, 5
S, y = B.df["symptoms"].tolist(), B.y_all
RED = np.array([any(q in s for s in t for q in B.RED_PATTERNS) for t in S])

MODELS = {
    "Majority baseline": lambda: DummyClassifier(strategy="prior"),
    "Logistic Regression": lambda: LogisticRegression(max_iter=2000, class_weight="balanced"),
    "Random Forest": B.make_rf,
}


def clopper_pearson(k, n, a=0.05):
    lo = 0.0 if k == 0 else beta.ppf(a / 2, k, n - k + 1)
    hi = 1.0 if k == n else beta.ppf(1 - a / 2, k + 1, n - k)
    return round(float(lo), 3), round(float(hi), 3)


def oof(make):
    """Out-of-fold probabilities and 'usable' masks for every seed."""
    probs, usable = [], []
    for sd in range(SEEDS):
        p, u = np.full(len(y), np.nan), np.zeros(len(y), bool)
        for tr, te in StratifiedKFold(FOLDS, shuffle=True, random_state=sd).split(np.zeros(len(y)), y):
            vocab = B.vocabulary([S[i] for i in tr])
            enc = B.encoder(vocab)
            m = make().fit(enc([S[i] for i in tr]), y[tr])
            Xte = enc([S[i] for i in te])
            pr = m.predict_proba(Xte)
            p[te] = pr[:, 1] if pr.shape[1] > 1 else float(m.classes_[0])
            u[te] = Xte.values.sum(1) > 0
        probs.append(p)
        usable.append(u)
    return np.array(probs), np.array(usable)


def summarise(name, decisions, probs=None):
    """decisions: array (seeds, n) with values E / N / U."""
    pos, neg = (y == 1).sum(), (y == 0).sum()
    cnt = lambda lab, out: round(float(np.mean([((y == lab) & (d == out)).sum() for d in decisions])), 1)
    by_label = {"emergency": {"flagged": cnt(1, "E"), "cleared": cnt(1, "N"), "unavailable": cnt(1, "U")},
                "non_emergency": {"flagged": cnt(0, "E"), "cleared": cnt(0, "N"), "unavailable": cnt(0, "U")}}
    missed = np.mean([((y == 1) & (d == "N")).sum() for d in decisions])
    tn = np.mean([((y == 0) & (d == "N")).sum() for d in decisions])
    abst = np.mean([(d == "U").sum() for d in decisions])
    row = {
        "config": name,
        "missed": round(float(missed), 1), "n_pos": int(pos),
        # Strict recall: an emergency counts as detected only when it is flagged EMERGENCY.
        # Unavailable is neither a detection nor a clearance (reported separately in by_label).
        "recall": round(by_label["emergency"]["flagged"] / pos, 4),
        "not_cleared_rate": round(float(1 - missed / pos), 4),
        "by_label": by_label,
        "tn": round(float(tn), 1), "n_neg": int(neg),
        "specificity": round(float(tn / neg), 4),
        "spec_95ci": clopper_pearson(int(round(tn)), int(neg)),
        "unavailable": round(float(abst), 1),
    }
    if probs is not None:
        row["auc"] = round(float(np.mean([roc_auc_score(y, p) for p in probs])), 3)
        row["auc_sd"] = round(float(np.std([roc_auc_score(y, p) for p in probs])), 3)
    return row


def decide(probs, usable, tau, rules):
    out = []
    for p, u in zip(probs, usable):
        d = np.where(p >= tau, "E", "N").astype(object)
        d[~u] = "U"
        if rules:
            d[RED] = "E"
        out.append(d)
    return np.array(out)


def main():
    res = {"dataset": {
        "raw_rows": int(len(B.raw)),
        "labelled_rows": int(B.raw["dangerous"].notna().sum()),
        "yes_rows": int((B.raw["dangerous"].astype(str).str.strip() == "Yes").sum()),
        "no_rows": int((B.raw["dangerous"].astype(str).str.strip() == "No").sum()),
        "raw_animal_names": int(B.raw["animalname"].nunique()),
        "species_groups": len(B.SPECIES),
        "canonical_terms": len(B.ALL),
        "synonym_rules": len(B.SYN),
        "profiles": int(len(B.df)), "emergency_profiles": int(y.sum()), "non_emergency_profiles": int((y == 0).sum()),
        "features": len(B.keep),
        "profiles_with_red_flag": int(RED.sum()),
        "non_emergency_profiles_list": [list(t) for t, l in zip(S, y) if l == 0],
    }}

    rows = [summarise("Safety rules alone", np.array([np.where(RED, "E", "N")]))]
    cache = {}
    for name, make in MODELS.items():
        probs, usable = oof(make)
        cache[name] = (probs, usable)
        if name != "Majority baseline":
            rows.append(summarise(f"{name} alone", decide(probs, usable, B.RISK_CUTOFF, False), probs))
        rows.append(summarise(f"{name} + rules", decide(probs, usable, B.RISK_CUTOFF, True),
                              None if name == "Majority baseline" else probs))
    res["cv"] = rows

    probs, usable = cache["Random Forest"]
    res["rf_threshold_sweep"] = [summarise(f"tau={t}", decide(probs, usable, t, True)) | {"tau": t}
                                 for t in (0.30, 0.50, 0.70, 0.90, 0.95)]
    # What the RF adds over majority + rules: an ordering of the review queue.
    def priorities(probs, usable):
        out = []
        for p, u in zip(probs, usable):
            pr = np.where(p >= 0.7, "High", np.where(p >= B.RISK_CUTOFF, "Medium", "Low")).astype(object)
            pr[~u] = "Unknown"; pr[RED] = "Critical"; out.append(pr)
        return np.array(out)
    def prio_table(pr):
        return {lab_name: {k: round(float(np.mean([((y == lab) & (d == k)).sum() for d in pr])), 1)
                           for k in ("Critical", "High", "Medium", "Low", "Unknown")}
                for lab, lab_name in ((1, "emergency"), (0, "non_emergency"))}
    def queue_position(probs, usable):
        """Mean percentile position (0 = top) of non-emergencies when non-rule, usable cases are sorted by p."""
        vals = []
        for p, u in zip(probs, usable):
            m = u & ~RED
            order = np.argsort(-p[m], kind="stable")
            ranks = np.empty(m.sum()); ranks[order] = np.arange(m.sum()) / max(m.sum() - 1, 1)
            # ties (majority baseline) -> average rank
            s = pd.Series(-p[m]).rank(method="average").values - 1
            ranks = s / max(m.sum() - 1, 1)
            vals.append(ranks[y[m] == 0].mean())
        return round(float(np.mean(vals)), 3)
    res["rf_vs_majority"] = {
        "rf_priority_by_label": prio_table(priorities(probs, usable)),
        "majority_priority_by_label": prio_table(priorities(*cache["Majority baseline"])),
        "rf_queue_position_non_emergency": queue_position(probs, usable),
        "majority_queue_position_non_emergency": queue_position(*cache["Majority baseline"]),
        "majority_constant_p": round(float(np.nanmean(cache["Majority baseline"][0])), 3),
    }
    res["rf_prob_non_emergency_mean"] = round(float(np.nanmean(probs[:, y == 0])), 3)
    res["rf_prob_emergency_mean"] = round(float(np.nanmean(probs[:, y == 1])), 3)

    imp = pd.Series(B.model.feature_importances_, index=B.keep).sort_values(ascending=False)
    res["top_features"] = [(k, round(float(v), 3)) for k, v in imp.head(10).items()]

    # ---- Scenario tests through the full deployed pipeline ----
    scen = [
        ("S1", "dog", "struggling to breathe", [], None, "Difficulty breathing (dropdown)"),
        ("S2", "cat", "had a seizure", [], None, "Seizure (dropdown)"),
        ("S3", "dog", "he was hit by a car and is bleeding a lot", [], None, "Trauma narrative"),
        ("S4", "goat", "possible poison", [], None, "Poisoning (dropdown)"),
        ("S5", "dog", "not eating", [], 105.0, "Fever 105.0 F"),
        ("S6", "dog", "he is throwing up and will not eat", [], None, "Vomiting + anorexia"),
        ("S7", "cat", "", ["itching"], None, "Single mild sign"),
        ("S8", "dog", "itching scratching skin rashes", [], None, "Mild skin signs"),
        ("S9", "dog", "he has not vomited since yesterday", [], None, "Negated symptom"),
        ("S10", "rabbit", "my rabbit seems a bit off today", [], None, "Vague narrative"),
        ("S11", "dog", "no seizures and no blood, but he is coughing", [], None, "Negated red flags + cough"),
        ("S12", "goat", "possible poison", [], None, "No suitable clinic in directory"),
    ]
    out = []
    for sid, sp, text, picked, temp, desc in scen:
        r = B.assess(sp, text, picked, temp, "adult", B.AREAS[0])
        out.append({"id": sid, "desc": desc, "species": sp, "input": text or ", ".join(picked),
                    "temp": temp, "symptoms": r["symptoms"], "level": r["level"],
                    "rules": len(r["urgent_reasons"]), "reasons": r["urgent_reasons"],
                    "p": None if r["p_dangerous"] is None else round(r["p_dangerous"], 2),
                    "guidance": r["guidance"]["topic"] if r["guidance"] else None,
                    "extraction": r["extraction"], "clinic_status": r["clinic_status"],
                    "top_clinic": r["clinics"][0]["name"] if r["clinics"] else None})
    res["scenarios"] = out

    with open("results.json", "w") as f:
        json.dump(res, f, indent=2)
    print("written results.json")


if __name__ == "__main__":
    main()
