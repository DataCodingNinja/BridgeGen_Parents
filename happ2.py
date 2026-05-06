# app.py
import streamlit as st
import json
import os
import uuid
from datetime import datetime
from threading import Lock

# Config
DATA_DIR = "data"
PLANS_FILE = os.path.join(DATA_DIR, "plans.json")
APP_TITLE = "BridgeGen — Aap Kaise Ho? (Casual + Respectful)"
os.makedirs(DATA_DIR, exist_ok=True)
file_lock = Lock()

def safe_load_json(path):
    if not os.path.exists(path):
        return {}
    try:
        with file_lock, open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}

def safe_save_json(path, data):
    tmp = path + ".tmp"
    with file_lock, open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)

# Perspectives: include 1960s-1980s minimally so decade changes matter
PERSPECTIVES = {
    "1960s": {
        "label": "1960s (older parents)",
        "context": ["Grew up in the 1960s — conservative family values, emphasis on sacrifice and duty."],
        "slang": [("Aap kaise ho?", "How are you?")],
        "starter_scripts": [{"title":"Check-in","script":"Aap kaise ho? Aaj kaisa guzra? (How are you?)"}],
        "activities": ["Old photos dekhna."],
        "health_tips": {"hearing":"Speak clearly."},
    },
    "1970s": {
        "label": "1970s",
        "context": ["Bachpan aur jawani 1970s mein guzri — family, izzat, aur mehnat important thi."],
        "slang": [("Aap kaise ho?", "How are you?"), ("Yaar", "friend")],
        "starter_scripts": [
            {"title":"Chhota check-in","script":"Aap kaise ho? Aaj din kaisa guzra?"},
            {"title":"Yaadon ka sawaal","script":"Batao zara jab aap chhote the to sabse yaadgar pal kaunsa tha?"}
        ],
        "activities": ["Purani photos dekho aur pucho."],
        "health_tips": {"hearing":"Speak clearly."},
    },
    "1980s": {
        "label": "1980s (younger parents)",
        "context": ["Grew up in the 1980s — mix of traditional and modern influences."],
        "slang": [("Kaise ho?", "How are you?")],
        "starter_scripts":[{"title":"Check-in","script":"Kaise ho? Thoda time hai baat karne ke liye?"}],
        "activities":["Share music or memories."],
        "health_tips":{"hearing":"Face them and speak clearly."},
    }
}

# Load/save plans
def load_plans():
    return safe_load_json(PLANS_FILE)

def save_plans(plans):
    safe_save_json(PLANS_FILE, plans)

# Empathy scorer
EMPATHY_KEYWORDS = {"thank":2,"thanks":2,"appreciate":2,"sorry":1,"samajh":2,"madad":1,"kaise":1}
def score_empathy(text):
    t = text.lower()
    score = sum(v for k,v in EMPATHY_KEYWORDS.items() if k in t)
    if len(t.split()) < 3:
        score -= 1
    return max(0, score)

# Ahl al-Bayt guidance snippets (respectful phrasing, dua)
AHLE_BAYT_SNIPPETS = {
    "phrases": [
        ("Adab se poochna", "Adaab aur izzat se sawal pucho — 'Aap ki sehat kaisi hai? (May I ask about your health?)'"),
        ("Dua aur yaad", "Unke liye dua karo aur agar theek lage to kahen: 'Allah aapko sehat de.'"),
    ],
    "dos": [
        "Buzurgon ki izzat aur sabr se pesh aao; unki raza lo jab mumkin ho.",
        "Unke liye dua aur shukr ada karna laazmi samjho."
    ]
}

# Hadith entries (short + full, bilingual prompts, citation)
HADITH_ENTRIES = [
    {
        "id":"h1","title":"Paradise under mother's feet",
        "short":"Paradise is under the feet of mothers.",
        "full":"\"Paradise is under the feet of mothers.\"",
        "comment":"Stresses the elevated status of mothers; caring for mother is a major path to spiritual reward.",
        "prompt":"Aapki maan ke liye chhoti se madad aaj karo — yeh unki barkat ka zariya hai. (Help your mother today; it brings blessing.)",
        "citation":"Al‑Kafi, vol. 2, p. 217"
    },
    {
        "id":"h2","title":"Respect of the Lord via parents",
        "short":"He who wants to see the respect of his Lord, let him treat his parents kindly.",
        "full":"\"He who wants to see the respect of his Lord, let him treat his parents kindly.\"",
        "comment":"Links divine pleasure directly to behavior toward parents — motivates compassionate action.",
        "prompt":"Aaj ek 10‑minute call karo aur dua karna na bhoolen. (Call for 10 minutes today and remember them in dua.)",
        "citation":"Bihar al‑Anwar, vol. 78, p. 128"
    },
    {
        "id":"h3","title":"Best deed after faith",
        "short":"The best of deeds after faith is dutifulness to parents.",
        "full":"\"The best of deeds after faith is dutifulness to parents.\"",
        "comment":"Places parental duty as central practice after core belief, encouraging prioritization.",
        "prompt":"Ek chhota kaam poore dil se karo—'Main aapki madad karna chahta/chahti hoon.' (Offer concrete help.)",
        "citation":"Al‑Kafi, vol. 2, p. 219"
    },
    {
        "id":"h4","title":"Obedience bounded by God",
        "short":"Obey your parents so long as they do not command disobedience to God.",
        "full":"\"Obey your parents so long as they do not command disobedience to God.\"",
        "comment":"Clarifies limits of obedience — respect is required but never at cost of core faith principles.",
        "prompt":"Agar koi baat aapko confuse kare, gently explain limits: 'Main ye isliye nahi kar sakta/ti kyunki...' (Explain respectfully.)",
        "citation":"Nahj al‑Balaghah commentary / Bihar al‑Anwar, vol. 78, p. 135"
    },
    {
        "id":"h5","title":"Be merciful to parents",
        "short":"Be merciful to your parents, for their rights are great and their old age is a trial.",
        "full":"\"Be merciful to your parents, for their rights are great and their old age is a trial.\"",
        "comment":"Encourages patience and supportive presence during parents' decline.",
        "prompt":"Aaj unse tasalli bhari baat karo aur pucho 'Aapko kya chahiye?' (Ask what they need.)",
        "citation":"Bihar al‑Anwar, vol. 74, p. 45"
    },
    {
        "id":"h6","title":"Sustenance increased by care",
        "short":"If a man cares for his parents and pays them rights, his sustenance will be increased.",
        "full":"\"If a man cares for his parents and pays them rights, his sustenance will be increased.\"",
        "comment":"Presents a worldly and spiritual benefit—filial care brings barakah in rizq.",
        "prompt":"Schedule ek chhota sa madad ka kaam (grocery, medicine) — 'Main le aata/ti hoon.' (Offer to fetch essentials.)",
        "citation":"Al‑Kafi, vol. 2, p. 222"
    },
    {
        "id":"h7","title":"Ongoing benefit after death",
        "short":"A child's ongoing prayers and good deeds for deceased parents continue to benefit them.",
        "full":"\"When a son dies, his good deeds cease except three: ongoing charity, beneficial knowledge, and a pious child who prays for him.\"",
        "comment":"Motivates maintaining a spiritual bond after parents pass away via dua and charity.",
        "prompt":"Roz ek chhoti dua karo unke liye — app reminder set karo. (Set a daily reminder to pray for them.)",
        "citation":"Bihar al‑Anwar, vol. 21, p. 117"
    }
]

# Generate plan uses selected decade and optional Ahl al-Bayt guidance
def generate_plan(profile, include_ahl=False):
    decade = profile.get("birth_decade")
    base = PERSPECTIVES.get(decade, PERSPECTIVES["1970s"])

    comm = []
    comm.append(base["context"][0])
    comm.append("Tone: garamjoshi aur izzat se—soft, respectful, casual.")
    tech = profile.get("tech","moderate")
    if tech=="low":
        comm.append("Phone call ya face-to-face prefer karo.")
    else:
        comm.append("Simple messages with large text if needed.")

    health = profile.get("health",[])
    access = []
    for h in health:
        tip = base["health_tips"].get(h)
        if tip:
            access.append(f"{h.title()} tip: {tip}")

    scripts = []
    name = profile.get("name") or "aap"
    scripts.append({"title":"Personal opener","script":f"Aap kaise ho, {name}? Thoda time hai baat karne ke liye?"})
    for s in base["starter_scripts"]:
        scripts.append({"title":s["title"], "script":s["script"]})

    activities = base["activities"][:]
    slang_line = "Phrases: " + ", ".join([f"{w}" for w,_ in base["slang"][:3]])
    comm.append(slang_line)

    if include_ahl:
        comm.append("Ahl al-Bayt guidance added: adab, dua, aur izzat ko emphasize karo.")
        # merge Ahl al-Bayt scripts
        for p in AHLE_BAYT_SNIPPETS["phrases"]:
            scripts.insert(0, {"title":p[0], "script":p[1]})
        activities.insert(0, "Rozana chhoti dua aur company—unke saath waqt guzaaro.")

    micro = ["10 minute call—ek khula sawaal pucho.","Share one photo + ask a memory.","Offer one concrete help."]

    return {
        "generated_at": datetime.utcnow().isoformat(),
        "decade_label": base["label"],
        "communication": comm,
        "accessibility": access,
        "scripts": scripts,
        "activities": activities,
        "micro_goals": micro,
        "rationale":"Respectful, concrete communication recommended.",
    }

# Helpers for Teachings insertion and rendering
def insert_into_draft(script_text):
    cur = st.session_state.get("draft_text") or ""
    st.session_state["draft_text"] = cur.rstrip() + ("\n\n" if cur else "") + script_text

def render_teachings_tab():
    st.header("Teachings — Ahl al‑Bayt Guidance")
    st.write("Full texts, brief commentary, bilingual prompts, and citations.")
    cols = st.columns([3,1])
    with cols[0]:
        for h in HADITH_ENTRIES:
            st.subheader(h["title"])
            st.write(h["full"])
            st.write("*Commentary:* " + h["comment"])
            st.write("**Prompt:** " + h["prompt"])
            st.write("_Citation:_ " + h["citation"])
            if st.button(f"Insert prompt into draft — {h['id']}", key=f"insert_{h['id']}"):
                insert_into_draft(h["prompt"])
                st.success("Inserted into draft message.")
    with cols[1]:
        if st.button("Download Teachings (JSON)"):
            st.download_button("Download JSON", data=json.dumps(HADITH_ENTRIES, ensure_ascii=False, indent=2), file_name="teachings_hadiths.json", mime="application/json")

# Streamlit UI
st.set_page_config(page_title=APP_TITLE, layout="centered")
st.title(APP_TITLE)
st.markdown("Choose birth year — responses will adapt to the deduced decade. Toggle Ahl al‑Bayt guidance for faith-informed respectful prompts.")

# Session keys
for k in ("current_plan_id","last_generated","score_result","draft_text"):
    if k not in st.session_state:
        st.session_state[k] = None

# Sidebar saved plans
st.sidebar.header("Saved Plans")
plans = load_plans() or {}
if plans:
    for pid, pdata in sorted(plans.items(), key=lambda x: x[1].get("saved_at",""), reverse=True):
        if st.sidebar.button(f"Open: {pdata['profile'].get('name','Profile')} ({pdata['profile'].get('birth_year','')})", key=f"open_{pid}"):
            st.session_state.current_plan_id = pid
st.sidebar.write("---")
if st.sidebar.button("New profile"):
    st.session_state.current_plan_id = None
    st.session_state.last_generated = None
    st.session_state.score_result = None
    st.session_state.draft_text = None

# Tabs: Main and Teachings
tab_main, tab_teach = st.tabs(["Main","Teachings"])

with tab_main:
    # Profile form
    st.header("Create Parent Profile")
    with st.form("profile_form"):
        name = st.text_input("Naam (optional)")
        birth_year = st.number_input("Janam saal", min_value=1900, max_value=2026, value=1975, step=1)
        # derive decade correctly
        birth_decade = f"{(int(birth_year)//10)*10}s"
        st.write(f"Detected decade: {birth_decade}")
        col1, col2 = st.columns(2)
        with col1:
            tech = st.selectbox("Tech comfort", options=["low","moderate","high"], index=1)
            mobility = st.selectbox("Mobility", options=["good","limited","needs assistance"], index=0)
        with col2:
            hearing = st.checkbox("Hearing difficulty")
            vision = st.checkbox("Vision difficulty")
            memory = st.checkbox("Memory concerns")
        include_ahl = st.checkbox("Include Ahl al‑Bayt respectful guidance (add dua/phrases)", value=False)
        notes = st.text_area("Quick notes (hobby, language)", height=80)
        submit = st.form_submit_button("Generate plan")

    if submit:
        profile = {
            "id": str(uuid.uuid4()),
            "name": name.strip() or None,
            "birth_year": int(birth_year),
            "birth_decade": birth_decade,
            "tech": tech,
            "mobility": mobility,
            "health": [],
            "notes": notes.strip()
        }
        if hearing: profile["health"].append("hearing")
        if vision: profile["health"].append("vision")
        if memory: profile["health"].append("memory")

        plan = generate_plan(profile, include_ahl=include_ahl)
        st.session_state.last_generated = {"profile":profile,"plan":plan}
        st.session_state.current_plan_id = None
        st.session_state.score_result = None
        st.session_state.draft_text = None
        st.success("Plan generated for decade: " + plan["decade_label"])

    # Show preview if generated
    if st.session_state.last_generated:
        pdata = st.session_state.last_generated
        profile = pdata["profile"]
        plan = pdata["plan"]

        st.subheader("Preview — Profile")
        st.write(profile)
        st.subheader("Communication (sample)")
        for c in plan["communication"]:
            st.write("- " + c)
        st.subheader("Scripts")
        for s in plan["scripts"]:
            st.write(f"**{s['title']}** — {s['script']}")

        # Ahl al-Bayt quick prompts insertion area
        st.subheader("Ahl al‑Bayt quick prompts")
        for h in HADITH_ENTRIES:
            st.write(f"**{h['title']}** — {h['prompt']}")
            if st.button(f"Insert: {h['id']}", key=f"quick_{h['id']}"):
                insert_into_draft(h['prompt'])
                st.success("Inserted into draft.")

        st.subheader("Activities")
        for a in plan["activities"]:
            st.write("- " + a)

        st.subheader("Draft message — empathy check")
        if not st.session_state.draft_text:
            st.session_state.draft_text = f"Aap kaise ho, {profile.get('name','aap')}. Bas pooch raha tha, sab theek?"
        st.session_state.draft_text = st.text_area("Type message", value=st.session_state.draft_text, key="draft_area2")
        if st.button("Score message"):
            st.session_state.score_result = score_empathy(st.session_state.draft_text)
        if st.session_state.score_result is not None:
            st.info(f"Empathy score: {st.session_state.score_result}")

        if st.button("Save this plan"):
            all_plans = load_plans() or {}
            pid = profile["id"]
            all_plans[pid] = {"profile":profile,"plan":plan,"saved_at":datetime.utcnow().isoformat()}
            save_plans(all_plans)
            st.success("Plan saved.")
            st.session_state.current_plan_id = pid
            st.experimental_rerun()

    # Show saved plan if selected
    if st.session_state.current_plan_id:
        pid = st.session_state.current_plan_id
        plans = load_plans() or {}
        if pid in plans:
            pdata = plans[pid]
            st.header("Saved Plan")
            st.write(pdata["profile"])
            st.subheader("Plan summary")
            p = pdata["plan"]
            st.write("Decade: " + p.get("decade_label",""))
            st.write("Generated at: " + p.get("generated_at",""))
            st.subheader("Communication")
            for c in p["communication"]:
                st.write("- " + c)
            st.subheader("Scripts")
            for s in p["scripts"]:
                st.write(f"**{s['title']}** — {s['script']}")
            if st.button("Download JSON / Print-friendly"):
                st.download_button("Download JSON", data=json.dumps(pdata, indent=2, ensure_ascii=False), file_name=f"plan_{pid}.json", mime="application/json")
                st.info("Use browser Print to save PDF.")
        else:
            st.warning("Plan not found.")

    st.markdown("---")
    st.write("If decade isn't changing results, ensure you click 'Generate plan' after changing the birth year so the app recomputes the plan.")

with tab_teach:
    render_teachings_tab()
