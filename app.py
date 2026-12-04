import html
import pandas as pd
import streamlit as st
import backend as B

try:
    from streamlit_geolocation import streamlit_geolocation
    HAS_GPS = True
except ImportError:
    HAS_GPS = False

st.set_page_config(page_title="VetCare · Emergency Triage", page_icon=":material/pets:", layout="centered")

# ------------------------------------------------------------------ design system
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, [class*="css"], .stMarkdown, button, input, textarea, select {font-family:'Inter',-apple-system,'Segoe UI',Roboto,sans-serif}
#MainMenu, footer, header[data-testid="stHeader"] {visibility:hidden;height:0}
.block-container{max-width:880px;padding-top:1.1rem;padding-bottom:3rem}
.ms{font-family:'Material Symbols Rounded';font-weight:400;font-style:normal;line-height:1;vertical-align:middle;font-size:1.25em;
    -webkit-font-feature-settings:'liga';font-feature-settings:'liga'}
/* app bar */
.appbar{display:flex;align-items:center;justify-content:space-between;padding:.2rem 0 .9rem;border-bottom:1px solid #e5e7eb;margin-bottom:.9rem}
.brand{display:flex;align-items:center;gap:.7rem}
.logo{width:42px;height:42px;border-radius:12px;background:linear-gradient(135deg,#1e40af,#3b82f6);color:#fff;display:flex;align-items:center;justify-content:center}
.logo .ms{font-size:26px}
.brand .name{font-weight:700;font-size:1.2rem;color:#0f172a;letter-spacing:-.01em}
.brand .tagline{font-size:.82rem;color:#64748b;margin-top:-2px}
.user{display:flex;align-items:center;gap:.5rem;font-size:.9rem;color:#334155;font-weight:500}
.av{width:34px;height:34px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;font-weight:600;font-size:.85rem;color:#fff;flex:none}
/* typography */
.ph h2{font-size:1.45rem;font-weight:700;color:#0f172a;margin:.6rem 0 0;letter-spacing:-.015em;padding:0}
.ph p{color:#64748b;margin:.2rem 0 .8rem;font-size:.95rem}
.step{display:flex;align-items:center;gap:.6rem;font-weight:600;color:#0f172a;font-size:1rem;margin-bottom:.2rem}
.step .n{width:26px;height:26px;border-radius:50%;background:#eff6ff;color:#1d4ed8;display:inline-flex;align-items:center;justify-content:center;font-size:.85rem;font-weight:700}
.muted{color:#64748b;font-size:.88rem}
.label{font-size:.78rem;text-transform:uppercase;letter-spacing:.06em;color:#64748b;font-weight:600;margin:.6rem 0 .35rem}
/* status banner */
.status{display:flex;gap:1rem;align-items:flex-start;border-radius:14px;padding:1rem 1.15rem;border:1px solid var(--bd);background:var(--bg);margin:.2rem 0 .8rem}
.status .ic{width:44px;height:44px;border-radius:12px;background:var(--c);color:#fff;display:flex;align-items:center;justify-content:center;flex:none}
.status .ic .ms{font-size:26px}
.status .who{font-size:.82rem;color:#475569;font-weight:500}
.status .t{font-size:1.25rem;font-weight:700;color:var(--c);line-height:1.25}
.status .s{color:#334155;font-size:.93rem;margin-top:.15rem}
/* advice */
.advice{border-radius:12px;background:#f8fafc;border:1px solid #e2e8f0;padding:.85rem 1rem}
.advice .h{font-weight:600;color:#0f172a;display:flex;gap:.45rem;align-items:center}
.advice .b{color:#334155;margin-top:.25rem;font-size:.94rem}
/* clinic rows */
.clinic{display:flex;justify-content:space-between;align-items:center;gap:1rem;border:1px solid #e5e7eb;border-radius:12px;padding:.8rem 1rem;margin:.45rem 0;background:#fff}
.clinic .n{font-weight:600;color:#0f172a}
.clinic .k{color:#64748b;font-size:.86rem;margin-top:.15rem;display:flex;gap:.9rem;flex-wrap:wrap}
.clinic .k span{display:inline-flex;gap:.25rem;align-items:center}
.tag{display:inline-block;font-size:.72rem;font-weight:600;padding:.1rem .45rem;border-radius:6px;margin-left:.4rem;vertical-align:middle}
.tag.ok{background:#dcfce7;color:#166534} .tag.warn{background:#fef3c7;color:#92400e}
a.dir{flex:none;text-decoration:none;border:1px solid #cbd5e1;border-radius:10px;padding:.45rem .8rem;color:#1e40af;font-weight:600;font-size:.88rem;display:inline-flex;gap:.3rem;align-items:center}
a.dir:hover{background:#eff6ff;border-color:#93c5fd}
/* pet cards */
.pet{display:flex;gap:.75rem;align-items:center;padding:.1rem 0 .3rem}
.pet .n{font-weight:600;color:#0f172a}
.pet .k{color:#64748b;font-size:.85rem}
.dot{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:.35rem;vertical-align:middle}
.foot{color:#94a3b8;font-size:.8rem;text-align:center;margin-top:2rem}
/* buttons */
.stButton>button,.stLinkButton>a,.stFormSubmitButton>button{border-radius:10px;font-weight:600}
.st-key-home_check button,[class*="st-key-amb_"] button,.st-key-check button{background:#dc2626;border-color:#dc2626;color:#fff;padding:.65rem 0}
.st-key-home_check button:hover,[class*="st-key-amb_"] button:hover,.st-key-check button:hover{background:#b91c1c;border-color:#b91c1c;color:#fff}
[data-testid="stMetric"]{background:#fff}
</style>""", unsafe_allow_html=True)

ss = st.session_state
for k, v in {"nav": "home", "case": None, "use_gps": True, "owner": None, "fb_done": set(), "editing": None}.items():
    ss.setdefault(k, v)
def go(p): ss.nav = p
esc = html.escape
profile = B.get_profile(ss.owner)
ms = lambda name: f"<span class='ms'>{name}</span>"

SITUATIONS = {":material/pulmonology: Breathing": "struggling to breathe", ":material/bolt: Seizure": "had a seizure",
              ":material/bloodtype: Bleeding": "heavy bleeding", ":material/airline_seat_flat: Collapsed": "collapsed cannot stand",
              ":material/skull: Poisoning": "possible poison", ":material/sick: Vomiting / diarrhea": "vomiting and diarrhea",
              ":material/no_meals: Not eating / tired": "loss of appetite tiredness", ":material/visibility: Eye problem": "watery eye eye discharge",
              ":material/healing: Skin / itching": "itching scratching skin rashes", ":material/help: Not sure": ""}
LEVEL = {"EMERGENCY": ("#dc2626", "#fef2f2", "#fecaca", "warning", "Emergency — act now",
                       "Contact a veterinarian immediately. Keep your animal calm and request transport if needed."),
         "POSSIBLY NOT AN EMERGENCY": ("#16a34a", "#f0fdf4", "#bbf7d0", "check_circle", "Probably not an emergency",
                                      "Keep watching closely. If anything gets worse, treat it as an emergency."),
         "UNAVAILABLE": ("#475569", "#f8fafc", "#e2e8f0", "help", "We couldn't assess this",
                         "Add more details, or call a veterinarian to be safe.")}
PRI_COLOR = {"Critical": "red", "High": "orange", "Medium": "yellow", "Low": "green", "Unknown": "gray"}
AV_COLORS = ["#2563eb", "#7c3aed", "#0891b2", "#059669", "#d97706", "#db2777"]


def avatar(name, size=34):
    initials = "".join(w[0] for w in name.split()[:2]).upper() or "?"
    color = AV_COLORS[sum(map(ord, name)) % len(AV_COLORS)]
    return f"<span class='av' style='background:{color};width:{size}px;height:{size}px'>{esc(initials)}</span>"


def page_header(title, subtitle=""):
    st.markdown(f"<div class='ph'><h2>{title}</h2>" + (f"<p>{subtitle}</p>" if subtitle else "") + "</div>", unsafe_allow_html=True)


def step(n, title):
    st.markdown(f"<div class='step'><span class='n'>{n}</span>{title}</div>", unsafe_allow_html=True)


# ------------------------------------------------------------------ app bar + navigation
who = (f"{avatar(profile['owner_name'])}<span>{esc(profile['owner_name'])}</span>" if profile
       else f"<span class='av' style='background:#e2e8f0;color:#475569'>{ms('person')}</span><span>Guest</span>")
st.markdown(f"<div class='appbar'><div class='brand'><div class='logo'>{ms('pets')}</div><div><div class='name'>VetCare</div>"
            f"<div class='tagline'>Veterinary emergency triage · Jeddah</div></div></div><div class='user'>{who}</div></div>",
            unsafe_allow_html=True)
NAV = {"home": ":material/home: Home", "report": ":material/monitor_heart: Check", "pets": ":material/pets: My pets",
       "clinics": ":material/local_hospital: Clinics", "vet": ":material/stethoscope: Clinician"}
st.segmented_control("Navigation", list(NAV), format_func=NAV.get, key="nav", required=True,
                     label_visibility="collapsed", width="stretch")
page = ss.nav


# ------------------------------------------------------------------ shared components
def location_picker(key):
    lat = lon = None
    if HAS_GPS and ss.use_gps:
        c1, c2 = st.columns([1, 11], vertical_alignment="center")
        with c1:
            loc = streamlit_geolocation()
        if loc and loc.get("latitude") is not None:
            lat, lon = loc["latitude"], loc["longitude"]
            with c2.container(horizontal=True, vertical_alignment="center"):
                st.markdown(f":green-badge[:material/my_location: Live location on] "
                            f"<span class='muted'>±{loc.get('accuracy') or 0:.0f} m</span>", unsafe_allow_html=True)
                st.button("Use a district instead", key=f"nogps_{key}", type="tertiary", on_click=lambda: ss.update(use_gps=False))
            return None, lat, lon
        c2.markdown("<span class='muted'>Tap the target to share your location, or choose your district.</span>", unsafe_allow_html=True)
    elif HAS_GPS:
        st.button("Use my live location", icon=":material/my_location:", key=f"gps_{key}", type="tertiary",
                  on_click=lambda: ss.update(use_gps=True))
    area = st.selectbox("District", B.AREAS, key=f"area_{key}", label_visibility="collapsed")
    return area, lat, lon


def clinic_rows(clinics, u_lat, u_lon, n=2):
    for c in clinics[:n]:
        tag = "<span class='tag ok'>24/7</span>" if c["emergency_24h"] else "<span class='tag warn'>Call ahead</span>"
        st.markdown(
            f"<div class='clinic'><div><div class='n'>{esc(c['name'])}{tag}</div><div class='k'>"
            f"<span>{ms('directions_car')} {c['distance_km']} km · ~{c['eta_min']} min</span>"
            f"<span>{ms('star')} {c['rating']}</span><span>{ms('call')} {esc(c['phone'])}</span></div></div>"
            f"<a class='dir' href='{esc(c['maps_url'])}' target='_blank'>{ms('near_me')} Directions</a></div>",
            unsafe_allow_html=True)
    with st.expander("View on map", icon=":material/map:"):
        pts = [{"lat": c["lat"], "lon": c["lon"], "color": "#dc2626", "size": 300} for c in clinics[:n]]
        pts.append({"lat": u_lat, "lon": u_lon, "color": "#2563eb", "size": 350})
        st.map(pd.DataFrame(pts), latitude="lat", longitude="lon", color="color", size="size")
        st.caption("Blue: your location · Red: clinics")


def ambulance_card(r):
    d = r.get("dispatch")
    with st.container(border=True):
        if not d:
            c1, c2 = st.columns([3, 2], vertical_alignment="center")
            c1.markdown("**Need transport?**  \n<span class='muted'>Request the nearest veterinary ambulance.</span>", unsafe_allow_html=True)
            with c2:
                if st.button("Call ambulance", icon=":material/ambulance:", width="stretch", key=f"amb_{r['case_id']}"):
                    B.request_ambulance(r["case_id"]); st.rerun()
        else:
            st.markdown(f":material/ambulance: **Ambulance {d['status'].lower()}** <span class='muted'>· unit {d['unit_id']}</span>",
                        unsafe_allow_html=True)
            st.progress(d["progress"], text=f"ETA {d['eta_min']} min · {d['remaining_km']} km away")
        st.caption("Prototype: ambulance dispatch is simulated. In a real emergency, also phone the clinic.")


def feedback_card(r):
    cid = r["case_id"]
    with st.container(border=True):
        if cid in ss.fb_done:
            st.markdown(":material/favorite: **Thank you.** Your feedback helps us improve VetCare.")
            return
        c1, c2 = st.columns([3, 1], vertical_alignment="center")
        c1.markdown("**Was this result helpful?**")
        with c2:
            helpful = st.feedback("thumbs", key=f"fb_h_{cid}")
        with st.expander("Tell us more (optional)"):
            st.markdown("<span class='muted'>How easy was VetCare to use?</span>", unsafe_allow_html=True)
            stars = st.feedback("stars", key=f"fb_s_{cid}")
            comment = st.text_area("What could we improve?", key=f"fb_c_{cid}", height=80)
        if st.button("Send feedback", key=f"fb_b_{cid}", type="secondary"):
            if helpful is None and stars is None and not comment.strip():
                st.warning("Choose a thumb or a star rating, or write a comment first.")
                return
            B.add_feedback(cid, "owner", helpful=None if helpful is None else bool(helpful),
                           stars=None if stars is None else stars + 1, comment=comment)
            ss.fb_done.add(cid); st.rerun()


def status_banner(r):
    c, bg, bd, icon_, title, sub = LEVEL[r["level"]]
    subject = esc(r.get("pet_name") or r["species"].title())
    st.markdown(f"<div class='status' style='--c:{c};--bg:{bg};--bd:{bd}'><div class='ic'>{ms(icon_)}</div>"
                f"<div><div class='who'>{subject} · {esc(r['species'])}</div><div class='t'>{title}</div>"
                f"<div class='s'>{sub}</div></div></div>", unsafe_allow_html=True)


def result_view(r):
    status_banner(r)
    pri = r["vet_priority"] or r["draft_priority"]
    m1, m2, m3 = st.columns(3)
    m1.metric("Priority", pri, border=True)
    m2.metric("Model risk", "—" if r["p_dangerous"] is None else f"{r['p_dangerous']:.0%}", border=True)
    m3.metric("Signs recognised", len(r["symptoms"]), border=True)

    clean = lambda x: x.split(": ", 1)[-1].strip("'").replace("[", "(").replace("]", ")")
    badges = [f":red-badge[:material/warning: {clean(x)}]" for x in r["urgent_reasons"]]
    badges += [f":blue-badge[{x}]" for x in r.get("model_drivers", []) if x not in str(r["urgent_reasons"])]
    if badges:
        st.markdown("<div class='label'>Why this result</div>", unsafe_allow_html=True)
        st.markdown(" ".join(badges))

    st.markdown("<div class='label'>Recommended action</div>", unsafe_allow_html=True)
    g = r["guidance"]
    head, body = (g["topic"], g["text"]) if g else ("Speak to a veterinarian", "Please contact a veterinarian for advice.")
    st.markdown(f"<div class='advice'><div class='h'>{ms('medical_services')} {esc(head)}</div><div class='b'>{esc(body)}</div></div>",
                unsafe_allow_html=True)
    if r["level"] == "EMERGENCY":
        st.space("small"); ambulance_card(r)
    if r["clinics"]:
        st.markdown("<div class='label'>Nearest suitable clinics</div>", unsafe_allow_html=True)
        clinic_rows(r["clinics"], r["lat"], r["lon"])
    st.space("small")
    feedback_card(r)
    c1, c2 = st.columns(2)
    c1.button("Add more details", icon=":material/edit_note:", key="upd", width="stretch",
              on_click=lambda: ss.update(editing=ss.case, case=None))
    c2.button("Start a new check", icon=":material/add:", key="new", width="stretch",
              on_click=lambda: ss.update(case=None, editing=None))
    st.markdown(f"<div class='foot'>Case {r['case_id']} · A veterinarian will review this result. "
                "VetCare supports, and never replaces, professional care.</div>", unsafe_allow_html=True)


def pet_status(p):
    last = B.pet_cases(p["pet_id"])
    if not last:
        return "<span class='dot' style='background:#cbd5e1'></span>No checks yet"
    c = LEVEL[last[0]["level"]][0]
    return f"<span class='dot' style='background:{c}'></span>{LEVEL[last[0]['level']][4]} · {last[0]['time'][5:16].replace('T', ' ')}"


@st.dialog("Add a pet", icon=":material/pets:")
def add_pet_dialog():
    with st.form("add_pet", border=False):
        c1, c2 = st.columns(2)
        name = c1.text_input("Pet name")
        sp = c2.selectbox("Animal", B.SPECIES, index=B.SPECIES.index("dog"))
        c3, c4, c5 = st.columns(3)
        age = c3.selectbox("Age", ["young", "adult", "old"], index=1)
        sex = c4.selectbox("Sex", ["—", "Male", "Female"])
        w = c5.number_input("Weight (kg)", 0.0, 2000.0, 0.0, step=0.1)
        breed = st.text_input("Breed", placeholder="Optional")
        notes = st.text_area("Health notes", placeholder="Allergies, conditions, medication (optional)", height=80)
        if st.form_submit_button("Save pet", type="primary", width="stretch"):
            if not name.strip():
                st.error("Please enter a name."); return
            B.save_pet(ss.owner, name, sp, age, breed, "" if sex == "—" else sex, w or None, notes)
            st.rerun()


# ------------------------------------------------------------------ pages
if page == "home":
    with st.container(border=True):
        st.markdown("<div class='ph'><h2>Is your animal unwell?</h2><p>Answer three quick questions and get clear guidance, "
                    "the nearest suitable clinic and, if needed, an ambulance.</p></div>", unsafe_allow_html=True)
        st.button("Start a check", icon=":material/monitor_heart:", on_click=go, args=("report",), type="primary",
                  width="stretch", key="home_check")
    st.space("small")
    a, b, c = st.columns(3)
    for col, (icon_, title, text, target) in zip((a, b, c), [
            ("local_hospital", "Find a clinic", "Open clinics near you", "clinics"),
            ("pets", "My pets", "Save pets for faster checks", "pets"),
            ("stethoscope", "Clinician", "Review and confirm cases", "vet")]):
        with col.container(border=True):
            st.markdown(f"<div class='step'>{ms(icon_)} {title}</div><div class='muted'>{text}</div>", unsafe_allow_html=True)
            st.button("Open", key=f"tile_{target}", on_click=go, args=(target,), type="tertiary", icon=":material/arrow_forward:")
    if profile and profile["pets"]:
        st.markdown("<div class='label'>Your pets</div>", unsafe_allow_html=True)
        cols = st.columns(2)
        for i, p in enumerate(profile["pets"].values()):
            with cols[i % 2].container(border=True):
                st.markdown(f"<div class='pet'>{avatar(p['name'], 40)}<div><div class='n'>{esc(p['name'])}</div>"
                            f"<div class='k'>{pet_status(p)}</div></div></div>", unsafe_allow_html=True)
    if ss.case in B.CASES:
        st.markdown("<div class='label'>Latest check</div>", unsafe_allow_html=True)
        status_banner(B.CASES[ss.case])
        st.button("View full result", key="home_open", on_click=go, args=("report",), type="tertiary", icon=":material/arrow_forward:")
    st.markdown("<div class='foot'>Research prototype · decision support only · a veterinarian makes the final decision</div>",
                unsafe_allow_html=True)

elif page == "report":
    if ss.case in B.CASES:
        page_header("Assessment result")
        result_view(B.CASES[ss.case])
    else:
        editing = ss.editing
        page_header("New check" if not editing else "Update check",
                    "Three quick steps. Choose what fits best — you can add details at the end.")
        pets = list(profile["pets"].values()) if profile else []
        with st.container(border=True):
            step(1, "Which animal?")
            opts = [f":material/pets: {p['name']}" for p in pets] + [":material/add: Another animal"]
            choice = st.pills("Animal", opts, default=opts[0], key="pet_pick", label_visibility="collapsed") or opts[0]
            pet = pets[opts.index(choice)] if choice in opts[:-1] else None
            if pet is None:
                c1, c2 = st.columns([3, 2])
                species = c1.selectbox("Species", B.SPECIES, index=B.SPECIES.index("dog"))
                with c2:
                    age = st.segmented_control("Age", ["young", "adult", "old"], default="adult", width="stretch") or "adult"
            else:
                species, age = pet["species"], pet["age"]
                st.markdown(f"<span class='muted'>{esc(pet['species'].title())} · {esc(pet['age'])}"
                            + (f" · {esc(pet['notes'])}" if pet["notes"] else "") + "</span>", unsafe_allow_html=True)
        with st.container(border=True):
            step(2, "What is happening?")
            sit = st.pills("Situation", list(SITUATIONS), default=":material/help: Not sure", key="sit",
                           label_visibility="collapsed") or ":material/help: Not sure"
            text = st.text_area("Describe it in your own words", placeholder="Optional — e.g. he is throwing up and will not eat", height=90)
            with st.expander("Temperature and other signs (optional)"):
                temp = st.number_input("Temperature °F (0 = unknown)", 0.0, 115.0, 0.0, step=0.1)
                picked = st.multiselect("Other signs you noticed", sorted(B.keep))
        with st.container(border=True):
            step(3, "Where are you?")
            area, lat, lon = location_picker("report")
        if st.button("Check now", icon=":material/search:", type="primary", width="stretch", key="check"):
            try:
                r = B.assess(species, SITUATIONS[sit] + " " + text, picked, temp or None, age, area,
                             editing if editing in B.CASES else None, contact_given=bool(profile and profile["phone"]),
                             lat=lat, lon=lon, pet=pet, owner_code=ss.owner)
                ss.case, ss.editing = r["case_id"], None
                st.rerun()
            except Exception as ex:
                st.error(f"We could not complete the check ({ex}). Please contact a veterinarian directly.")

elif page == "pets":
    if not profile:
        page_header("My pets", "Create a profile to save your pets and check them faster.")
        with st.container(border=True):
            with st.form("new_profile", border=False):
                name = st.text_input("Your name")
                phone = st.text_input("Phone", placeholder="Optional — so a clinic can call you back")
                if st.form_submit_button("Create profile", type="primary", width="stretch"):
                    if name.strip():
                        ss.owner = B.create_profile(name, phone); st.rerun()
                    else:
                        st.error("Please enter your name.")
        with st.expander("I already have a profile code", icon=":material/key:"):
            c1, c2 = st.columns([3, 1], vertical_alignment="bottom")
            code = c1.text_input("Profile code", placeholder="OWN-XXXXXX")
            if c2.button("Load", width="stretch") and code:
                if B.get_profile(code): ss.owner = code.strip().upper(); st.rerun()
                else: st.error("Code not found.")
    else:
        c1, c2 = st.columns([3, 1], vertical_alignment="bottom")
        with c1:
            page_header("My pets", f"Profile code <b>{profile['code']}</b> — use it to load your pets on another visit.")
        if c2.button("Add pet", icon=":material/add:", type="primary", width="stretch", key="add_pet_btn"):
            add_pet_dialog()
        if not profile["pets"]:
            with st.container(border=True):
                st.markdown(f"<div style='text-align:center;padding:1rem'>{ms('pets')}<div class='n' style='font-weight:600;margin-top:.4rem'>"
                            "No pets yet</div><div class='muted'>Add your first pet to speed up future checks.</div></div>",
                            unsafe_allow_html=True)
        cols = st.columns(2)
        for i, p in enumerate(list(profile["pets"].values())):
            with cols[i % 2].container(border=True):
                facts = " · ".join(x for x in [p["species"].title(), p["breed"], p["sex"], p["age"],
                                               f"{p['weight_kg']:g} kg" if p["weight_kg"] else ""] if x)
                st.markdown(f"<div class='pet'>{avatar(p['name'], 44)}<div><div class='n'>{esc(p['name'])}</div>"
                            f"<div class='k'>{esc(facts)}</div></div></div>", unsafe_allow_html=True)
                if p["notes"]:
                    st.markdown(f"<div class='muted' style='margin-top:.4rem'>{ms('description')} {esc(p['notes'])}</div>",
                                unsafe_allow_html=True)
                st.markdown(f"<div class='muted' style='margin-top:.4rem'>{pet_status(p)}</div>", unsafe_allow_html=True)
                st.button("Remove", key=f"rm_{p['pet_id']}", type="tertiary", icon=":material/delete:",
                          on_click=B.remove_pet, args=(ss.owner, p["pet_id"]))
        with st.expander("Profile settings", icon=":material/settings:"):
            n = st.text_input("Your name", profile["owner_name"], key="edit_name")
            ph = st.text_input("Your phone", profile["phone"], key="edit_phone")
            c1, c2 = st.columns(2)
            if c1.button("Save changes", width="stretch"): B.update_profile(ss.owner, n, ph); st.rerun()
            c2.button("Sign out", width="stretch", icon=":material/logout:", on_click=lambda: ss.update(owner=None, case=None))

elif page == "clinics":
    page_header("Find a clinic", "Clinics filtered by animal type and sorted by distance.")
    with st.container(border=True):
        c1, c2 = st.columns([3, 2], vertical_alignment="bottom")
        sp = c1.selectbox("Animal", B.SPECIES, index=B.SPECIES.index("dog"))
        emerg = c2.toggle("Open 24/7 only")
        area, lat, lon = location_picker("clinics")
    rows = B.find_clinics(sp, area, emergency_only=emerg, lat=lat, lon=lon)
    u_lat, u_lon, _ = B.resolve_coordinates(area, lat, lon)
    if rows: clinic_rows(rows, u_lat, u_lon, n=len(rows))
    else: st.info("No suitable clinic found. Please call a veterinarian directly.")
    st.markdown("<div class='foot'>Demo clinic directory (not verified) · straight-line distances</div>", unsafe_allow_html=True)

else:
    page_header("Clinician portal", "Review incoming cases, confirm priority and track feedback.")
    cs = list(B.CASES.values()); order = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3, "Unknown": 4}
    a, b, c, d = st.columns(4)
    a.metric("Cases", len(cs), border=True)
    b.metric("Emergencies", sum(x["level"] == "EMERGENCY" for x in cs), border=True)
    c.metric("To review", sum(not x["vet_priority"] for x in cs), border=True)
    d.metric("Ambulances", sum(bool(x.get("dispatch")) for x in cs), border=True)
    t1, t2, t3, t4, t5 = st.tabs([":material/inbox: Queue", ":material/rate_review: Review", ":material/ambulance: Dispatch",
                                  ":material/insights: Feedback", ":material/history: Audit log"])
    with t1:
        if cs:
            df = pd.DataFrame([dict(Case=x["case_id"], Pet=x.get("pet_name") or "—", Animal=x["species"], Result=x["level"].title(),
                                    Priority=x["vet_priority"] or x["draft_priority"], Status="Reviewed" if x["vet_priority"] else "Waiting",
                                    Ambulance=(x["dispatch"] or {}).get("status", "—"), Signs=", ".join(x["symptoms"])) for x in cs])
            st.dataframe(df.sort_values("Priority", key=lambda s: s.map(order)), hide_index=True, width="stretch")
        else: st.info("No cases yet.", icon=":material/inbox:")
    with t2:
        if not cs: st.info("No cases yet.", icon=":material/inbox:")
        else:
            cid = st.selectbox("Case", list(B.CASES)); c = B.CASES[cid]
            status_banner(c)
            info = " · ".join(f"{k.replace('_kg', ' (kg)')}: {v}" for k, v in (c.get("pet_info") or {}).items() if v)
            st.markdown(f"**Signs:** {', '.join(c['symptoms']) or 'none recognised'}  \n"
                        + (f"**Rules fired:** {'; '.join(c['urgent_reasons'])}  \n" if c["urgent_reasons"] else "")
                        + (f"**Pet notes:** {info}  \n" if info else "")
                        + f"**Draft priority:** :{PRI_COLOR.get(c['draft_priority'], 'gray')}-badge[{c['draft_priority']}]")
            st.caption("Suggested questions: " + " · ".join(c["questions"]))
            with st.form(f"review_{cid}", border=True):
                opts = ["Critical", "High", "Medium", "Low"]
                c1, c2 = st.columns(2)
                pri = c1.selectbox("Confirmed priority", opts, index=opts.index(c["vet_priority"] or (c["draft_priority"] if c["draft_priority"] in opts else "Medium")))
                name = c2.text_input("Clinician name")
                check = st.segmented_control("Was the automatic urgency right?", ["Correct", "Too high", "Too low"],
                                             default=c.get("system_check"), width="stretch")
                notes = st.text_area("Clinical notes", value=c["vet_notes"], height=90)
                if st.form_submit_button("Save review", type="primary", width="stretch"):
                    st.success(B.vet_review(cid, pri, notes, name or "vet", check), icon=":material/check_circle:")
    with t3:
        active = [x for x in cs if x.get("dispatch")]
        if not active: st.info("No ambulance requests yet.", icon=":material/ambulance:")
        else:
            cid = st.selectbox("Dispatched case", [x["case_id"] for x in active]); dd = B.CASES[cid]["dispatch"]
            st.progress(dd["progress"], text=f"Unit {dd['unit_id']} · {dd['status']} · {dd['remaining_km']} km · ETA {dd['eta_min']} min")
            c1, c2 = st.columns([3, 1], vertical_alignment="bottom")
            new = c1.selectbox("Update status (simulation)", list(B.DISPATCH_STAGES), index=list(B.DISPATCH_STAGES).index(dd["status"]))
            if c2.button("Update", width="stretch"): B.update_dispatch(cid, new); st.rerun()
    with t4:
        s = B.feedback_summary()
        a, b, c = st.columns(3)
        a.metric("Owner responses", s["owner_n"], border=True)
        b.metric("Found it helpful", "—" if s["helpful_rate"] is None else f"{s['helpful_rate']:.0%}", border=True)
        c.metric("Ease of use", "—" if s["avg_stars"] is None else f"{s['avg_stars']:.1f} / 5", border=True)
        if s["vet_n"]:
            st.markdown("**Clinician verdicts on automatic urgency:** " + " ".join(
                f":{ {'Correct': 'green', 'Too high': 'orange', 'Too low': 'red'}.get(k, 'gray') }-badge[{k}: {v}]"
                for k, v in s["vet_checks"].items()))
        if B.FEEDBACK:
            fb = pd.DataFrame(B.FEEDBACK)
            st.dataframe(fb, hide_index=True, width="stretch")
            st.download_button("Download feedback (CSV)", fb.to_csv(index=False), "feedback.csv", "text/csv", icon=":material/download:")
        else: st.info("No feedback yet.", icon=":material/insights:")
    with t5:
        if B.AUDIT:
            dl = pd.DataFrame(B.AUDIT); st.dataframe(dl, hide_index=True, width="stretch")
            st.download_button("Download audit log (CSV)", dl.to_csv(index=False), "audit_log.csv", "text/csv", icon=":material/download:")
        else: st.info("Nothing yet.", icon=":material/history:")

