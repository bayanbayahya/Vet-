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
