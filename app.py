import html
import pandas as pd
import streamlit as st
import backend as B

try:
    from streamlit_geolocation import streamlit_geolocation
    HAS_GPS = True
except ImportError:
    HAS_GPS = False

st.set_page_config(page_title="VetCare · Emergency Pet Care", page_icon=":material/pets:", layout="centered")

GREEN, DARK, TINT, INK = "#0ea258", "#154e35", "#e8f6ee", "#274654"

# ------------------------------------------------------------------ design system
st.markdown(f"""<style>
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&family=Rubik:wght@400;500;600&display=swap');
html, body, .stMarkdown, input, textarea, select, label, p, li {{font-family:'Manrope',-apple-system,'Segoe UI',Roboto,sans-serif}}
#MainMenu, footer, header[data-testid="stHeader"] {{visibility:hidden;height:0}}
.block-container{{max-width:920px;padding-top:.6rem;padding-bottom:5rem}}
.ms{{font-family:'Material Symbols Rounded';font-weight:400;font-style:normal;line-height:1;vertical-align:middle;font-size:1.2em;
     -webkit-font-feature-settings:'liga';font-feature-settings:'liga'}}

/* header */
.top{{display:flex;align-items:center;justify-content:space-between;padding:.4rem 0 .8rem}}
.brand{{display:flex;align-items:center;gap:.6rem}}
.word{{font-family:'Rubik',sans-serif;font-weight:600;font-size:1.75rem;color:#1f2d3d;letter-spacing:.02em;line-height:1}}
.word b{{color:{GREEN}}}
.slogan{{font-size:.62rem;letter-spacing:.32em;text-transform:lowercase;color:#64748b;margin-top:.1rem}}
.user{{display:flex;align-items:center;gap:.5rem;font-weight:600;color:{INK};font-size:.92rem}}
.av{{width:36px;height:36px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;background:{TINT};color:{GREEN};font-weight:700;flex:none}}

/* buttons: pill shaped like the reference style */
.stButton>button,.stLinkButton>a,.stFormSubmitButton>button,.stDownloadButton>button{{border-radius:50px;font-family:'Rubik',sans-serif;font-weight:500;padding:.5rem 1.3rem}}
[data-testid="stBaseButton-primary"],[data-testid="stBaseButton-primaryFormSubmit"]{{box-shadow:0 8px 20px -8px rgba(14,162,88,.6)}}
[data-testid="stButtonGroup"] button{{border-radius:50px !important;font-family:'Rubik',sans-serif}}

/* cards */
[class*="st-key-card"]{{background:#fff;border-radius:22px !important;border:1px solid #edf2ef !important;box-shadow:0 10px 30px -18px rgba(21,78,53,.25);padding:1.2rem 1.3rem !important}}
.eyebrow{{text-align:center;font-family:'Rubik',sans-serif;font-size:.86rem;color:#475569;margin:1.6rem 0 .2rem}}
.title{{text-align:center;color:{GREEN};font-weight:700;font-size:1.65rem;line-height:1.25;margin:0 0 1rem;letter-spacing:-.01em}}
.h{{font-weight:700;color:{INK};font-size:1.08rem}}
.muted{{color:#64748b;font-size:.9rem}}
.tile{{width:46px;height:46px;border-radius:14px;background:{TINT};color:{GREEN};display:flex;align-items:center;justify-content:center;margin-bottom:.6rem}}
.tile .ms{{font-size:26px}}

/* hero */
.hero{{position:relative;overflow:hidden;border-radius:26px;padding:2.4rem 2.2rem;margin:.4rem 0 .9rem;color:#fff;
      background:radial-gradient(circle at 85% 20%,rgba(255,255,255,.10),transparent 40%),linear-gradient(135deg,{DARK} 0%,#1b6b47 55%,{GREEN} 120%)}}
.hero .k{{font-family:'Rubik',sans-serif;font-size:.9rem;opacity:.9}}
.hero h1{{color:#fff;font-weight:700;font-size:2.15rem;line-height:1.15;margin:.35rem 0 .6rem;max-width:520px;padding:0}}
.hero p{{color:#e7f5ec;font-size:1.02rem;max-width:480px;margin:0}}
.hero svg.art{{position:absolute;right:-10px;bottom:-10px;width:300px;opacity:.95}}

/* ECG divider */
.ecg{{margin:1.4rem 0 .4rem;background:#f1f5f3;border-radius:18px;padding:.4rem 0}}

/* step header */
.step{{display:flex;align-items:center;gap:.6rem;margin-bottom:.35rem}}
.step .n{{width:30px;height:30px;border-radius:50%;background:{GREEN};color:#fff;display:inline-flex;align-items:center;justify-content:center;font-weight:700;font-family:'Rubik',sans-serif}}
.step .h{{font-size:1.05rem}}

/* status */
.status{{display:flex;gap:1rem;align-items:center;border-radius:22px;padding:1.15rem 1.3rem;background:var(--bg);border:1px solid var(--bd);margin:.3rem 0 .9rem}}
.status .ic{{width:54px;height:54px;border-radius:16px;background:var(--c);color:#fff;display:flex;align-items:center;justify-content:center;flex:none}}
.status .ic .ms{{font-size:30px}}
.status .who{{font-size:.84rem;color:#475569;font-weight:600}}
.status .t{{font-size:1.35rem;font-weight:800;color:var(--c)}}
.status .s{{color:#334155;font-size:.95rem}}

/* stat cards */
.stats{{display:grid;grid-template-columns:repeat(3,1fr);gap:.8rem;margin-bottom:.8rem}}
.stat{{background:#fff;border:1px solid #edf2ef;border-radius:20px;padding:1rem 1.1rem;box-shadow:0 10px 30px -20px rgba(21,78,53,.3)}}
.stat .l{{font-size:.8rem;color:#64748b;font-weight:600;display:flex;align-items:center;gap:.35rem}}
.stat .v{{font-size:1.55rem;font-weight:800;color:{INK};margin-top:.25rem;line-height:1.2}}
.stat .x{{font-size:.78rem;color:#64748b;margin-top:.2rem}}
.bar{{height:7px;border-radius:9px;background:#eef2f0;margin-top:.45rem;overflow:hidden}}
.bar i{{display:block;height:100%;border-radius:9px;background:var(--c)}}
.pill{{display:inline-block;border-radius:50px;padding:.15rem .7rem;font-size:.95rem;font-weight:700;color:var(--c);background:var(--bg)}}
.why span{{display:inline-flex;align-items:center;gap:.3rem;border-radius:50px;padding:.25rem .75rem;margin:.15rem .25rem .15rem 0;font-size:.85rem;font-weight:600}}
.why .r{{background:#fdecec;color:#b42318}} .why .g{{background:{TINT};color:#11683d}}
.advice{{border-radius:20px;background:{TINT};padding:1rem 1.2rem;display:flex;gap:.9rem;align-items:flex-start}}
.advice .tile{{background:#fff;margin:0;flex:none}}

/* owner process tracker */
.track{{display:flex;gap:0;margin:.2rem 0 .6rem;padding:1rem 1.1rem;background:#fff;border:1px solid #edf2ef;border-radius:20px;box-shadow:0 10px 30px -22px rgba(21,78,53,.35)}}
.track .stp{{flex:1;position:relative;text-align:center;padding:0 .3rem}}
.track .stp:not(:last-child)::after{{content:"";position:absolute;top:17px;left:calc(50% + 20px);right:calc(-50% + 20px);height:3px;border-radius:3px;background:#e2e8f0}}
.track .stp.done:not(:last-child)::after{{background:{GREEN}}}
.track .dot2{{width:36px;height:36px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;background:#f1f5f9;color:#94a3b8;border:2px solid #e2e8f0}}
.track .done .dot2{{background:{GREEN};color:#fff;border-color:{GREEN}}}
.track .now .dot2{{background:#fff;color:{GREEN};border-color:{GREEN};box-shadow:0 0 0 5px {TINT}}}
.track .late .dot2{{background:#fff;color:#dc2626;border-color:#dc2626;box-shadow:0 0 0 5px #fdecec}}
.track .lb{{font-weight:700;color:{INK};font-size:.88rem;margin-top:.4rem}}
.track .sb{{color:#64748b;font-size:.78rem;line-height:1.25;margin-top:.1rem}}
.vetbox{{border-radius:20px;padding:1rem 1.2rem;display:flex;gap:.9rem;align-items:flex-start;border:1px solid var(--bd);background:var(--bg)}}
.vetbox .tile{{background:#fff;color:var(--c)}}
.vetbox .h{{color:var(--c)}}
/* extraction */
.exrow{{display:flex;gap:.8rem;align-items:flex-start;margin:.25rem 0}}
.exl{{flex:none;width:11rem;font-weight:600;color:#334155;font-size:.9rem;padding-top:.25rem}}
.why .n{{background:#f1f5f9;color:#64748b;text-decoration:line-through;border-radius:999px;padding:.2rem .65rem;font-size:.85rem;display:inline-block;margin:.15rem}}
/* clinics */
.clinic{{display:flex;align-items:center;gap:1rem;background:#fff;border:1px solid #edf2ef;border-radius:20px;padding:.9rem 1.1rem;margin:.55rem 0;box-shadow:0 10px 30px -22px rgba(21,78,53,.35)}}
.clinic .tile{{margin:0;flex:none}}
.clinic .body{{flex:1}}
.clinic .n{{font-weight:700;color:{INK}}}
.clinic .k{{color:#64748b;font-size:.85rem;display:flex;gap:.9rem;flex-wrap:wrap;margin-top:.15rem}}
.badge{{display:inline-block;font-size:.72rem;font-weight:700;padding:.12rem .55rem;border-radius:50px;margin-left:.4rem}}
.badge.ok{{background:{TINT};color:#11683d}} .badge.warn{{background:#fff4e0;color:#9a5b00}}
a.go{{text-decoration:none;border-radius:50px;background:{GREEN};color:#fff !important;padding:.5rem 1rem;font-family:'Rubik',sans-serif;font-weight:500;font-size:.88rem;display:inline-flex;gap:.3rem;align-items:center;flex:none}}
a.go:hover{{background:#0b8a4a}}

/* pets */
.pet{{display:flex;gap:.8rem;align-items:center}}
.pet .pa{{width:48px;height:48px;border-radius:50%;background:{TINT};color:{GREEN};display:flex;align-items:center;justify-content:center;flex:none}}
.pet .pa .ms{{font-size:26px}}
.dot{{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:.35rem;vertical-align:middle}}

/* footer + floating action button */
.foot{{margin-top:2.5rem;border-radius:26px;background:{DARK};color:#d5eadf;padding:1.6rem 1.8rem;display:flex;justify-content:space-between;gap:1rem;flex-wrap:wrap}}
.foot .word{{color:#fff;font-size:1.3rem}} .foot .word b{{color:#5ee39b}}
.foot small{{display:block;margin-top:.3rem;max-width:420px;line-height:1.5}}
.st-key-fab{{position:fixed;left:26px;bottom:26px;z-index:1000;width:auto}}
.st-key-fab button{{width:60px;height:60px;border-radius:50% !important;padding:0 !important;background:#dc2626;border:none;color:#fff;box-shadow:0 12px 26px -8px rgba(220,38,38,.7)}}
.st-key-fab button:hover{{background:#b91c1c;color:#fff}}
.st-key-fab button p{{font-size:0}}
.st-key-fab button [data-testid=stIconMaterial]{{font-size:30px !important}}
</style>""", unsafe_allow_html=True)

ss = st.session_state
for k, v in {"nav": "home", "case": None, "use_gps": True, "owner": None, "fb_done": set(), "editing": None}.items():
    ss.setdefault(k, v)
def go(p): ss.nav = p
esc = html.escape
profile = B.get_profile(ss.owner)
ms = lambda name: f"<span class='ms'>{name}</span>"

PAW = ("<g fill='currentColor'><ellipse cx='50' cy='66' rx='20' ry='17'/><ellipse cx='27' cy='42' rx='8' ry='11' transform='rotate(-20 27 42)'/>"
       "<ellipse cx='41' cy='29' rx='8' ry='11'/><ellipse cx='59' cy='29' rx='8' ry='11'/>"
       "<ellipse cx='73' cy='42' rx='8' ry='11' transform='rotate(20 73 42)'/></g>")
LOGO = (f"<svg width='46' height='46' viewBox='0 0 100 100' style='color:{GREEN}'><rect x='2' y='2' width='96' height='96' rx='26' fill='{TINT}'/>"
        f"<g transform='translate(14 10) scale(.72)'>{PAW}</g>"
        f"<polyline points='8,80 30,80 36,70 42,90 48,62 54,80 92,80' fill='none' stroke='{GREEN}' stroke-width='4' stroke-linecap='round' stroke-linejoin='round'/></svg>")


def ecg_strip():
    beats = "".join(f"<polyline points='{x},40 {x + 50},40 {x + 56},34 {x + 60},40 {x + 64},40 {x + 70},10 {x + 76},62 {x + 82},40 {x + 88},36 {x + 94},40 {x + 120},40'"
                    f" fill='none' stroke='#bfe3cd' stroke-width='1.6'/>" for x in range(0, 1200, 120))
    return (f"<div class='ecg'><svg viewBox='0 0 1200 80' width='100%' height='60' preserveAspectRatio='none'>{beats}"
            f"<g transform='translate(140 2) scale(.75)' style='color:#dfe6e2'>{PAW}</g></svg></div>")


HERO_ART = (f"<svg class='art' viewBox='0 0 300 220'><g transform='translate(150 20) scale(1.6)' style='color:rgba(255,255,255,.14)'>{PAW}</g>"
            "<polyline points='0,170 70,170 82,150 94,195 108,120 122,170 300,170' fill='none' stroke='rgba(255,255,255,.55)' "
            "stroke-width='3' stroke-linecap='round' stroke-linejoin='round'/></svg>")

SITUATIONS = {":material/pulmonology: Breathing": "struggling to breathe", ":material/bolt: Seizure": "had a seizure",
              ":material/bloodtype: Bleeding": "heavy bleeding", ":material/airline_seat_flat: Collapsed": "collapsed cannot stand",
              ":material/skull: Poisoning": "possible poison", ":material/sick: Vomiting / diarrhea": "vomiting and diarrhea",
              ":material/no_meals: Not eating / tired": "loss of appetite tiredness", ":material/visibility: Eye problem": "watery eye eye discharge",
              ":material/healing: Skin / itching": "itching scratching skin rashes", ":material/help: Not sure": ""}
LEVEL = {"EMERGENCY": ("#dc2626", "#fef2f2", "#fbd5d5", "warning", "Emergency — act now",
                       "Contact a veterinarian immediately. Keep your pet calm and request transport if needed."),
         "POSSIBLY NOT AN EMERGENCY": (GREEN, "#eefaf3", "#c9ecd7", "check_circle", "Probably not an emergency",
                                      "Keep watching closely. If anything gets worse, treat it as an emergency."),
         "UNAVAILABLE": ("#475569", "#f8fafc", "#e2e8f0", "help", "We couldn't assess this",
                         "Add more details, or call a veterinarian to be safe.")}
PRI = {"Critical": ("#dc2626", "#fdecec"), "High": ("#d9480f", "#fff0e6"), "Medium": ("#b7791f", "#fff7e0"),
       "Low": (GREEN, TINT), "Unknown": ("#475569", "#eef2f6")}


def card(key):
    return st.container(border=True, key=f"card_{key}")


def section(eyebrow, title):
    st.markdown(f"<div class='eyebrow'>{eyebrow}</div><div class='title'>{title}</div>", unsafe_allow_html=True)


def step(n, title, sub=""):
    st.markdown(f"<div class='step'><span class='n'>{n}</span><span class='h'>{title}</span></div>"
                + (f"<div class='muted' style='margin:-.1rem 0 .4rem 2.4rem'>{sub}</div>" if sub else ""), unsafe_allow_html=True)


def footer():
    st.markdown(f"<div class='foot'><div><div class='word'>Vet<b>Care</b></div><small>Emergency guidance for pet owners in Jeddah. "
                "A research prototype for decision support — a veterinarian always makes the final decision.</small></div>"
                f"<div><div style='font-weight:700;color:#fff'>In an emergency</div><small>{ms('call')} Call your nearest 24/7 clinic<br>"
                f"{ms('ambulance')} Request transport from your result page</small></div></div>", unsafe_allow_html=True)


# ------------------------------------------------------------------ header, navigation, floating button
who = (f"<span class='av'>{esc(profile['owner_name'][:1].upper())}</span>{esc(profile['owner_name'])}" if profile
       else f"<span class='av'>{ms('person')}</span>Guest")
st.markdown(f"<div class='top'><div class='brand'>{LOGO}<div><div class='word'>Vet<b>Care</b></div>"
            f"<div class='slogan'>care · when · it · counts</div></div></div><div class='user'>{who}</div></div>", unsafe_allow_html=True)
NAV = {"home": ":material/home: Home", "report": ":material/monitor_heart: Check", "pets": ":material/pets: My pets",
       "clinics": ":material/local_hospital: Clinics", "vet": ":material/stethoscope: Clinician"}
st.segmented_control("Navigation", list(NAV), format_func=NAV.get, key="nav", required=True,
                     label_visibility="collapsed", width="stretch")
page = ss.nav
if page != "report":
    st.button("Emergency check", icon=":material/e911_emergency:", key="fab", on_click=go, args=("report",),
              help="Start an emergency check")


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
        tag = "<span class='badge ok'>Open 24/7</span>" if c["emergency_24h"] else "<span class='badge warn'>Call ahead</span>"
        st.markdown(
            f"<div class='clinic'><div class='tile'>{ms('local_hospital')}</div><div class='body'>"
            f"<div class='n'>{esc(c['name'])}{tag}</div><div class='k'>"
            f"<span>{ms('directions_car')} {c['distance_km']} km · ~{c['eta_min']} min</span>"
            f"<span>{ms('star')} {c['rating']}</span><span>{ms('call')} {esc(c['phone'])}</span></div></div>"
            f"<a class='go' href='{esc(c['maps_url'])}' target='_blank'>{ms('near_me')} Directions</a></div>",
            unsafe_allow_html=True)
    with st.expander("View on map", icon=":material/map:"):
        pts = [{"lat": c["lat"], "lon": c["lon"], "color": "#0ea258", "size": 300} for c in clinics[:n]]
        pts.append({"lat": u_lat, "lon": u_lon, "color": "#2563eb", "size": 350})
        st.map(pd.DataFrame(pts), latitude="lat", longitude="lon", color="color", size="size")
        st.caption("Blue: you · Green: clinics")


def status_banner(r):
    c, bg, bd, icon_, title, sub = LEVEL[r["level"]]
    if r.get("vet_priority"):   # once a vet has confirmed, the banner shows the vet's decision, not the AI draft
        pri = r["vet_priority"]
        if pri == "Low":
            c, bg, bd, icon_ = GREEN, "#eefaf3", "#c9ecd7", "verified_user"
            title = "Not urgent — confirmed by your vet" if r.get("closed_by_vet") else "Low priority — confirmed by your vet"
            sub = "Watch your pet at home and book a routine visit if signs continue."
        else:
            c, bg, bd, icon_ = (("#dc2626", "#fef2f2", "#fbd5d5", "warning") if pri in ("Critical", "High")
                                else ("#1d4ed8", "#eef4ff", "#c7d7fe", "stethoscope"))
            title = f"{NEXT_STEP[pri][0]} — confirmed by your vet"
            sub = NEXT_STEP[pri][1]
    subject = esc(r["pet_name"]) + " · " + esc(r["species"].title()) if r.get("pet_name") else esc(r["species"].title())
    st.markdown(f"<div class='status' style='--c:{c};--bg:{bg};--bd:{bd}'><div class='ic'>{ms(icon_)}</div>"
                f"<div><div class='who'>{subject}</div><div class='t'>{title}</div><div class='s'>{sub}</div></div></div>",
                unsafe_allow_html=True)


def stats(r):
    pri = r["vet_priority"] or r["draft_priority"]
    pc, pbg = PRI.get(pri, PRI["Unknown"])
    p = r["p_dangerous"]
    if p is not None:
        rc = "#dc2626" if p >= 0.7 else ("#d9480f" if p >= B.RISK_CUTOFF else GREEN)
        risk = (f"<div class='v'>{p:.0%}</div><div class='bar'><i style='--c:{rc};width:{p * 100:.0f}%'></i></div>"
                f"<div class='x'>Random Forest estimate</div>")
    elif r["urgent_reasons"]:
        risk = "<div class='v' style='font-size:1.15rem'>Safety rule</div><div class='x'>Danger sign found — rule decides, no model score needed</div>"
    else:
        risk = "<div class='v' style='font-size:1.15rem'>Not scored</div><div class='x'>No recognised signs — add more details</div>"
    sign_txt = ", ".join(r["symptoms"][:3]) + ("…" if len(r["symptoms"]) > 3 else "") if r["symptoms"] else "none recognised yet"
    st.markdown(
        f"<div class='stats'><div class='stat'><div class='l'>{ms('flag')} Priority</div><div class='v'>"
        f"<span class='pill' style='--c:{pc};--bg:{pbg}'>{pri}</span></div><div class='x'>{"Confirmed by a vet" if r["vet_priority"] else "Provisional — a vet confirms"}</div></div>"
        f"<div class='stat'><div class='l'>{ms('monitor_heart')} Risk score</div>{risk}</div>"
        f"<div class='stat'><div class='l'>{ms('checklist')} Signs recognised</div><div class='v'>{len(r['symptoms'])}</div>"
        f"<div class='x'>{esc(sign_txt)}</div></div></div>", unsafe_allow_html=True)


def ambulance_card(r):
    d = r.get("dispatch")
    with card(f"amb_{r['case_id']}"):
        if not d:
            c1, c2 = st.columns([3, 2], vertical_alignment="center")
            c1.markdown(f"<div class='h'>{ms('ambulance')} Need transport?</div><div class='muted'>Request the nearest veterinary ambulance.</div>",
                        unsafe_allow_html=True)
            with c2:
                if st.button("Call ambulance", icon=":material/ambulance:", width="stretch", key=f"amb_{r['case_id']}", type="primary"):
                    B.request_ambulance(r["case_id"]); st.rerun()
        else:
            st.markdown(f"<div class='h'>{ms('ambulance')} Ambulance {d['status'].lower()}</div>"
                        f"<div class='muted'>Unit {d['unit_id']} · from {esc(d['base'])}</div>", unsafe_allow_html=True)
            st.progress(d["progress"], text=f"ETA {d['eta_min']} min · {d['remaining_km']} km away")
        st.caption("Prototype: dispatch is simulated. In a real emergency, also phone the clinic.")


def feedback_card(r):
    cid = r["case_id"]
    with card(f"fb_{cid}"):
        if cid in ss.fb_done:
            st.markdown(f"<div class='h'>{ms('favorite')} Thank you!</div><div class='muted'>Your feedback helps us improve VetCare.</div>",
                        unsafe_allow_html=True)
            return
        c1, c2 = st.columns([3, 1], vertical_alignment="center")
        c1.markdown("<div class='h'>Was this result helpful?</div><div class='muted'>Your answer helps improve VetCare.</div>",
                    unsafe_allow_html=True)
        with c2:
            helpful = st.feedback("thumbs", key=f"fb_h_{cid}")
        with st.expander("Tell us more (optional)"):
            st.markdown("<span class='muted'>How easy was VetCare to use?</span>", unsafe_allow_html=True)
            stars = st.feedback("stars", key=f"fb_s_{cid}")
            comment = st.text_area("What could we improve?", key=f"fb_c_{cid}", height=80)
        if st.button("Send feedback", key=f"fb_b_{cid}", icon=":material/send:"):
            if helpful is None and stars is None and not comment.strip():
                st.warning("Choose a thumb or a star rating, or write a comment first.")
                return
            B.add_feedback(cid, "owner", helpful=None if helpful is None else bool(helpful),
                           stars=None if stars is None else stars + 1, comment=comment)
            ss.fb_done.add(cid); st.rerun()


def clinic_notice(status, note, urgent):
    if status == "none":
        (st.error if urgent else st.warning)(note, icon=":material/call:")
    elif status == "no_24h":
        st.warning(note, icon=":material/schedule:")


NEXT_STEP = {
    "Critical": ("Go to a 24/7 clinic now", "Leave now or request transport. Call the clinic on the way."),
    "High": ("See a vet within the hour", "Go to one of the clinics below. Call ahead so they are ready."),
    "Medium": ("See a vet today", "Book a same-day visit. Go sooner if signs get worse."),
    "Low": ("Routine visit", "Watch your pet at home and book a routine visit if signs continue."),
}
PRI_STYLE = {"Critical": ("#b42318", "#fdecec", "#f5c2c0"), "High": ("#b45309", "#fff4e5", "#fbd9a5"),
             "Medium": ("#1d4ed8", "#eef4ff", "#c7d7fe"), "Low": ("#11683d", TINT, "#bfe6cf")}


def hhmm(iso):
    return iso[11:16] if iso else ""


def process_tracker(r):
    """Owner-facing timeline: report -> safety check & AI draft -> veterinarian review -> confirmed next step."""
    rs = B.review_state(r)
    reviewed, late = rs["reviewed"], rs["overdue"]
    if reviewed:
        vet_sub = f"{esc(r.get('reviewed_by') or 'Veterinarian')} · {hhmm(r.get('reviewed_at'))}"
    elif late:
        vet_sub = f"Overdue by {abs(rs['minutes_left']):.0f} min"
    else:
        vet_sub = f"Due in about {max(1, round(rs['minutes_left']))} min"
    steps = [
        ("done", "send", "Report received", hhmm(r["time"])),
        ("done", "shield", "Safety check", f"{r['level'].title()} · {r['draft_priority']} (draft)"),
        ("done" if reviewed else ("late" if late else "now"), "stethoscope", "Vet review", vet_sub),
        ("done" if reviewed else "", "verified", "Confirmed plan",
         (r["vet_priority"] if reviewed else "Waiting for the vet")),
    ]
    html = "".join(f"<div class='stp {c}'><div class='dot2'>{ms('check' if c == 'done' else i)}</div>"
                   f"<div class='lb'>{t}</div><div class='sb'>{sub}</div></div>" for c, i, t, sub in steps)
    st.markdown(f"<div class='track'>{html}</div>", unsafe_allow_html=True)

    if reviewed:
        pri = r["vet_priority"]
        c, bg, bd = PRI_STYLE.get(pri, PRI_STYLE["Medium"])
        head, body = NEXT_STEP.get(pri, NEXT_STEP["Medium"])
        if r.get("closed_by_vet"):
            head, body = "Not urgent: closed by your vet", "No emergency visit is needed. Book a routine visit if signs continue, and check again if anything changes."
        changed = pri != r["draft_priority"]
        note = f"<div style='margin-top:.45rem;color:#334155'><b>Vet's note:</b> {esc(r['vet_notes'])}</div>" if r.get("vet_notes") else ""
        chg = (f"<div style='margin-top:.3rem;color:#64748b;font-size:.85rem'>The vet changed the priority from "
               f"{r['draft_priority']} to {pri}.</div>") if changed else ""
        st.markdown(f"<div class='vetbox' style='--c:{c};--bg:{bg};--bd:{bd}'><div class='tile'>{ms('verified_user')}</div><div>"
                    f"<div style='font-size:.8rem;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:{c}'>"
                    f"Confirmed by {esc(r.get('reviewed_by') or 'your veterinarian')} · priority {pri}</div>"
                    f"<div class='h' style='font-size:1.15rem;margin-top:.15rem'>{head}</div>"
                    f"<div style='color:#334155;margin-top:.2rem'>{body}</div>{note}{chg}</div></div>",
                    unsafe_allow_html=True)
        seen = ss.setdefault("vet_seen", set())
        if r["case_id"] + str(r["version"]) not in seen:
            seen.add(r["case_id"] + str(r["version"]))
            st.toast(f"Your vet confirmed the plan: {head}", icon=":material/verified_user:")
    elif rs["escalate"]:
        st.error("No veterinarian has reviewed this case yet. **Do not wait: go to the nearest 24/7 clinic now** "
                 "or call one of the clinics below.", icon=":material/emergency:")
    else:
        st.info("**This is a draft result.** A veterinarian is reviewing it; this page updates by itself. "
                "Only a veterinarian can confirm that a case is not urgent.", icon=":material/stethoscope:")


@st.fragment(run_every="10s")
def live_status(case_id):
    """Banner, progress tracker and summary cards refresh every 10 s, so the owner sees the vet's decision without reloading."""
    r = B.CASES.get(case_id)
    if r:
        status_banner(r)
        process_tracker(r)
        stats(r)


def result_view(r):
    live_status(r["case_id"])
    clean = lambda x: x.split(": ", 1)[-1].strip("'")
    chips = "".join(f"<span class='r'>{ms('warning')} {esc(clean(x))}</span>" for x in r["urgent_reasons"])
    chips += "".join(f"<span class='g'>{esc(x)}</span>" for x in r.get("model_drivers", []) if x not in str(r["urgent_reasons"]))
    if chips:
        st.markdown(f"<div class='h' style='margin:.4rem 0 .3rem'>Why this result</div><div class='why'>{chips}</div>", unsafe_allow_html=True)
    ex = r.get("extraction")
    if ex:
        def pill(x, cls): return f"<span class='{cls}'>{esc(x)}</span>"
        rows = []
        rows.append(("Recognised", "".join(pill(x, "g") for x in sorted(set(ex["from_text"]) | set(ex["picked"])))
                     or "<span class='muted'>No known symptom recognised</span>"))
        if ex["negated"]:
            rows.append(("Ignored (negated)", "".join(pill(x, "n") for x in ex["negated"])))
        rows.append(("Used by the risk model", "".join(pill(x, "g") for x in ex["model_inputs"])
                     or "<span class='muted'>None, so the model was not used</span>"))
        body_html = "".join(f"<div class='exrow'><div class='exl'>{a}</div><div class='why'>{b}</div></div>" for a, b in rows)
        with st.expander("What the system understood", icon=":material/fact_check:", expanded=(r["level"] == "UNAVAILABLE" or bool(ex["negated"]))):
            st.markdown(body_html, unsafe_allow_html=True)
    g = r["guidance"]
    head, body = (g["topic"], g["text"]) if g else ("Speak to a veterinarian", "Please contact a veterinarian for advice.")
    st.markdown(f"<div class='h' style='margin:1rem 0 .4rem'>What to do now</div><div class='advice'><div class='tile'>{ms('medical_services')}</div>"
                f"<div><div class='h'>{esc(head)}</div><div style='color:#334155;margin-top:.2rem'>{esc(body)}</div></div></div>",
                unsafe_allow_html=True)
    if r["level"] == "EMERGENCY" and r.get("vet_priority") not in ("Medium", "Low"):
        st.space("small"); ambulance_card(r)
    st.markdown("<div class='h' style='margin:1rem 0 0'>Nearest suitable clinics</div>", unsafe_allow_html=True)
    clinic_notice(r.get("clinic_status", "ok"), r.get("clinic_note", ""), r["level"] == "EMERGENCY")
    if r["clinics"]:
        clinic_rows(r["clinics"], r["lat"], r["lon"])
    st.space("small")
    feedback_card(r)
    c1, c2 = st.columns(2)
    c1.button("Add more details", icon=":material/edit_note:", key="upd", width="stretch",
              on_click=lambda: ss.update(editing=ss.case, case=None))
    c2.button("Start a new check", icon=":material/add:", key="new", width="stretch",
              on_click=lambda: ss.update(case=None, editing=None))
    st.markdown(f"<p class='muted' style='text-align:center;margin-top:1rem'>Case {r['case_id']} · a veterinarian will review this result</p>",
                unsafe_allow_html=True)


def pet_status(p):
    last = B.pet_cases(p["pet_id"])
    if not last:
        return "<span class='dot' style='background:#cbd5e1'></span>No checks yet"
    c = LEVEL[last[0]["level"]][0]
    return f"<span class='dot' style='background:{c}'></span>{LEVEL[last[0]['level']][4]} · {last[0]['time'][5:16].replace('T', ' ')}"


def pet_row(p, size_text=""):
    return (f"<div class='pet'><div class='pa'>{ms('pets')}</div><div><div class='h'>{esc(p['name'])}</div>"
            f"<div class='muted'>{size_text or pet_status(p)}</div></div></div>")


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
    st.markdown(f"<div class='hero'>{HERO_ART}<div class='k'>VetCare Emergency Assistant</div>"
                "<h1>Fast, Caring Guidance When Your Pet Needs It Most</h1>"
                "<p>Answer three quick questions. We check for danger signs, tell you what to do now, and find the nearest suitable clinic.</p></div>",
                unsafe_allow_html=True)
    c1, c2, _ = st.columns([1.3, 1, 1.2])
    c1.button("Start an emergency check", icon=":material/monitor_heart:", on_click=go, args=("report",), type="primary",
              width="stretch", key="home_check")
    c2.button("Find a clinic", icon=":material/local_hospital:", on_click=go, args=("clinics",), width="stretch", key="home_clin")

    if profile and profile["pets"]:
        section("Your family", "Your pets")
        cols = st.columns(min(3, len(profile["pets"])))
        for i, p in enumerate(profile["pets"].values()):
            with cols[i % len(cols)]:
                with card(f"hp_{p['pet_id']}"):
                    st.markdown(pet_row(p), unsafe_allow_html=True)
    if ss.case in B.CASES:
        section("Latest check", "Your most recent result")
        status_banner(B.CASES[ss.case])
        st.button("View full result", key="home_open", on_click=go, args=("report",), type="tertiary", icon=":material/arrow_forward:")

    st.markdown(ecg_strip(), unsafe_allow_html=True)
    section("Our services", "Everything you need when every minute counts")
    tiles = [("monitor_heart", "Quick triage", "Safety rules check danger signs first, then a risk model.", "report"),
             ("local_hospital", "Nearest clinics", "Clinics that treat your animal, sorted by distance.", "clinics"),
             ("pets", "Pet profiles", "Save your pets once for faster checks.", "pets"),
             ("stethoscope", "Vet review", "Every case is reviewed by a veterinarian.", "vet")]
    for row in (tiles[:2], tiles[2:]):
        cols = st.columns(2)
        for col, (ic, t, d, target) in zip(cols, row):
            with col:
                with card(f"svc_{target}"):
                    st.markdown(f"<div class='tile'>{ms(ic)}</div><div class='h'>{t}</div><div class='muted'>{d}</div>",
                                unsafe_allow_html=True)
                    st.button("Open", key=f"svc_b_{target}", on_click=go, args=(target,), type="tertiary", icon=":material/arrow_forward:")

    section("Why VetCare", "Care you can trust, guidance you can act on")
    cols = st.columns(3)
    for col, (ic, t, d) in zip(cols, [("verified_user", "Safety first", "Danger signs always trigger an emergency, never a model guess."),
                                      ("groups", "Vet in the loop", "A veterinarian confirms every priority."),
                                      ("lock", "Private by design", "No contact details are stored in case records.")]):
        with col:
            with card(f"why_{ic}"):
                st.markdown(f"<div class='tile'>{ms(ic)}</div><div class='h'>{t}</div><div class='muted'>{d}</div>", unsafe_allow_html=True)
    footer()

elif page == "report":
    if ss.case in B.CASES:
        section("Assessment", "Your result")
        result_view(B.CASES[ss.case])
    else:
        editing = ss.editing
        section("Emergency check", "Tell us what is happening" if not editing else "Add more details")
        pets = list(profile["pets"].values()) if profile else []
        with card("s1"):
            step(1, "Which animal?")
            pet = None
            if pets:
                opts = [f":material/pets: {p['name']}" for p in pets]
                choice = st.pills("Animal", opts, default=opts[0], key="pet_pick", label_visibility="collapsed") or opts[0]
                pet = pets[opts.index(choice)]
            if pet is None:
                c1, c2 = st.columns([3, 2])
                species = c1.selectbox("Species", B.SPECIES, index=B.SPECIES.index("dog"))
                with c2:
                    age = st.segmented_control("Age", ["young", "adult", "old"], default="adult", width="stretch") or "adult"
            else:
                species, age = pet["species"], pet["age"]
                st.markdown(f"<span class='muted'>{esc(pet['species'].title())} · {esc(pet['age'])}"
                            + (f" · {esc(pet['notes'])}" if pet["notes"] else "") + "</span>", unsafe_allow_html=True)
        with card("s2"):
            step(2, "What is happening?", "Choose the closest match")
            sit = st.pills("Situation", list(SITUATIONS), default=":material/help: Not sure", key="sit",
                           label_visibility="collapsed") or ":material/help: Not sure"
            text = st.text_area("Describe it in your own words", placeholder="Optional — e.g. he is throwing up and will not eat", height=90)
            with st.expander("Temperature and other signs (optional)"):
                temp = st.number_input("Temperature °F (0 = unknown)", 0.0, 115.0, 0.0, step=0.1)
                picked = st.multiselect("Other signs you noticed", sorted(B.keep))
        with card("s3"):
            step(3, "Where are you?", "Used only to find the nearest clinic")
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
        section("My pets", "Create your profile")
        with card("np"):
            st.markdown("<div class='muted' style='margin-bottom:.4rem'>Save your pets once and check them faster next time.</div>",
                        unsafe_allow_html=True)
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
        section("My pets", f"{esc(profile['owner_name'])}'s pets")
        c1, c2 = st.columns([3, 1], vertical_alignment="center")
        c1.markdown(f"<span class='muted'>Profile code <b>{profile['code']}</b> — use it to load your pets on another visit.</span>",
                    unsafe_allow_html=True)
        if c2.button("Add pet", icon=":material/add:", type="primary", width="stretch", key="add_pet_btn"):
            add_pet_dialog()
        if not profile["pets"]:
            with card("empty"):
                st.markdown(f"<div style='text-align:center;padding:1rem'><div class='tile' style='margin:0 auto .6rem'>{ms('pets')}</div>"
                            "<div class='h'>No pets yet</div><div class='muted'>Add your first pet to speed up future checks.</div></div>",
                            unsafe_allow_html=True)
        cols = st.columns(2)
        for i, p in enumerate(list(profile["pets"].values())):
            with cols[i % 2]:
                with card(f"pet_{p['pet_id']}"):
                    facts = " · ".join(x for x in [p["species"].title(), p["breed"], p["sex"], p["age"],
                                                   f"{p['weight_kg']:g} kg" if p["weight_kg"] else ""] if x)
                    st.markdown(pet_row(p, esc(facts)), unsafe_allow_html=True)
                    if p["notes"]:
                        st.markdown(f"<div class='muted' style='margin-top:.5rem'>{ms('description')} {esc(p['notes'])}</div>",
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
    footer()

elif page == "clinics":
    section("Clinics", "Find a clinic near you")
    with card("cf"):
        c1, c2 = st.columns([3, 2], vertical_alignment="bottom")
        sp = c1.selectbox("Animal", B.SPECIES, index=B.SPECIES.index("dog"))
        emerg = c2.toggle("Open 24/7 only")
        area, lat, lon = location_picker("clinics")
    rows, cstatus, cnote = B.clinic_lookup(sp, area, emergency_only=emerg, lat=lat, lon=lon)
    clinic_notice(cstatus, cnote, emerg)
    u_lat, u_lon, _ = B.resolve_coordinates(area, lat, lon)
    if rows: clinic_rows(rows, u_lat, u_lon, n=len(rows))
    st.markdown("<p class='muted' style='text-align:center'>Demo clinic directory (not verified) · straight-line distances</p>",
                unsafe_allow_html=True)
    footer()

else:
    section("Clinician portal", "Review, confirm and improve")
    cs = list(B.CASES.values()); order = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3, "Unknown": 4}
    h = B.hitl_summary()
    a, b, c, d = st.columns(4)
    a.metric("Waiting for review", h["waiting"], border=True)
    b.metric("Overdue", h["overdue"], delta=(f"{h['escalated']} escalated to owner" if h["escalated"] else None),
             delta_color="inverse", border=True)
    c.metric("Vet-labelled cases", h["labelled"], border=True)
    d.metric("Agreement with AI", "—" if h["agreement"] is None else f"{h['agreement']:.0%}", border=True)
    t1, t2, t3, t4, t5, t6, t7 = st.tabs([":material/inbox: Queue", ":material/rate_review: Review", ":material/ambulance: Dispatch",
                                          ":material/model_training: Training data", ":material/approval: Clinical sign-off",
                                          ":material/insights: Feedback", ":material/history: Audit log"])
    with t1:
        if cs:
            def due_txt(x):
                rs = B.review_state(x)
                if rs["reviewed"]: return "Done"
                m = rs["minutes_left"]
                return f"Overdue {abs(m):.0f} min" if m < 0 else f"{m:.0f} min left"
            rows = [dict(Case=x["case_id"], Pet=x.get("pet_name") or "—", Animal=x["species"], Result=x["level"].title(),
                         Priority=x["vet_priority"] or x["draft_priority"], Status=B.review_state(x)["status"], Due=due_txt(x),
                         _w=0 if not x["vet_priority"] else 1, _o=order.get(x["vet_priority"] or x["draft_priority"], 5),
                         _m=B.review_state(x)["minutes_left"] if not x["vet_priority"] else 1e9,
                         Ambulance=(x["dispatch"] or {}).get("status", "—"), Signs=", ".join(x["symptoms"])) for x in cs]
            df = pd.DataFrame(rows).sort_values(["_w", "_o", "_m"]).drop(columns=["_w", "_o", "_m"])
            st.caption("Review deadlines: Critical 5 min · High 15 min · Medium 60 min · Low 4 h. "
                       "Unreviewed Critical or High cases past the deadline tell the owner to go to a 24/7 clinic.")
            st.dataframe(df, hide_index=True, width="stretch")
        else: st.info("No cases yet.", icon=":material/inbox:")
    with t2:
        if not cs: st.info("No cases yet.", icon=":material/inbox:")
        else:
            cid = st.selectbox("Case", list(B.CASES)); c = B.CASES[cid]
            status_banner(c); stats(c)
            info = " · ".join(f"{k.replace('_kg', ' (kg)')}: {v}" for k, v in (c.get("pet_info") or {}).items() if v)
            st.markdown(f"**Signs:** {', '.join(c['symptoms']) or 'none recognised'}  \n"
                        + (f"**Rules fired:** {'; '.join(c['urgent_reasons'])}  \n" if c["urgent_reasons"] else "")
                        + (f"**Pet notes:** {info}" if info else ""))
            st.caption("Suggested questions: " + " · ".join(c["questions"]))
            if c.get("previous_review"):
                pr = c["previous_review"]
                st.warning(f"Reopened: the owner added information after {pr['by']} set priority {pr['priority']}. Please review again.",
                           icon=":material/update:")
            st.markdown(f"**AI draft:** {c['level'].title()} · priority {c['draft_priority']}"
                        + ("" if c["p_dangerous"] is None else f" · risk {c['p_dangerous']:.0%}")
                        + "  \n:gray[Your decision overrides the AI. Changing the priority needs a short reason.]")
            with st.form(f"review_{cid}", border=True):
                opts = B.VET_PRIORITIES
                c1, c2 = st.columns(2)
                pri = c1.selectbox("Confirmed priority", opts, index=opts.index(c["vet_priority"] or (c["draft_priority"] if c["draft_priority"] in opts else "Medium")))
                name = c2.text_input("Clinician name (required)", value=c.get("reviewed_by") or "")
                check = st.segmented_control("Was the automatic urgency right?", ["Correct", "Too high", "Too low"],
                                             default=c.get("system_check"), width="stretch")
                notes = st.text_area("Clinical notes / reason", value=c["vet_notes"], height=90)
                close = st.checkbox("Close as not urgent (only with priority Low). Only a veterinarian can do this.",
                                    value=bool(c.get("closed_by_vet")))
                if st.form_submit_button("Save review", type="primary", width="stretch"):
                    ok, msg = B.vet_review(cid, pri, notes, name, check, close_not_urgent=close)
                    if ok:
                        ss["review_msg"] = msg; st.rerun()
                    st.error(msg, icon=":material/error:")
            if ss.get("review_msg"):
                st.success(ss.pop("review_msg"), icon=":material/check_circle:")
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
        lab = B.labelled_cases()
        a, b, c = st.columns(3)
        a.metric("Vet-labelled cases", h["labelled"], border=True)
        b.metric("Labelled non-urgent", f"{h['non_urgent']} / {B.TARGET_NON_URGENT}", border=True)
        c.metric("Vet overrides", h["overrides"], border=True)
        st.progress(min(1.0, h["non_urgent"] / B.TARGET_NON_URGENT),
                    text=f"Non-urgent cases collected toward the {B.TARGET_NON_URGENT} needed to validate a safe 'not urgent' threshold")
        st.caption("Every veterinarian review becomes one labelled example. The vet's priority replaces the dataset's proxy "
                   "'Dangerous' label: Low = non-urgent, all other priorities = urgent.")
        if lab:
            ld = pd.DataFrame(lab); st.dataframe(ld, hide_index=True, width="stretch")
            st.download_button("Download vet-labelled cases (CSV)", ld.to_csv(index=False), "vet_labelled_cases.csv", "text/csv",
                               icon=":material/download:")
        else: st.info("No reviewed cases yet. Reviews appear here as training data.", icon=":material/model_training:")
    with t5:
        st.caption("Before real use, a veterinary panel must approve these components. Each decision is logged with the system version.")
        gs = B.governance_status()
        for k, label in B.GOVERNANCE_ITEMS.items():
            g = gs[k]
            with st.container(border=True):
                c1, c2 = st.columns([3, 2], vertical_alignment="center")
                c1.markdown(f"**{label}**  \n" + (f":green-badge[{g['decision']}] by {g['by']} · {g['at'][:10]}" if g
                                                   else ":orange-badge[Not yet approved by a veterinarian]"))
                with c2.popover("Record decision", width="stretch"):
                    who = st.text_input("Reviewer name", key=f"so_n_{k}")
                    dec = st.segmented_control("Decision", ["Approved", "Changes needed"], default="Approved", key=f"so_d_{k}")
                    com = st.text_area("Comment", key=f"so_c_{k}", height=70)
                    if st.button("Save", key=f"so_b_{k}", type="primary"):
                        ok, msg = B.sign_off(k, who, dec or "Approved", com)
                        (st.success if ok else st.error)(msg)
                        if ok: st.rerun()
    with t6:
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
    with t7:
        if B.AUDIT:
            dl = pd.DataFrame(B.AUDIT); st.dataframe(dl, hide_index=True, width="stretch")
            st.download_button("Download audit log (CSV)", dl.to_csv(index=False), "audit_log.csv", "text/csv", icon=":material/download:")
        else: st.info("Nothing yet.", icon=":material/history:")
