import html
import pandas as pd
import streamlit as st
import backend as B

try:
    from streamlit_geolocation import streamlit_geolocation
    HAS_GPS = True
except ImportError:
    HAS_GPS = False

st.set_page_config(page_title="VetCare", page_icon="🐾", layout="centered")
st.markdown("""<style>
#MainMenu, footer, header[data-testid="stHeader"] {visibility:hidden;height:0}
.block-container{max-width:860px;padding-top:1.2rem}
.hero{padding:1.4rem 1.6rem;background:linear-gradient(135deg,#0f3d91,#2f80ed);color:#fff;border-radius:18px;margin-bottom:1rem}
.hero h1{color:#fff;margin:0;font-size:1.9rem} .hero p{margin:.25rem 0 0;opacity:.92}
.banner{border-radius:16px;padding:1rem 1.25rem;margin:.4rem 0 .8rem;background:var(--b);border:1px solid var(--c)}
.banner .t{font-size:1.45rem;font-weight:800;color:var(--c)} .banner .s{color:#333;margin-top:.15rem}
.chip{display:inline-block;padding:.18rem .65rem;margin:.12rem .2rem .12rem 0;border-radius:999px;font-size:.85rem;font-weight:600}
.chip.r{background:#fde2e1;color:#b42318} .chip.m{background:#e3ebff;color:#1e3a8a}
.clinic{border:1px solid #e6e9ef;border-radius:14px;padding:.8rem 1rem;margin:.5rem 0;background:#fff}
.clinic .n{font-weight:700;color:#0f3d91;font-size:1.05rem} .clinic .k{color:#555;font-size:.92rem;margin-top:.2rem}
.pet{border:1px solid #e6e9ef;border-radius:14px;padding:.7rem .9rem;background:#f8fafc}
.pet .n{font-weight:700;font-size:1.05rem} .pet .k{color:#555;font-size:.88rem}
.muted{color:#6b7280;font-size:.9rem}
.stButton>button,.stLinkButton>a{border-radius:12px;font-weight:600}
.st-key-home_check button,[class*="st-key-amb_"] button,.st-key-check button{background:#d92d20;border-color:#d92d20;color:#fff;font-size:1.05rem;padding:.6rem 0}
.st-key-home_check button:hover,[class*="st-key-amb_"] button:hover,.st-key-check button:hover{background:#b42318;border-color:#b42318;color:#fff}
</style>""", unsafe_allow_html=True)

ss = st.session_state
for k, v in {"page": "home", "case": None, "use_gps": True, "owner": None, "fb_done": set()}.items():
    ss.setdefault(k, v)
def go(p): ss.page = p
esc = html.escape
profile = B.get_profile(ss.owner)

SITUATIONS = {"🫁 Breathing": "struggling to breathe", "⚡ Seizure": "had a seizure", "🩸 Bleeding": "heavy bleeding",
              "🛑 Collapsed": "collapsed cannot stand", "☠️ Poisoning": "possible poison", "🤢 Vomiting / diarrhea": "vomiting and diarrhea",
              "🍽️ Not eating / tired": "loss of appetite tiredness", "👁️ Eye problem": "watery eye eye discharge",
              "🐾 Skin / itching": "itching scratching skin rashes", "❔ Not sure": ""}
LEVEL = {"EMERGENCY": ("#b42318", "#fff1f0", "🚨 Emergency — act now", "Contact a veterinarian immediately or request an ambulance."),
         "POSSIBLY NOT AN EMERGENCY": ("#1b7f3b", "#effaf2", "✅ Probably not an emergency", "Keep watching. If anything gets worse, treat it as an emergency."),
         "UNAVAILABLE": ("#52606d", "#f2f4f7", "❓ We couldn't tell", "Add more details, or call a veterinarian to be safe.")}
SPECIES_ICON = {"dog": "🐕", "cat": "🐈", "rabbit": "🐇", "bird": "🐦", "chicken": "🐔", "duck": "🦆", "horse": "🐎",
                "cow": "🐄", "goat": "🐐", "sheep": "🐑", "pig": "🐖", "hamster": "🐹", "turtle": "🐢", "snake": "🐍"}
icon = lambda sp: SPECIES_ICON.get(sp, "🐾")

# ---------------- header & navigation ----------------
hello = f"Hi {esc(profile['owner_name'])} 👋" if profile else "Fast, safe guidance when your animal is unwell"
st.markdown(f"<div class='hero'><h1>🐾 VetCare</h1><p>{hello}</p></div>", unsafe_allow_html=True)
PAGES = [("home", "🏠 Home"), ("report", "🚨 Check"), ("pets", "🐾 My Pets"), ("clinics", "🏥 Clinics"), ("vet", "🩺 Vet")]
for c, (k, label) in zip(st.columns(len(PAGES)), PAGES):
    c.button(label, on_click=go, args=(k,), width="stretch", type="primary" if ss.page == k else "secondary", key=f"nav_{k}")


# ---------------- shared components ----------------
def location_picker(key):
    lat = lon = None
    if HAS_GPS and ss.use_gps:
        c1, c2 = st.columns([1, 4], vertical_alignment="center")
        with c1:
            loc = streamlit_geolocation()
        if loc and loc.get("latitude") is not None:
            lat, lon = loc["latitude"], loc["longitude"]
            c2.success(f"📍 Using your live location (±{loc.get('accuracy') or 0:.0f} m)")
            c2.button("Use a district instead", key=f"nogps_{key}", on_click=lambda: ss.update(use_gps=False))
            return None, lat, lon
        c2.markdown("<span class='muted'>Tap the target to share your location, or pick a district:</span>", unsafe_allow_html=True)
    elif HAS_GPS:
        st.button("📍 Use my live location", key=f"gps_{key}", on_click=lambda: ss.update(use_gps=True))
    area = st.selectbox("District", B.AREAS, key=f"area_{key}", label_visibility="collapsed")
    return area, lat, lon


def clinic_list(clinics, u_lat, u_lon, n=2):
    for c in clinics[:n]:
        open_ = "🟢 24/7" if c["emergency_24h"] else "🟠 Call ahead"
        st.markdown(f"<div class='clinic'><div class='n'>🏥 {esc(c['name'])}</div>"
                    f"<div class='k'>🚗 {c['distance_km']} km · ~{c['eta_min']} min · {open_} · ⭐ {c['rating']}</div>"
                    f"<div class='k'>📞 {esc(c['phone'])}</div></div>", unsafe_allow_html=True)
        st.link_button("🗺️ Directions", c["maps_url"], width="stretch")
    with st.expander("🗺️ Show on map"):
        pts = [{"lat": c["lat"], "lon": c["lon"], "color": "#d62728", "size": 300} for c in clinics[:n]]
        pts.append({"lat": u_lat, "lon": u_lon, "color": "#1f77b4", "size": 350})
        st.map(pd.DataFrame(pts), latitude="lat", longitude="lon", color="color", size="size")
        st.caption("🔵 you · 🔴 clinics")


def ambulance_box(r):
    d = r.get("dispatch")
    with st.container(border=True):
        if not d:
            st.markdown("**🚑 Need transport?** Request the nearest veterinary ambulance.")
            if st.button("🚑 Call an ambulance", type="primary", width="stretch", key=f"amb_{r['case_id']}"):
                B.request_ambulance(r["case_id"]); st.rerun()
        else:
            st.markdown(f"**🚑 Ambulance {d['status'].lower()}** · unit {d['unit_id']}")
            st.progress(d["progress"], text=f"ETA {d['eta_min']} min · {d['remaining_km']} km away")
        st.caption("Prototype: dispatch is simulated. In a real emergency, also phone the clinic.")


def feedback_box(r):
    cid = r["case_id"]
    with st.container(border=True):
        if cid in ss.fb_done:
            st.markdown("💙 **Thank you!** Your feedback helps us improve VetCare.")
            return
        st.markdown("**Help us improve** — was this result helpful?")
        helpful = st.feedback("thumbs", key=f"fb_h_{cid}")
        st.markdown("<span class='muted'>How easy was VetCare to use?</span>", unsafe_allow_html=True)
        stars = st.feedback("stars", key=f"fb_s_{cid}")
        comment = st.text_input("Anything we should improve? (optional)", key=f"fb_c_{cid}")
        if st.button("Send feedback", key=f"fb_b_{cid}"):
            if helpful is None and stars is None and not comment.strip():
                st.warning("Tap a thumb or a star, or write a comment first."); return
            B.add_feedback(cid, "owner", helpful=None if helpful is None else bool(helpful),
                           stars=None if stars is None else stars + 1, comment=comment)
            ss.fb_done.add(cid); st.rerun()


def result_view(r, compact=False):
    col, bg, title, sub = LEVEL[r["level"]]
    who = f"{icon(r['species'])} {esc(r['pet_name'])}" if r.get("pet_name") else f"{icon(r['species'])} {esc(r['species'].title())}"
    st.markdown(f"<div class='banner' style='--c:{col};--b:{bg}'><div class='muted'>{who}</div>"
                f"<div class='t'>{title}</div><div class='s'>{sub}</div></div>", unsafe_allow_html=True)
    if compact:
        return
    m1, m2, m3 = st.columns(3)
    m1.metric("Priority", r["vet_priority"] or r["draft_priority"])
    m2.metric("Risk score", "—" if r["p_dangerous"] is None else f"{r['p_dangerous']:.0%}")
    m3.metric("Signs found", len(r["symptoms"]))
    chips = "".join(f"<span class='chip r'>⚠️ {esc(x.split(': ', 1)[-1])}</span>" for x in r["urgent_reasons"])
    chips += "".join(f"<span class='chip m'>{esc(x)}</span>" for x in r.get("model_drivers", []) if x not in str(r["urgent_reasons"]))
    if chips:
        st.markdown(f"<b>Why:</b> {chips}", unsafe_allow_html=True)

    st.markdown("#### What to do now")
    g = r["guidance"]
    st.info(f"**{g['topic']}** — {g['text']}" if g else "Please contact a veterinarian for advice.")
    if r["level"] == "EMERGENCY":
        ambulance_box(r)
    if r["clinics"]:
        st.markdown("#### Nearest suitable clinics")
        clinic_list(r["clinics"], r["lat"], r["lon"])
    feedback_box(r)
    st.caption(f"Case {r['case_id']} · a veterinarian will review this result.")


def pet_label(p):
    return f"{icon(p['species'])} {p['name']}"


# ---------------- pages ----------------
if ss.page == "home":
    st.button("🚨  CHECK MY ANIMAL NOW", on_click=go, args=("report",), type="primary", width="stretch", key="home_check")
    if profile and profile["pets"]:
        st.markdown("#### Your pets")
        cols = st.columns(min(3, len(profile["pets"])))
        for i, p in enumerate(profile["pets"].values()):
            last = B.pet_cases(p["pet_id"])
            status = LEVEL[last[0]["level"]][2] if last else "No checks yet"
            cols[i % len(cols)].markdown(f"<div class='pet'><div class='n'>{pet_label(p)}</div><div class='k'>{esc(status)}</div></div>", unsafe_allow_html=True)
    elif not profile:
        with st.container(border=True):
            st.markdown("**Save your pets once, check faster next time.**")
            st.button("Create my profile", on_click=go, args=("pets",), key="home_profile")
    if ss.case in B.CASES:
        st.markdown("#### Latest check")
        result_view(B.CASES[ss.case], compact=True)
        st.button("Open full result", on_click=go, args=("report",), key="home_open")
    st.markdown("<p class='muted'>VetCare supports, and never replaces, your veterinarian.</p>", unsafe_allow_html=True)

elif ss.page == "report":
    if ss.case in B.CASES:
        result_view(B.CASES[ss.case])
        c1, c2 = st.columns(2)
        c1.button("➕ Add more details", key="upd", width="stretch", on_click=lambda: ss.update(editing=ss.case, case=None))
        c2.button("🆕 New check", key="new", width="stretch", on_click=lambda: ss.update(case=None, editing=None))
    else:
        editing = ss.get("editing")
        st.markdown("### Who needs help?")
        pets = list(profile["pets"].values()) if profile else []
        opts = [pet_label(p) for p in pets] + ["➕ Another animal"]
        choice = st.pills("Pet", opts, default=opts[0], key="pet_pick", label_visibility="collapsed") or opts[0]
        pet = next((p for p in pets if pet_label(p) == choice), None)
        if pet is None:
            species = st.selectbox("Animal", B.SPECIES, index=B.SPECIES.index("dog"))
            age = st.segmented_control("Age", ["young", "adult", "old"], default="adult") or "adult"
        else:
            species, age = pet["species"], pet["age"]

        st.markdown("### What is happening?")
        sit = st.pills("Situation", list(SITUATIONS), default="❔ Not sure", key="sit", label_visibility="collapsed") or "❔ Not sure"
        text = st.text_area("Describe it in your own words (optional)", placeholder="e.g. he is throwing up and will not eat")

        st.markdown("### Where are you?")
        area, lat, lon = location_picker("report")

        with st.expander("More details (optional)"):
            temp = st.number_input("Temperature °F (0 = unknown)", 0.0, 115.0, 0.0, step=0.1)
            picked = st.multiselect("Other signs you noticed", sorted(B.keep))

        if st.button("Check now", type="primary", width="stretch", key="check"):
            try:
                r = B.assess(species, SITUATIONS[sit] + " " + text, picked, temp or None, age, area,
                             editing if editing in B.CASES else None, contact_given=bool(profile and profile["phone"]),
                             lat=lat, lon=lon, pet=pet, owner_code=ss.owner)
                ss.case, ss.editing = r["case_id"], None
                st.rerun()
            except Exception as ex:
                st.error(f"We could not complete the check ({ex}). Please contact a veterinarian directly.")

elif ss.page == "pets":
    if not profile:
        st.markdown("### Create your profile")
        with st.form("new_profile"):
            name = st.text_input("Your name")
            phone = st.text_input("Phone (optional — so a clinic can call you back)")
            if st.form_submit_button("Create profile", type="primary", width="stretch") and name.strip():
                ss.owner = B.create_profile(name, phone); st.rerun()
        with st.expander("I already have a profile code"):
            code = st.text_input("Profile code", placeholder="OWN-XXXXXX")
            if st.button("Load profile") and code:
                if B.get_profile(code): ss.owner = code.strip().upper(); st.rerun()
                else: st.error("Code not found.")
    else:
        st.markdown(f"### {esc(profile['owner_name'])}'s pets")
        st.caption(f"Your profile code: **{profile['code']}** — keep it to load your pets on another visit.")
        for p in list(profile["pets"].values()):
            with st.container(border=True):
                c1, c2 = st.columns([4, 1], vertical_alignment="center")
                facts = " · ".join(x for x in [p["species"].title(), p["breed"], p["sex"], p["age"],
                                               f"{p['weight_kg']} kg" if p["weight_kg"] else ""] if x)
                c1.markdown(f"<div class='n' style='font-weight:700;font-size:1.1rem'>{pet_label(p)}</div><div class='muted'>{esc(facts)}</div>"
                            + (f"<div class='muted'>📝 {esc(p['notes'])}</div>" if p["notes"] else ""), unsafe_allow_html=True)
                c2.button("Remove", key=f"rm_{p['pet_id']}", on_click=B.remove_pet, args=(ss.owner, p["pet_id"]))
                hist = B.pet_cases(p["pet_id"])
                if hist:
                    st.markdown("<span class='muted'>Recent checks: " + " · ".join(
                        f"{h['time'][:16].replace('T', ' ')} — {LEVEL[h['level']][2]}" for h in hist[:3]) + "</span>", unsafe_allow_html=True)
        with st.expander("➕ Add a pet", expanded=not profile["pets"]):
            with st.form("add_pet", clear_on_submit=True):
                c1, c2 = st.columns(2)
                pname = c1.text_input("Pet name")
                psp = c2.selectbox("Animal", B.SPECIES, index=B.SPECIES.index("dog"))
                c3, c4, c5 = st.columns(3)
                page_ = c3.selectbox("Age", ["young", "adult", "old"], index=1)
                psex = c4.selectbox("Sex", ["", "Male", "Female"])
                pw = c5.number_input("Weight (kg)", 0.0, 2000.0, 0.0, step=0.1)
                pbreed = st.text_input("Breed (optional)")
                pnotes = st.text_input("Allergies, conditions, medication (optional)")
                if st.form_submit_button("Save pet", type="primary", width="stretch") and pname.strip():
                    B.save_pet(ss.owner, pname, psp, page_, pbreed, psex, pw or None, pnotes); st.rerun()
        with st.expander("⚙️ Profile settings"):
            n = st.text_input("Your name", profile["owner_name"], key="edit_name")
            ph = st.text_input("Your phone", profile["phone"], key="edit_phone")
            c1, c2 = st.columns(2)
            if c1.button("Save changes"): B.update_profile(ss.owner, n, ph); st.rerun()
            c2.button("Sign out", on_click=lambda: ss.update(owner=None, case=None))

elif ss.page == "clinics":
    st.markdown("### Find a clinic")
    c1, c2 = st.columns([2, 1], vertical_alignment="bottom")
    sp = c1.selectbox("Animal", B.SPECIES, index=B.SPECIES.index("dog"))
    emerg = c2.toggle("24/7 only")
    area, lat, lon = location_picker("clinics")
    rows = B.find_clinics(sp, area, emergency_only=emerg, lat=lat, lon=lon)
    u_lat, u_lon, _ = B.resolve_coordinates(area, lat, lon)
    if rows: clinic_list(rows, u_lat, u_lon, n=len(rows))
    else: st.info("No suitable clinic found. Please call a veterinarian directly.")
    st.caption("Demo clinic list (not verified). Distances are straight-line estimates.")

else:
    st.markdown("### 🩺 Vet area")
    t1, t2, t3, t4, t5 = st.tabs(["Queue", "Review", "Dispatch", "Feedback", "History"])
    cs = list(B.CASES.values()); order = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3, "Unknown": 4}
    with t1:
        a, b, c = st.columns(3); a.metric("Cases", len(cs)); b.metric("Emergencies", sum(x["level"] == "EMERGENCY" for x in cs)); c.metric("To review", sum(not x["vet_priority"] for x in cs))
        if cs:
            df = pd.DataFrame([dict(Case=x["case_id"], Pet=x.get("pet_name") or "-", Animal=x["species"], Result=x["level"],
                                    Priority=x["vet_priority"] or x["draft_priority"], Status="Reviewed" if x["vet_priority"] else "Waiting",
                                    Ambulance=(x["dispatch"] or {}).get("status", "-"), Signs=", ".join(x["symptoms"])) for x in cs])
            st.dataframe(df.sort_values("Priority", key=lambda s: s.map(order)), hide_index=True, width="stretch")
        else: st.info("No cases yet.")
    with t2:
        if not cs: st.info("No cases yet.")
        else:
            cid = st.selectbox("Case", list(B.CASES)); c = B.CASES[cid]
            st.markdown(f"**{icon(c['species'])} {esc(c.get('pet_name') or c['species'])}** · {c['species']} · {c['age']} · system: **{c['level']}** ({c['draft_priority']})")
            info = " · ".join(f"{k}: {v}" for k, v in (c.get("pet_info") or {}).items() if v)
            if info: st.caption(info)
            st.write("Signs: " + (", ".join(c["symptoms"]) or "none recognised"))
            if c["urgent_reasons"]: st.write("Rules: " + "; ".join(c["urgent_reasons"]))
            st.caption("Ask the owner: " + " · ".join(c["questions"]))
            opts = ["Critical", "High", "Medium", "Low"]
            pri = st.selectbox("Confirmed priority", opts, index=opts.index(c["vet_priority"] or (c["draft_priority"] if c["draft_priority"] in opts else "Medium")))
            check = st.segmented_control("Was the automatic urgency right?", ["Correct", "Too high", "Too low"], default=c.get("system_check"))
            name = st.text_input("Vet name"); notes = st.text_area("Notes", value=c["vet_notes"])
            if st.button("Save review", type="primary"): st.success(B.vet_review(cid, pri, notes, name or "vet", check))
    with t3:
        active = [x for x in cs if x.get("dispatch")]
        if not active: st.info("No ambulance requests yet.")
        else:
            cid = st.selectbox("Dispatched case", [x["case_id"] for x in active]); d = B.CASES[cid]["dispatch"]
            st.write(f"Unit **{d['unit_id']}** · **{d['status']}** · {d['remaining_km']} km · ETA {d['eta_min']} min")
            new = st.selectbox("Update status (simulation)", list(B.DISPATCH_STAGES), index=list(B.DISPATCH_STAGES).index(d["status"]))
            if st.button("Update dispatch"): B.update_dispatch(cid, new); st.rerun()
    with t4:
        s = B.feedback_summary()
        a, b, c = st.columns(3)
        a.metric("Owner feedback", s["owner_n"])
        b.metric("Found it helpful", "—" if s["helpful_rate"] is None else f"{s['helpful_rate']:.0%}")
        c.metric("Ease of use", "—" if s["avg_stars"] is None else f"{s['avg_stars']:.1f} / 5")
        if s["vet_n"]:
            st.markdown("**Vet verdicts on the automatic urgency:** " + " · ".join(f"{k}: {v}" for k, v in s["vet_checks"].items()))
        if B.FEEDBACK:
            fb = pd.DataFrame(B.FEEDBACK)
            st.dataframe(fb, hide_index=True, width="stretch")
            st.download_button("Download feedback (CSV)", fb.to_csv(index=False), "feedback.csv", "text/csv")
        else: st.info("No feedback yet.")
    with t5:
        if B.AUDIT:
            d = pd.DataFrame(B.AUDIT); st.dataframe(d, hide_index=True, width="stretch")
            st.download_button("Download history (CSV)", d.to_csv(index=False), "history.csv", "text/csv")
        else: st.info("Nothing yet.")

