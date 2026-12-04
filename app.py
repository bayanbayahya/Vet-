import html
import pandas as pd
import streamlit as st
import backend as B

try:
    from streamlit_geolocation import streamlit_geolocation
    HAS_GPS = True
except ImportError:          # app still works with district selection only
    HAS_GPS = False

st.set_page_config(page_title="VetCare Emergency Assistant", page_icon="🐾", layout="centered")
st.markdown("""<style>
.block-container{max-width:900px;padding-top:1rem}
.hero{text-align:center;padding:1.6rem 1rem;background:linear-gradient(135deg,#1e3a8a,#3b82f6);color:#fff;border-radius:14px;margin-bottom:1.2rem}
.hero h1{color:#fff;margin:.2rem 0;font-size:2rem} .hero p{margin:0;opacity:.95}
.big{border-radius:12px;padding:1.1rem 1.3rem;margin:.6rem 0;border-left:12px solid var(--c);background:var(--b)}
.big .t{font-size:1.6rem;font-weight:800;color:var(--c)} .big .s{font-size:1.05rem;color:#222;margin-top:.3rem}
.chip{display:inline-block;padding:.2rem .7rem;margin:.15rem .25rem;border-radius:999px;font-weight:600;font-size:.92rem}
.chip.m{background:#e0e7ff;color:#1e3a8a} .chip.r{background:#fde2e1;color:#b42318}
.card{border:1px solid #e5e7eb;border-left:6px solid #2563eb;border-radius:12px;padding:.9rem 1.1rem;margin:.6rem 0;background:#f8fafc}
.card .h{display:flex;justify-content:space-between;gap:1rem;flex-wrap:wrap}
.card .n{font-size:1.15rem;font-weight:700;color:#1e3a8a} .card .d{font-weight:700}
.card .l{margin-top:.3rem;color:#333}
.gps{background:#ecfdf3;color:#065f46;border-radius:10px;padding:.7rem 1rem;font-weight:600}
.stButton>button{border-radius:10px;font-weight:600}
</style>""", unsafe_allow_html=True)

ss = st.session_state
ss.setdefault("page", "home"); ss.setdefault("case", None); ss.setdefault("use_gps", True)
def go(p): ss.page = p
esc = html.escape

EMERG = {"Not sure / mild signs": "", "Difficulty breathing": "struggling to breathe", "Seizure / fits": "had a seizure",
         "Heavy bleeding": "heavy bleeding", "Collapsed / cannot stand": "collapsed cannot stand", "Poisoning": "possible poison",
         "Vomiting or diarrhea": "vomiting and diarrhea", "Skin itching / rash": "itching scratching skin rashes",
         "Eye problem": "watery eye eye discharge", "Not eating / tired": "loss of appetite tiredness"}
LEVEL = {"EMERGENCY": ("#b42318", "#fdf0ef", "🚨 CRITICAL / EMERGENCY CONDITION", "Immediate veterinary care or ambulance dispatch in Jeddah is recommended."),
         "POSSIBLY NOT AN EMERGENCY": ("#2e7d32", "#e8f5e9", "✅ Probably not an emergency", "Keep watching your animal. If it gets worse, treat it as an emergency."),
         "UNAVAILABLE": ("#546e7a", "#eceff1", "❓ We could not tell", "Not enough information. Please add details or call a vet.")}

st.markdown("<div class='hero'><div style='font-size:2.2rem'>🐾</div><h1>VetCare Emergency Assistant</h1><p>Tell us what is happening and we will guide you</p></div>", unsafe_allow_html=True)
nav = st.columns(4)
for c, (k, label) in zip(nav, [("home", "🏠 Home"), ("report", "🚨 Report"), ("clinics", "🏥 Clinics"), ("vet", "🩺 Vet area")]):
    c.button(label, on_click=go, args=(k,), width="stretch", type="primary" if ss.page == k else "secondary", key=f"nav_{k}")
st.divider()


def location_picker(key):
    """Live browser GPS (only if the owner taps the button and allows it) or a district fallback."""
    lat = lon = None
    if HAS_GPS and ss.use_gps:
        c1, c2 = st.columns([1, 2])
        with c1:
            st.caption("📡 Live Browser GPS")
            loc = streamlit_geolocation()
        if loc and loc.get("latitude") is not None:
            lat, lon = loc["latitude"], loc["longitude"]
            acc = f" (±{loc['accuracy']:.0f}m)" if loc.get("accuracy") else ""
            c2.markdown(f"<div class='gps'>📍 GPS Active: <code>{lat:.5f}, {lon:.5f}</code>{acc}</div>", unsafe_allow_html=True)
            c2.button("Use District Instead", key=f"nogps_{key}", on_click=lambda: ss.update(use_gps=False))
        else:
            c2.info("Tap the target button to share your location, or choose a district below.")
    elif HAS_GPS:
        st.button("📡 Use my live GPS location", key=f"gps_{key}", on_click=lambda: ss.update(use_gps=True))
    area = st.selectbox("Your district" if lat is None else "District (used only if GPS is off)", B.AREAS, key=f"area_{key}")
    return area, lat, lon


def clinic_cards(clinics, user_lat, user_lon, n=3):
    for c in clinics[:n]:
        status = "🟢 24/7 Emergency (listed)" if c["emergency_24h"] else "🟠 Regular hours - call ahead"
        st.markdown(f"""<div class='card'><div class='h'><span class='n'>🏥 {esc(c['name'])}</span>
<span class='d'>🚗 {c['distance_km']} km (~{c['eta_min']} min)</span></div>
<div class='l'>📍 {esc(c['address'])} ({esc(c['district'])}) · ⭐ {c['rating']}/5 · {status}</div>
<div class='l'>🩺 <b>Services:</b> {esc(c['services'])}</div>
<div class='l'>📞 <b>Phone:</b> {esc(c['phone'])}</div></div>""", unsafe_allow_html=True)
        st.link_button(f"🗺️ Open Directions to {c['name']}", c["maps_url"], width="stretch")
    pts = [{"lat": c["lat"], "lon": c["lon"], "color": "#d62728", "size": 300} for c in clinics[:n]]
    pts.append({"lat": user_lat, "lon": user_lon, "color": "#1f77b4", "size": 350})
    st.map(pd.DataFrame(pts), latitude="lat", longitude="lon", color="color", size="size")
    st.caption("🔴 clinics · 🔵 your location. Demo clinic list (static, not verified); straight-line distances. Always call ahead.")


def ambulance_panel(r):
    d = r.get("dispatch")
    st.warning("🚨 **Critical / Emergency Case Detected** — Request the nearest Jeddah veterinary ambulance.")
    if not d:
        if st.button("🚑 Call an Ambulance", type="primary", width="stretch", key=f"amb_{r['case_id']}"):
            B.request_ambulance(r["case_id"]); st.rerun()
        st.caption("Prototype: dispatch is simulated with demo units. In a real emergency, phone the clinic directly.")
        return
    st.subheader("🚑 Ambulance dispatch (simulation)")
    a, b, c = st.columns(3)
    a.metric("Unit", d["unit_id"]); b.metric("Status", d["status"]); c.metric("ETA", f"{d['eta_min']} min")
    st.progress(d["progress"], text=f"{d['remaining_km']} km remaining · base: {d['base']}")
    st.map(pd.DataFrame([{"lat": r["lat"], "lon": r["lon"], "color": "#1f77b4", "size": 150},
                         {"lat": d["cur_lat"], "lon": d["cur_lon"], "color": "#ff7f0e", "size": 150}]),
           latitude="lat", longitude="lon", color="color", size="size", zoom=12)
    st.caption("🔵 animal location · 🟠 ambulance. Demo units only - no real crew is contacted.")


def result_view(r):
    col, bg, title, sub = LEVEL[r["level"]]
    st.markdown(f"<div class='big' style='--c:{col};--b:{bg}'><div class='t'>{title}</div><div class='s'>{sub}</div></div>", unsafe_allow_html=True)
    pri = r["vet_priority"] or r["draft_priority"]
    m1, m2, m3 = st.columns(3)
    m1.metric("Triage Priority", pri)
    m2.metric("ML Emergency Risk", "n/a" if r["p_dangerous"] is None else f"{r['p_dangerous']:.0%}")
    m3.metric("Selected Symptoms", len(r["symptoms"]))
    if r["p_dangerous"] is not None:
        st.progress(min(1.0, r["p_dangerous"]), text=f"Random Forest Emergency Probability: {r['p_dangerous']:.1%}")

    syms = ", ".join(r["symptoms"]) or "none recognised"
    if r["level"] == "EMERGENCY":
        why = ("safety rules fired: " + "; ".join(r["urgent_reasons"])) if r["urgent_reasons"] \
            else f"the Random Forest classifier predicts a {r['p_dangerous']:.0%} emergency risk"
        st.markdown(f"**Selected symptoms:** {esc(syms)}. Classified as **EMERGENCY ({pri})** because {esc(why)}.")
    else:
        st.markdown(f"**Selected symptoms:** {esc(syms)}. {esc(B.explain(r).split('. ', 1)[-1])}")
    chips = "".join(f"<span class='chip r'>⚠️ {esc(x)}</span>" for x in r["urgent_reasons"])
    chips += "".join(f"<span class='chip m'>{esc(x)}</span>" for x in r.get("model_drivers", []))
    if chips:
        st.markdown(f"<b>Model Feature Drivers:</b> {chips}", unsafe_allow_html=True)
    st.caption(f"📍 Location used: {r['location_label']}")

    g = r["guidance"]
    st.subheader("What to do now")
    if g: st.info(f"**{g['topic']}** - {g['text']}")
    else: st.warning("Please contact a veterinary professional.")

    if r["level"] == "EMERGENCY":
        st.divider(); ambulance_panel(r)
    if r["clinics"]:
        st.subheader("Nearest suitable clinics")
        clinic_cards(r["clinics"], r["lat"], r["lon"])

    with st.expander("More details"):
        st.write(f"Case number: **{r['case_id']}** (version {r['version']})")
        st.write(f"Priority (provisional, a vet confirms): **{pri}**")
        st.write("Questions a vet may ask: " + " · ".join(r["questions"]))
    st.button("Add more information to this case", on_click=go, args=("report",), key=f"more_{ss.page}")


if ss.page == "home":
    st.markdown("### Is your animal in danger right now?")
    st.button("🚨  REPORT AN EMERGENCY", on_click=go, args=("report",), type="primary", width="stretch", key="home_report")
    c1, c2 = st.columns(2)
    c1.button("🏥 Find a clinic", on_click=go, args=("clinics",), width="stretch", key="home_clinics")
    c2.button("🩺 Vet area", on_click=go, args=("vet",), width="stretch", key="home_vet")
    st.markdown("**How it works**\n1. Tell us the animal and what you see\n2. We check for danger signs and estimate the risk\n3. You get clear steps, the nearest suitable clinic and, for emergencies, an ambulance request\n4. A veterinarian reviews your case")
    if ss.case in B.CASES:
        st.divider(); st.subheader("Your last case"); result_view(B.CASES[ss.case])
    st.caption("Research prototype. This tool supports, and never replaces, a veterinarian.")

elif ss.page == "report":
    st.header("🚨 Classify Animal Condition")
    prev = B.CASES.get(ss.case) if ss.case else None
    area, lat, lon = location_picker("report")
    with st.form("f"):
        species = st.selectbox("1. What animal is it?", B.SPECIES, index=B.SPECIES.index(prev["species"]) if prev else B.SPECIES.index("dog"))
        kind = st.selectbox("2. What is happening?", list(EMERG))
        text = st.text_area("3. Tell us more in your own words (optional)", placeholder="e.g. he is throwing up and will not eat")
        with st.expander("Extra details (optional)"):
            temp = st.number_input("Temperature in °F (0 = unknown)", 0.0, 115.0, 0.0, step=0.1)
            age = st.selectbox("Age", ["young", "adult", "old"], index=1)
            picked = st.multiselect("Pick symptoms from the list", sorted(B.keep))
            phone = st.text_input("Phone number (optional - used only during this session, never saved in the case record or audit log)")
        ok = st.form_submit_button("Check now", type="primary", width="stretch")
    if ok:
        try:
            r = B.assess(species, EMERG[kind] + " " + text, picked, temp or None, age, area,
                         ss.case if ss.case in B.CASES else None, contact_given=bool(phone), lat=lat, lon=lon)
            ss.case = r["case_id"]; ss.phone = phone
        except Exception as ex:
            st.error(f"We could not complete the check ({ex}). Please contact a veterinarian directly.")
    if ss.case in B.CASES: result_view(B.CASES[ss.case])
    if ss.case: st.button("Start a new case", on_click=lambda: ss.update(case=None))

elif ss.page == "clinics":
    st.header("🏥 Find a clinic")
    sp = st.selectbox("Animal", B.SPECIES, index=B.SPECIES.index("dog"))
    area, lat, lon = location_picker("clinics")
    emerg = st.toggle("Only clinics listed as 24/7 emergency")
    rows = B.find_clinics(sp, area, emergency_only=emerg, lat=lat, lon=lon)
    u_lat, u_lon, _ = B.resolve_coordinates(area, lat, lon)
    if rows: clinic_cards(rows, u_lat, u_lon, n=len(rows))
    else: st.info("No suitable clinic found. Please call a veterinarian directly.")

else:
    st.header("🩺 Vet area")
    t1, t2, t3, t4 = st.tabs(["Cases waiting", "Review a case", "Dispatch", "History"])
    cs = list(B.CASES.values()); order = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3, "Unknown": 4}
    with t1:
        a, b, c = st.columns(3); a.metric("Cases", len(cs)); b.metric("Emergencies", sum(x["level"] == "EMERGENCY" for x in cs)); c.metric("Awaiting review", sum(not x["vet_priority"] for x in cs))
        if cs:
            df = pd.DataFrame([dict(Case=x["case_id"], Animal=x["species"], Result=x["level"], Priority=x["vet_priority"] or x["draft_priority"],
                                    Status="Reviewed" if x["vet_priority"] else "Waiting",
                                    Ambulance=(x["dispatch"] or {}).get("status", "-"), Symptoms=", ".join(x["symptoms"])) for x in cs])
            st.dataframe(df.sort_values("Priority", key=lambda s: s.map(order)), hide_index=True, width="stretch")
        else: st.info("No cases yet.")
    with t2:
        if not cs: st.info("No cases yet.")
        else:
            cid = st.selectbox("Case", list(B.CASES)); c = B.CASES[cid]
            st.write(f"**{c['species']}** · {', '.join(c['symptoms']) or 'no recognised symptoms'} · system result: {c['level']} · draft priority: {c['draft_priority']}")
            opts = ["Critical", "High", "Medium", "Low"]
            pri = st.selectbox("Confirmed priority", opts, index=opts.index(c["vet_priority"] or (c["draft_priority"] if c["draft_priority"] in opts else "Medium")))
            name = st.text_input("Vet name"); notes = st.text_area("Notes", value=c["vet_notes"])
            if st.button("Save review", type="primary"): st.success(B.vet_review(cid, pri, notes, name or "vet"))
    with t3:
        active = [x for x in cs if x.get("dispatch")]
        if not active: st.info("No ambulance requests yet.")
        else:
            cid = st.selectbox("Dispatched case", [x["case_id"] for x in active]); d = B.CASES[cid]["dispatch"]
            st.write(f"Unit **{d['unit_id']}** · status **{d['status']}** · {d['remaining_km']} km · ETA {d['eta_min']} min")
            new = st.selectbox("Update status (simulation)", list(B.DISPATCH_STAGES), index=list(B.DISPATCH_STAGES).index(d["status"]))
            if st.button("Update dispatch"): B.update_dispatch(cid, new); st.rerun()
    with t4:
        if B.AUDIT:
            d = pd.DataFrame(B.AUDIT); st.dataframe(d, hide_index=True, width="stretch")
            st.download_button("Download history (CSV)", d.to_csv(index=False), "history.csv", "text/csv")
        else: st.info("Nothing yet.")
