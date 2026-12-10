---
title: VetCare Jeddah Emergency & Rescue Assistant
emoji: 🐾
colorFrom: blue
colorTo: green
sdk: streamlit
app_file: app.py
pinned: false
---
Research prototype - decision support only; a veterinarian makes the final decision.

Data: original Kaggle "Animal Disease" dataset (G. Hephzibah M.), file
`animal_condtion_classification_dataset.csv`. No synthetic rows are used.

- `app.py` - Streamlit interface: owner & pet profiles, quick check (GPS or district), clear result, simulated ambulance, clinics, feedback, vet area
- `.streamlit/config.toml` - colour theme
- `app_store.json` - created at runtime for profiles and feedback (prototype storage)
- `backend.py` - safety rules, Random Forest, guidance retrieval, clinic routing, case store and audit log
- `evaluate.py` - reproduces every number in the paper (writes `results.json`)
- `augmentation_check.py` - reproduces the negative result on the earlier synthetic rows
  (`python augmentation_check.py <augmented csv>`)

Run locally: `pip install -r requirements.txt && streamlit run app.py`

## Revision (Phase 3, December 2026)
- **Recall reporting:** recall is now flagged emergencies / 429. Every configuration reports flagged, cleared and Unavailable counts by original label (`by_label` in `results.json`). The deployed pipeline flags 97.1% (416.6 / 429), clears 0 and returns Unavailable for 12.4 per run.
- **RF vs majority + rules:** `rf_vs_majority` in `results.json` (priority by label, queue position of non-emergencies).
- **Negation handling:** `extract_details()` ignores a term when a negation cue (no, not, never, without, hasn't, ...) is within four preceding words of the same clause; urgent wording is checked the same way. The result screen shows "What the system understood" (recognised, ignored as negated, used by the model).
- **Clinic fallback:** `clinic_lookup()` never lists clinics that do not treat the animal's category. If none is listed it returns a clear call-a-vet message; if no 24/7 clinic exists it shows regular-hours clinics with a call-ahead warning.
- Scenarios S11 (negated red flags) and S12 (no suitable clinic) were added; cross-validation results are unchanged.
- **Human in the loop (vet-in-the-loop):** every result is a draft. Review deadlines by priority (Critical 5 min, High 15 min, Medium 60 min, Low 4 h); an unreviewed Critical/High case past its deadline tells the owner to go to a 24/7 clinic. The reviewing vet must be named, an override needs a reason, and only a vet can close a case as not urgent. New owner information reopens a reviewed case. Each review is stored as a vet-labelled case (`labelled_cases()`, downloadable in the Clinician page, Training data tab). The rules, temperature limits and first-aid texts need a named clinical sign-off (Clinical sign-off tab). All events are written to the audit log.
