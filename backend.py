import os
import re
import math
import uuid
import warnings
import datetime as dt
from collections import Counter

import numpy as np
import pandas as pd
from sklearn.preprocessing import MultiLabelBinarizer
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
warnings.filterwarnings("ignore")

# Original public dataset only (Kaggle "Animal Disease", G. Hephzibah M.), no synthetic rows.
PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "animal_condtion_classification_dataset.csv")
RISK_CUTOFF = 0.30
N_TREES = 300
VERSION = "prototype-4.1 (original Kaggle data, rules + Random Forest, vet-in-the-loop)"

# ---------- 1) Load + clean CSV dataset (No SQL database) ----------
raw = pd.read_csv(PATH)
raw.columns = raw.columns.str.strip().str.lower()

sc =[f"symptoms{i}" for i in range(1, 6)]
EMPTY = {"", "none", "nan", "n/a", "na", "-", "null", "no symptom", "no symptoms"}
norm = lambda x: " ".join(str(x).strip().lower().replace("_", " ").replace("-", " ").split())

SYN = {
    "severe swellimg": "severe swelling", "high moratality": "high mortality", "pains": "pain",
    "anorexia": "loss of appetite", "labored breathing": "breathing difficulty",
    "heavy breathing": "breathing difficulty", "difficulty in breathing": "breathing difficulty",
    "diffculty breathing": "breathing difficulty", "difficultty in breathing": "breathing difficulty",
    "difficulty breathing": "breathing difficulty", "abdminal pain": "abdominal pain",
    "abdonormal pain": "abdominal pain", "abdonormal discomfort": "abdominal discomfort",
    "anaemia": "anemia", "aneamia": "anemia", "abnormalalities": "abnormalities",
    "anversion to light": "aversion to light", "blood on faces": "blood in stool",
    "blood in faces": "blood in stool", "blood stool": "blood in stool",
    "bloody diarhhea": "bloody diarrhea", "despression": "depression", "diarrhoea": "diarrhea",
    "difficulty in swallowing": "difficulty swallowing", "diffulty swallowing": "difficulty swallowing",
    "difficult in walking": "difficulty walking", "difficulty in walking": "difficulty walking",
    "difficulty in walk": "difficulty walking", "difficulty breating": "breathing difficulty",
    "tachypea": "tachypnea", "decrease appetite": "loss of appetite",
    "decreased appetite": "loss of appetite", "lack of appetite": "loss of appetite",
    "loss of appettite": "loss of appetite", "loss od appetite": "loss of appetite",
    "inappetence": "loss of appetite", "inappentence": "loss of appetite",
    "discharge from eye": "eye discharge", "discharge from eyes": "eye discharge",
    "eye disharge": "eye discharge", "eye discharges": "eye discharge",
    "occular discharge": "ocular discharge", "dizzines": "dizziness", "dull ness": "dullness",
    "facial swelling,": "facial swelling", "excession salivation": "excessive salivation",
    "excess salivation": "excessive salivation", "salivating": "excessive salivation",
    "salivation": "excessive salivation", "fluffed feather": "ruffled feathers",
    "fluffed feathers": "ruffled feathers", "grinding of teeth": "grinding teeth",
    "head ache": "headache", "high body temperaure": "high body temperature",
    "hyperaestesia": "hyperesthesia", "join pains": "joint pain", "lesions": "lesion",
    "muscles ache": "muscle pain", "muscle aches": "muscle pain", "nause": "nausea",
    "nosebleeds": "nosebleed", "nose bleeds": "nosebleed", "oedema": "edema",
    "pnemonia": "pneumonia", "shaking oh head": "shaking head", "scartches": "scratching",
    "scartch": "scratching", "scratches": "scratching", "scartching": "scratching",
    "shortness of breath.": "shortness of breath", "skin colour change": "skin color change",
    "skin reashes": "skin rashes", "sweat": "sweats", "tremor": "tremors", "ulcers": "ulcer",
    "vomitting": "vomiting", "watery eyes": "watery eye", "week pulse": "weak pulse",
    "weightloss": "weight loss", "swolling of joint": "swelling of joints",
    "swelling on joints": "swelling of joints", "lathargy": "lethargy", "weekness": "weakness",
    "seizuers": "seizures", "legness": "lameness", "fatique": "fatigue",
    "listless": "listlessness", "rapid heartbeats": "rapid heart rate",
    "tear produce": "tear production", "itches": "itching", "itchiness": "itching",
    "bleeding wounds": "bleeding from wounds", "bloody urine": "blood in urine",
    "drop in milk production": "decrease in milk production", "changed gait": "change in gait",
    "thivk skin": "thick skin",
}

df = raw.dropna(subset=["dangerous"]).copy()
for c in ["animalname", "dangerous"] + sc:
    df[c] = df[c].map(norm)
df["emergency"] = (df["dangerous"] == "yes").astype(int)
df["symptoms"] = df.apply(lambda r: tuple(sorted({SYN.get(r[c], r[c]) for c in sc} - EMPTY)), axis=1)
df["group"] = df["symptoms"].map("|".join)
# Leakage-free de-duplication: one row per unique symptom set, keeping the higher-acuity label.
df = df.sort_values("emergency", ascending=False).drop_duplicates("group").reset_index(drop=True)

# ---------- 2) Features + Random Forest ----------
MIN_COUNT = 3
ALL = {s for t in df["symptoms"] for s in t}

def vocabulary(symptom_sets, min_count=MIN_COUNT):
    cnt = Counter(s for t in symptom_sets for s in t)
    return sorted(s for s, c in cnt.items() if c >= min_count)

def encoder(vocab):
    mlb = MultiLabelBinarizer(classes=vocab).fit([vocab])
    return lambda sets: pd.DataFrame(mlb.transform([tuple(s for s in t if s in vocab) for t in sets]), columns=vocab)

def make_rf():
    return RandomForestClassifier(N_TREES, min_samples_leaf=2, class_weight="balanced_subsample", random_state=0, n_jobs=-1)

keep = vocabulary(df["symptoms"])
encode = encoder(keep)
X_all, y_all = encode(df["symptoms"]), df["emergency"].values
model = make_rf().fit(X_all, y_all)

FIX = {
    "dogs": "dog", "goats": "goat", "pigs": "pig", "mules": "mule", "moos": "moose",
    "cattle": "cow", "buffaloes": "buffalo", "hyaenas": "hyena", "wolves": "wolf",
    "birds": "bird", "other birds": "bird", "black tailed deer": "deer",
    "white tailed deer": "deer", "mule deer": "deer", "sika deer": "deer",
}
SPECIES = sorted({FIX.get(a, a) for a in df["animalname"]})

# ---------- 3) Safety rules ----------
RED_PATTERNS = [
    "seizure", "convuls", "bleed", "blood", "paraly", "breathing difficulty",
    "dyspnea", "death", "stumbling", "epistaxis", "abortion",
]
URGENT_TEXT = [
    r"collaps", r"unconscious", r"not breathing", r"stopped breathing", r"(can'?t|cannot|unable to) breathe",
    r"struggling to breathe", r"gasping", r"(can'?t|cannot|unable to) stand", r"poison",
    r"hit by (a )?car", r"chok(e|ing)", r"\bfits?\b", r"seizure", r"convuls",
    r"won'?t stop bleeding", r"heavy bleeding", r"bleeding a lot", r"trapped", r"stuck",
]
TEMP_RANGE_F = {
    "dog": (101.0, 102.5), "cat": (100.5, 102.5), "cow": (100.4, 102.8), "buffalo": (100.4, 102.8),
    "sheep": (100.9, 103.8), "goat": (101.5, 103.5), "horse": (99.0, 101.5), "pig": (101.8, 103.6),
    "rabbit": (101.0, 103.0), "chicken": (105.0, 107.0),
}

def safety_check(species, symptoms, text="", temp=None):
    why = []
    why += [f"urgent sign: {s}" for s in symptoms if any(p in s for p in RED_PATTERNS)]
    t = (text or "").lower().replace("\u2019", "'")
    for p in URGENT_TEXT:
        for m in re.finditer(p, t):
            if not is_negated(" " + t, m.start() + 1):
                why.append(f"urgent wording in the report: '{m.group(0)}'")
                break
    r = TEMP_RANGE_F.get(species)
    if temp is not None and r:
        if temp >= r[1] + 1.5:
            why.append(f"high temperature {temp}F (normal {r[0]}-{r[1]}F for {species})")
        if temp <= r[0] - 2.0:
            why.append(f"low temperature {temp}F (normal {r[0]}-{r[1]}F for {species})")
    return list(dict.fromkeys(why))

def risk_assessment(symptoms):
    known = [s for s in symptoms if s in ALL]
    usable = [s for s in known if s in keep]
    if not known or not usable:
        return {"label": "Unavailable", "p": None, "used": usable}
    p = float(model.predict_proba(encode([tuple(usable)]))[0, 1])
    return {"label": "Dangerous" if p >= RISK_CUTOFF else "Not dangerous", "p": p, "used": usable}

# ---------- A) Local symptom extractor ----------
OWNER_WORDS = {
    "throwing up": "vomiting", "threw up": "vomiting", "puking": "vomiting", "vomit": "vomiting",
    "runny stool": "diarrhea", "loose stool": "diarrhea", "diarrhoea": "diarrhea",
    "not eating": "loss of appetite", "won't eat": "loss of appetite", "off food": "loss of appetite",
    "no appetite": "loss of appetite", "can't breathe": "breathing difficulty",
    "cannot breathe": "breathing difficulty", "hard to breathe": "breathing difficulty",
    "struggling to breathe": "breathing difficulty", "panting heavily": "breathing difficulty",
    "gasping": "breathing difficulty", "fits": "seizures", "fitting": "seizures",
    "convulsing": "seizures", "bleeding": "bleeding", "blood": "bleeding",
    "scratching a lot": "scratching", "itchy": "itching", "tired": "tiredness",
    "lethargic": "tiredness", "weak": "weakness", "limp": "limping", "lame": "limping",
    "high temperature": "fever", "hot": "fever", "coughing": "cough",
    "swollen belly": "bloat", "bloated": "bloat", "shaking head": "shaking head", "sneezing": "sneezing",
    # owner wording -> dataset vocabulary, so the model can also score these reports
    "seizure": "seizures", "convuls": "convulsion", "collapsed": "recumbency", "cannot stand": "recumbency",
    "can't stand": "recumbency", "unable to stand": "recumbency", "nose bleed": "nosebleed", "nosebleed": "nosebleed",
    "blood in stool": "blood in stool", "bloody stool": "blood in stool", "will not eat": "loss of appetite",
    "doesn't eat": "loss of appetite", "not drinking": "loss of appetite",
}

# Negation handling (NegEx-style, deliberately simple): a term is ignored when a negation cue
# appears among the few words before it, inside the same clause.
NEG_CUES = r"\b(no|not|never|without|none|hasn'?t|hadn'?t|haven'?t|isn'?t|wasn'?t|didn'?t|doesn'?t|don'?t|stopped)\b"
CLAUSE_BREAK = r"[.;,!?]|\bbut\b|\bthough\b|\bhowever\b"
NEG_WINDOW = 4  # words

def is_negated(t, start):
    """True if a negation cue occurs within NEG_WINDOW words before position `start`, in the same clause."""
    before = re.split(CLAUSE_BREAK, t[:start])[-1]
    words = before.split()[-NEG_WINDOW:]
    return re.search(NEG_CUES, " ".join(words)) is not None

def extract_details(text):
    """Return what the extractor found in free text: kept terms, negated (ignored) terms and the matched phrases."""
    t = " " + (text or "").lower().replace("_", " ").replace("\u2019", "'") + " "
    hits = []
    for s in ALL:
        for m in re.finditer(r"(?<![a-z])" + re.escape(s) + r"(?![a-z])", t):
            hits.append((m.group(0), SYN.get(s, s), is_negated(t, m.start())))
    for k, v in OWNER_WORDS.items():
        for m in re.finditer(re.escape(k), t):
            hits.append((m.group(0), SYN.get(v, v), is_negated(t, m.start())))
    hits = [h for h in hits if h[1] in ALL]
    kept = sorted({c for _, c, n in hits if not n})
    negated = sorted({c for _, c, n in hits if n} - set(kept))
    phrases = sorted({(p, c, n) for p, c, n in hits})
    return {"kept": kept, "negated": negated, "phrases": [{"text": p, "term": c, "negated": n} for p, c, n in phrases]}

def extract_symptoms(text):
    return extract_details(text)["kept"]

def follow_up_questions(species, symptoms, text, temp):
    q = []
    if not any(p in s for s in symptoms for p in ["breath", "dyspnea"]):
        q.append("Is the animal breathing normally (no gasping, no open-mouth breathing)?")
    if not any("bleed" in s or "blood" in s for s in symptoms):
        q.append("Is there any bleeding or blood in stool, urine or vomit?")
    if not any("seiz" in s or "convuls" in s for s in symptoms):
        q.append("Has the animal had a fit, collapse or loss of consciousness?")
    if temp is None:
        q.append("Can you take the temperature? (Enter it in °F)")
    q.append("Since when are the signs present, and are they getting worse?")
    return q[:4]

# ---------- B) First-aid knowledge base ----------
KB = [
    ("Seizures / convulsions", "Keep the animal away from hazards and do not put anything in its mouth. Keep it quiet and warm and go to a vet immediately.", "seizure fits convulsions shaking collapse"),
    ("Breathing difficulty", "Keep the animal calm, avoid stress and heat, and get to a vet immediately. Do not force food or water.", "breathing difficulty gasping panting dyspnea cough"),
    ("Bleeding", "Apply gentle direct pressure with a clean cloth. Do not remove soaked cloth, add more on top. Go to a vet.", "bleeding blood wound nosebleed"),
    ("Vomiting and diarrhea", "Offer small amounts of water. Dehydration can develop quickly in young or small animals - contact a vet if it continues or there is blood.", "vomiting diarrhea loose stool dehydration"),
    ("Fever", "Provide shade and water. Do not give human medicine. A vet should check a persistent or high fever.", "fever high temperature hot weakness"),
    ("Mild skin or eye irritation", "Prevent scratching, keep the area clean and watch for change. Book a routine vet visit if it continues.", "itching scratching skin rashes eye discharge watery eye hair loss lesion"),
    ("Bloat", "A swollen hard belly with discomfort can be life-threatening in many species. Go to a vet immediately.", "bloat swollen belly distended abdomen"),
]
_tf = TfidfVectorizer().fit([k[2] + " " + k[0] for k in KB])
_kb = _tf.transform([k[2] + " " + k[0] for k in KB])
KB_MIN_SIM = 0.15

def retrieve_guidance(symptoms, text):
    q = _tf.transform([" ".join(symptoms) + " " + (text or "")])
    s = cosine_similarity(q, _kb)[0]
    i = int(s.argmax())
    if s[i] < KB_MIN_SIM:
        return None
    return {"topic": KB[i][0], "text": KB[i][1], "score": round(float(s[i]), 2)}


# ---------- C) Demo clinic directory (static, unverified fixture - confirm details before any real use) ----------
JEDDAH_CLINICS = [
    {
        "name": "European Veterinary Clinic",
        "district": "Al Aziziyah / Central Jeddah",
        "address": "P.O Box 15454, Jeddah 21444",
        "lat": 21.5424,
        "lon": 39.1980,
        "caps": {"small", "exotic"},
        "emergency_24h": True,
        "phone": "+966 12 667 6330 / Emergency: +966 50 653 0565",
        "services": "Emergency 24/7, Surgery, Small Pets Specialist, Diagnostics",
        "rating": 4.9,
    },
    {
        "name": "Happy Pet Veterinary Clinic",
        "district": "Al Zahra'a / Sultan St",
        "address": "Al-Ameer Sultan SABA Center, Al-Zahra'a, Jeddah 23522",
        "lat": 21.5810,
        "lon": 39.1653,
        "caps": {"small"},
        "emergency_24h": False,
        "phone": "+966 12 616 4030",
        "services": "Surgery, Vaccination, Dental, General Care",
        "rating": 4.8,
    },
    {
        "name": "Al Hamra Pet Care Clinic",
        "district": "Al Hamra / Corniche",
        "address": "Al Hamra District, Jeddah",
        "lat": 21.5520,
        "lon": 39.1820,
        "caps": {"small"},
        "emergency_24h": False,
        "phone": "+966 12 663 5289 / +966 54 547 7883",
        "services": "Surgery, Vaccination, General Practice",
        "rating": 4.7,
    },
    {
        "name": "Royal Pet Clinic",
        "district": "Al Mohammadiyah",
        "address": "Safia Bint Abdulmutalib St, Al Mohammadiyah, Jeddah",
        "lat": 21.5169,
        "lon": 39.1784,
        "caps": {"small", "exotic"},
        "emergency_24h": False,
        "phone": "+966 50 477 0990",
        "services": "Small Animal Clinic, Surgery, Dental, Vaccination",
        "rating": 4.8,
    },
    {
        "name": "My Pet Clinic",
        "district": "Sari St / Al Salamah",
        "address": "Sari Street, Jeddah",
        "lat": 21.5291,
        "lon": 39.1947,
        "caps": {"small", "exotic"},
        "emergency_24h": True,
        "phone": "+966 53 057 5752",
        "services": "Emergency Care, Surgery, Specialized Team",
        "rating": 4.6,
    },
]

JEDDAH_DISTRICTS = {
    "Al Marwah (North Jeddah)": (21.6185, 39.2055),
    "Al Zahra'a / Sultan St": (21.5810, 39.1653),
    "Al Mohammadiyah": (21.5169, 39.1784),
    "Al Hamra / Corniche": (21.5520, 39.1820),
    "Sari St / Al Salamah": (21.5291, 39.1947),
    "Al Rawdah / Tahlia St": (21.5580, 39.1720),
    "Obhur / North Corniche": (21.7120, 39.1240),
    "Al Aziziyah / Central Jeddah": (21.5424, 39.1980),
    "Al Naseem / East Jeddah": (21.5150, 39.2350),
    "Al Jamea / South Jeddah": (21.4880, 39.2450),
}
AREAS = list(JEDDAH_DISTRICTS.keys())

CATEGORY = {
    **{s: "small" for s in ["dog", "cat", "rabbit", "hamster", "fox", "snake", "turtle"]},
    **{s: "large" for s in ["cow", "buffalo", "sheep", "goat", "horse", "pig", "donkey", "mule", "deer", "elk", "wapiti", "reindeer", "moose", "elephant"]},
    **{s: "exotic" for s in ["chicken", "duck", "fowl", "bird", "lion", "tiger", "monkey", "wolf", "hyena", "mammal"]},
}

def haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(2 * r * math.asin(math.sqrt(a)), 2)

def google_maps_url(dest_lat, dest_lon, origin_lat, origin_lon):
    return f"https://www.google.com/maps/dir/?api=1&origin={origin_lat},{origin_lon}&destination={dest_lat},{dest_lon}&travelmode=driving"

def resolve_coordinates(area=None, lat=None, lon=None):
    """Browser GPS (if the owner shared it) takes precedence over the selected district."""
    if lat is not None and lon is not None:
        return float(lat), float(lon), f"Live GPS ({float(lat):.5f}, {float(lon):.5f})"
    if area in JEDDAH_DISTRICTS:
        return (*JEDDAH_DISTRICTS[area], f"{area}, Jeddah")
    return (*JEDDAH_DISTRICTS["Al Aziziyah / Central Jeddah"], "Central Jeddah")

def find_clinics(species, area=None, emergency_only=False, lat=None, lon=None):
    """Filter the static demo directory by species category and 24/7 flag, rank by straight-line distance.
    Returns only clinics that list the animal's category; may return an empty list (see clinic_lookup)."""
    cat = CATEGORY.get(species, "small")
    u_lat, u_lon, _ = resolve_coordinates(area, lat, lon)
    results = []
    for c in JEDDAH_CLINICS:
        if cat not in c["caps"]:
            continue
        if emergency_only and not c["emergency_24h"]:
            continue
        dist_km = haversine_km(u_lat, u_lon, c["lat"], c["lon"])
        results.append({
            "distance_km": dist_km,
            "eta_min": max(4, int(round((dist_km / 35.0) * 60 + 3))),   # rough estimate at 35 km/h
            "name": c["name"], "district": c["district"], "address": c["address"],
            "status": "24/7 emergency (listed)" if c["emergency_24h"] else "Regular hours - call ahead",
            "emergency_24h": c["emergency_24h"], "phone": c["phone"], "services": c["services"],
            "rating": c["rating"], "lat": c["lat"], "lon": c["lon"],
            "maps_url": google_maps_url(c["lat"], c["lon"], u_lat, u_lon),
        })
    results.sort(key=lambda x: x["distance_km"])
    return results

CATEGORY_NAME = {"small": "small animals", "large": "livestock and horses", "exotic": "birds and exotic animals"}

def clinic_lookup(species, area=None, emergency_only=False, lat=None, lon=None):
    """Clinic routing with an explicit fallback message.
    status: 'ok' | 'no_24h' (no 24/7 clinic, regular-hours clinics shown) | 'none' (directory has no suitable clinic)."""
    cat = CATEGORY.get(species, "small")
    rows = find_clinics(species, area, emergency_only, lat, lon)
    if rows:
        return rows, "ok", ""
    if emergency_only:
        rows = find_clinics(species, area, False, lat, lon)
        if rows:
            return rows, "no_24h", ("No 24/7 emergency clinic for this animal is listed in our directory. "
                                    "The clinics below keep regular hours: call before you travel. "
                                    "If no one answers, contact the nearest emergency veterinarian by phone.")
    return [], "none", (f"Our clinic directory has no clinic that treats {CATEGORY_NAME[cat]} ({species}). "
                        "Please call a veterinarian who treats this animal directly"
                        + (" now, because this case is urgent." if emergency_only else "."))

# ---------- D) In-memory case store and append-only audit log ----------
AUDIT, CASES = [], {}

def log(case_id, event, **kw):
    AUDIT.append({"time": dt.datetime.now().isoformat(timespec="seconds"), "case_id": case_id, "event": event, **kw})

def draft_priority(urgent, risk):
    if urgent:
        return "Critical"
    if risk["label"] == "Dangerous":
        return "High" if (risk["p"] or 0) >= 0.7 else "Medium"
    if risk["label"] == "Not dangerous":
        return "Low"
    return "Unknown"

def assess(species, text, picked, temp, age, area, case_id=None, contact_given=False, lat=None, lon=None, pet=None, owner_code=None):
    """Owner triage. The phone number never reaches this function; only a yes/no flag is recorded."""
    species = FIX.get(norm(species), norm(species))
    ext = extract_details(text)
    picked_terms = sorted({SYN.get(norm(s), norm(s)) for s in (picked or [])})
    syms = sorted(set(ext["kept"]) | set(picked_terms))
    urgent = safety_check(species, syms, text, temp)
    risk = risk_assessment(syms)
    pri = draft_priority(urgent, risk)

    if urgent:
        level, note = "EMERGENCY", "A safety rule fired. Treat as an emergency."
    elif risk["label"] == "Dangerous":
        level, note = "EMERGENCY", "The risk model rates this as dangerous."
    elif risk["label"] == "Not dangerous":
        level, note = "POSSIBLY NOT AN EMERGENCY", "Low confidence. If the animal gets worse, treat it as an emergency."
    else:
        level, note = "UNAVAILABLE", "Not enough recognised information. Please add more symptoms or call a vet."

    u_lat, u_lon, loc_label = resolve_coordinates(area, lat, lon)
    new = case_id is None
    cid = case_id or "VET-" + uuid.uuid4().hex[:8].upper()
    ver = (CASES[cid]["version"] + 1) if cid in CASES else 1
    rec = dict(
        case_id=cid, version=ver, time=dt.datetime.now().isoformat(timespec="seconds"),
        species=species, symptoms=syms, temp=temp, age=age, area=area,
        lat=u_lat, lon=u_lon, location_label=loc_label, gps_used=(lat is not None and lon is not None),
        model_drivers=risk["used"],
        dispatch=CASES.get(cid, {}).get("dispatch"),
        urgent_reasons=urgent, p_dangerous=risk["p"], level=level, draft_priority=pri,
        vet_priority=CASES.get(cid, {}).get("vet_priority"),
        vet_notes=CASES.get(cid, {}).get("vet_notes", ""),
        contact_given=bool(contact_given), system=VERSION,
        pet_id=(pet or {}).get("pet_id"), pet_name=(pet or {}).get("name", ""), owner_code=owner_code,
        pet_info={k: (pet or {}).get(k, "") for k in ("breed", "sex", "weight_kg", "notes")},
        system_check=CASES.get(cid, {}).get("system_check"),
    )
    rec["note"] = note
    # Human in the loop: every case waits for a veterinarian; the deadline depends on the draft priority.
    # New information from the owner always reopens the case for review, even after a vet closed it.
    prev = CASES.get(cid, {})
    rec["previous_review"] = ({"priority": prev["vet_priority"], "by": prev.get("reviewed_by"), "at": prev.get("reviewed_at")}
                              if prev.get("vet_priority") else prev.get("previous_review"))
    rec["vet_priority"], rec["system_check"] = None, None
    rec["review_status"] = "Awaiting vet review"
    rec["review_due"] = (dt.datetime.now() + dt.timedelta(minutes=REVIEW_SLA_MIN[pri])).isoformat(timespec="seconds")
    rec["reviewed_by"], rec["reviewed_at"], rec["closed_by_vet"] = None, None, False
    # A temperature-rule hit is passed to retrieval so fever guidance is found even if no fever word was typed.
    temp_terms = ["fever high temperature"] if any(r.startswith("high temperature") for r in urgent) else []
    rec["guidance"] = retrieve_guidance(syms + temp_terms, text)
    rec["clinics"], rec["clinic_status"], rec["clinic_note"] = clinic_lookup(
        species, area=area, emergency_only=(level == "EMERGENCY"), lat=lat, lon=lon)
    rec["extraction"] = {"from_text": ext["kept"], "negated": ext["negated"], "picked": picked_terms,
                         "model_inputs": risk["used"],
                         "not_in_model": [s for s in syms if s not in risk["used"]]}
    rec["questions"] = follow_up_questions(species, syms, text, temp)
    CASES[cid] = rec
    log(cid, "created" if new else "updated", version=ver, level=level, priority=pri, urgent=len(urgent),
        location="GPS" if rec["gps_used"] else (area or "default"))
    return rec

# ---------- E) Simulated ambulance dispatch (demo only: no real units, crews or phone numbers) ----------
DEMO_UNITS = [
    {"unit_id": "DEMO-AMB-01", "base": "North Jeddah (Al Marwah)", "lat": 21.6150, "lon": 39.2010},
    {"unit_id": "DEMO-AMB-02", "base": "Central Jeddah (Al Aziziyah)", "lat": 21.5424, "lon": 39.1980},
    {"unit_id": "DEMO-AMB-03", "base": "East Jeddah (Al Naseem)", "lat": 21.5150, "lon": 39.2350},
]
DISPATCH_STAGES = {"Requested": 0.05, "Dispatched": 0.20, "En Route": 0.60, "Arrived": 1.0, "Completed": 1.0}
AMB_SPEED_KMH = 40.0

def _eta(km):
    return 0 if km == 0 else max(2, int(round(km / AMB_SPEED_KMH * 60 + 2)))

def request_ambulance(case_id):
    """Assign the nearest demo unit to an EMERGENCY case (simulation for the prototype)."""
    c = CASES.get(case_id)
    if c is None or c["level"] != "EMERGENCY":
        return None
    if c.get("dispatch"):
        return c["dispatch"]
    best = min(DEMO_UNITS, key=lambda u: haversine_km(u["lat"], u["lon"], c["lat"], c["lon"]))
    km = haversine_km(best["lat"], best["lon"], c["lat"], c["lon"])
    c["dispatch"] = {**best, "status": "Dispatched", "progress": DISPATCH_STAGES["Dispatched"],
                     "start_lat": best["lat"], "start_lon": best["lon"], "cur_lat": best["lat"], "cur_lon": best["lon"],
                     "distance_km": km, "remaining_km": km, "eta_min": _eta(km)}
    log(case_id, "ambulance_requested", unit=best["unit_id"], distance_km=km, eta_min=_eta(km))
    return c["dispatch"]

def update_dispatch(case_id, status):
    c = CASES.get(case_id)
    if c is None or not c.get("dispatch") or status not in DISPATCH_STAGES:
        return None
    d, prog = c["dispatch"], DISPATCH_STAGES[status]
    d["status"], d["progress"] = status, prog
    d["cur_lat"] = round(d["start_lat"] + (c["lat"] - d["start_lat"]) * prog, 6)
    d["cur_lon"] = round(d["start_lon"] + (c["lon"] - d["start_lon"]) * prog, 6)
    d["remaining_km"] = 0.0 if prog >= 1 else haversine_km(d["cur_lat"], d["cur_lon"], c["lat"], c["lon"])
    d["eta_min"] = _eta(d["remaining_km"])
    log(case_id, "dispatch_update", status=status, remaining_km=d["remaining_km"], eta_min=d["eta_min"])
    return d

def explain(rec):
    s = ", ".join(rec["symptoms"]) or "none recognised"
    if rec["level"] == "EMERGENCY":
        why = "; ".join(rec["urgent_reasons"]) if rec["urgent_reasons"] else f"the model estimates a risk of {rec['p_dangerous']:.0%}"
        return f"Signs noted: {s}. This is treated as an emergency because {why}. Please contact a vet now."
    if rec["level"] == "POSSIBLY NOT AN EMERGENCY":
        return f"Signs noted: {s}. No urgent warning sign was found and the estimated risk is low ({rec['p_dangerous']:.0%}), but this is a low-confidence result. Watch the animal and see a vet if anything changes."
    return f"Signs noted: {s}. There is not enough recognised information to estimate the risk. Please add details or call a vet."

# ---------- G) Human in the loop: review deadlines, escalation, overrides, labelled data, clinical sign-off ----------
REVIEW_SLA_MIN = {"Critical": 5, "High": 15, "Medium": 60, "Low": 240, "Unknown": 30}
ESCALATE = {"Critical", "High"}   # unreviewed past the deadline -> owner is told to go straight to a 24/7 clinic
VET_PRIORITIES = ["Critical", "High", "Medium", "Low"]

def review_state(rec, now=None):
    """Where a case stands in the veterinarian loop (computed on every view)."""
    now = now or dt.datetime.now()
    if rec.get("vet_priority"):
        return {"status": rec.get("review_status", "Reviewed"), "reviewed": True, "overdue": False,
                "minutes_left": None, "escalate": False}
    due = dt.datetime.fromisoformat(rec["review_due"]) if rec.get("review_due") else now
    left = (due - now).total_seconds() / 60
    overdue = left < 0
    return {"status": "Overdue for vet review" if overdue else "Awaiting vet review", "reviewed": False,
            "overdue": overdue, "minutes_left": round(left, 1),
            "escalate": overdue and rec.get("draft_priority") in ESCALATE}

def vet_review(case_id, priority, notes, vet_name="", system_check=None, close_not_urgent=False):
    """The veterinarian's decision always overrides the system.
    Rules: the reviewer must be named; overriding the draft priority needs a reason;
    only a veterinarian can close a case as not urgent, and only with priority Low.
    system_check: the vet's verdict on the automatic urgency ('Correct', 'Too high', 'Too low')."""
    if case_id not in CASES:
        return False, "Unknown case id."
    if not (vet_name or "").strip():
        return False, "Enter the clinician's name. Every decision must be attributable."
    if priority not in VET_PRIORITIES:
        return False, "Choose a priority."
    c = CASES[case_id]
    override = priority != c["draft_priority"]
    if override and not (notes or "").strip():
        return False, f"You changed the priority from {c['draft_priority']} to {priority}. Add a short clinical reason."
    if close_not_urgent and priority != "Low":
        return False, "A case can be closed as not urgent only with priority Low."
    if system_check is None:
        system_check = "Correct" if not override else ("Too high" if VET_PRIORITIES.index(priority) > VET_PRIORITIES.index(
            c["draft_priority"] if c["draft_priority"] in VET_PRIORITIES else "Medium") else "Too low")
    c["version"] += 1
    c.update(vet_priority=priority, vet_notes=notes, system_check=system_check, reviewed_by=vet_name.strip(),
             reviewed_at=dt.datetime.now().isoformat(timespec="seconds"), closed_by_vet=bool(close_not_urgent),
             review_status="Closed by vet: not urgent" if close_not_urgent else "Reviewed by vet")
    log(case_id, "vet_review", version=c["version"], priority=priority, draft=c["draft_priority"], override=override,
        by=vet_name.strip(), system_check=system_check, closed_not_urgent=bool(close_not_urgent))
    add_feedback(case_id, "vet", system_check=system_check, comment=notes)
    return True, f"Saved. Case {case_id} is now version {c['version']}" + (" (override recorded)." if override else ".")

def vet_label(priority):
    """Veterinarian-assigned urgency label used for retraining (replaces the proxy 'Dangerous' label)."""
    return "non-urgent" if priority == "Low" else "urgent"

def labelled_cases():
    """Every vet-reviewed case becomes one veterinarian-labelled training example."""
    rows = []
    for c in CASES.values():
        if not c.get("vet_priority"):
            continue
        rows.append({"case_id": c["case_id"], "species": c["species"], "symptoms": "; ".join(c["symptoms"]),
                     "negated": "; ".join((c.get("extraction") or {}).get("negated", [])),
                     "temp_f": c["temp"], "rules_fired": len(c["urgent_reasons"]),
                     "ai_level": c["level"], "ai_draft_priority": c["draft_priority"],
                     "ai_p": None if c["p_dangerous"] is None else round(c["p_dangerous"], 3),
                     "vet_priority": c["vet_priority"], "vet_label": vet_label(c["vet_priority"]),
                     "system_check": c.get("system_check"), "reviewed_by": c.get("reviewed_by"),
                     "reviewed_at": c.get("reviewed_at")})
    return rows

TARGET_NON_URGENT = 100   # vet-labelled non-urgent cases wanted before a clearance threshold is validated

def hitl_summary():
    cs = list(CASES.values()); st_ = [review_state(c) for c in cs]
    lab = labelled_cases()
    checks = Counter(r["system_check"] for r in lab if r["system_check"])
    return {"cases": len(cs), "waiting": sum(not s["reviewed"] for s in st_), "overdue": sum(s["overdue"] for s in st_),
            "escalated": sum(s["escalate"] for s in st_), "labelled": len(lab),
            "non_urgent": sum(r["vet_label"] == "non-urgent" for r in lab),
            "overrides": sum(r["system_check"] in ("Too high", "Too low") for r in lab),
            "agreement": (checks["Correct"] / len(lab)) if lab else None}

# Clinical sign-off: these components must be approved by a veterinary panel before real use.
GOVERNANCE_ITEMS = {
    "rules": "Red-flag rules and urgent wording",
    "temperature": "Species temperature limits",
    "guidance": "Seven first-aid guidance texts",
}
SIGNOFFS = {}

def sign_off(item, vet_name, decision="Approved", comment=""):
    if item not in GOVERNANCE_ITEMS or not (vet_name or "").strip():
        return False, "Choose an item and enter the reviewer's name."
    SIGNOFFS[item] = {"by": vet_name.strip(), "decision": decision, "comment": comment,
                      "at": dt.datetime.now().isoformat(timespec="seconds"), "version": VERSION}
    log("GOVERNANCE", "sign_off", item=item, by=vet_name.strip(), decision=decision)
    _save_store()
    return True, f"{GOVERNANCE_ITEMS[item]}: {decision.lower()} by {vet_name.strip()}."

def governance_status():
    return {k: SIGNOFFS.get(k) for k in GOVERNANCE_ITEMS}

def save_audit(path="audit_log.csv"):
    pd.DataFrame(AUDIT).to_csv(path, index=False)
    return path


# ---------- F) Owner & pet profiles and feedback (prototype store: JSON file next to the app) ----------
import json
STORE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app_store.json")
PROFILES, FEEDBACK = {}, []

def _load_store():
    try:
        with open(STORE_PATH) as f:
            data = json.load(f)
        PROFILES.update(data.get("profiles", {})); FEEDBACK.extend(data.get("feedback", []))
        SIGNOFFS.update(data.get("signoffs", {}))
    except (OSError, ValueError):
        pass

def _save_store():
    try:
        with open(STORE_PATH, "w") as f:
            json.dump({"profiles": PROFILES, "feedback": FEEDBACK, "signoffs": SIGNOFFS}, f, indent=1)
    except OSError:
        pass   # read-only host: data stays in memory for this run

_load_store()

def create_profile(owner_name, phone=""):
    code = "OWN-" + uuid.uuid4().hex[:6].upper()
    PROFILES[code] = {"code": code, "owner_name": owner_name.strip(), "phone": phone.strip(), "pets": {},
                      "created": dt.datetime.now().isoformat(timespec="seconds")}
    _save_store()
    return code

def get_profile(code):
    return PROFILES.get((code or "").strip().upper())

def update_profile(code, owner_name, phone):
    p = get_profile(code)
    if p:
        p["owner_name"], p["phone"] = owner_name.strip(), phone.strip(); _save_store()
    return p

def save_pet(code, name, species, age, breed="", sex="", weight_kg=None, notes="", pet_id=None):
    p = get_profile(code)
    if p is None:
        return None
    pet_id = pet_id or "PET-" + uuid.uuid4().hex[:6].upper()
    p["pets"][pet_id] = {"pet_id": pet_id, "name": name.strip(), "species": species, "age": age, "breed": breed.strip(),
                         "sex": sex, "weight_kg": weight_kg, "notes": notes.strip()}
    _save_store()
    return pet_id

def remove_pet(code, pet_id):
    p = get_profile(code)
    if p and pet_id in p["pets"]:
        del p["pets"][pet_id]; _save_store()

def pet_cases(pet_id):
    return sorted((c for c in CASES.values() if c.get("pet_id") == pet_id), key=lambda c: c["time"], reverse=True)

def add_feedback(case_id, source, helpful=None, stars=None, comment="", system_check=None):
    """source: 'owner' (helpful thumbs + 1-5 ease rating) or 'vet' (verdict on the automatic urgency)."""
    c = CASES.get(case_id, {})
    FEEDBACK.append({"time": dt.datetime.now().isoformat(timespec="seconds"), "case_id": case_id, "source": source,
                     "level": c.get("level"), "species": c.get("species"), "helpful": helpful, "stars": stars,
                     "system_check": system_check, "comment": (comment or "").strip()})
    _save_store()
    log(case_id, f"{source}_feedback", helpful=helpful, stars=stars, system_check=system_check)

def feedback_summary():
    own = [f for f in FEEDBACK if f["source"] == "owner"]
    vet = [f for f in FEEDBACK if f["source"] == "vet"]
    helpful = [f["helpful"] for f in own if f["helpful"] is not None]
    stars = [f["stars"] for f in own if f["stars"]]
    return {"owner_n": len(own), "helpful_rate": (sum(helpful) / len(helpful)) if helpful else None,
            "avg_stars": (sum(stars) / len(stars)) if stars else None, "vet_n": len(vet),
            "vet_checks": dict(Counter(f["system_check"] for f in vet))}

