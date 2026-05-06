# app.py
import streamlit as st
import json
import os
import uuid
from datetime import datetime
from threading import Lock

# ---------- Config ----------
DATA_DIR = "data"
PLANS_FILE = os.path.join(DATA_DIR, "plans.json")
APP_TITLE = "BridgeGen — Aap Kaise Ho? (Casual)"
DEFAULT_DECADE = "1970s"

os.makedirs(DATA_DIR, exist_ok=True)

# ---------- Thread-safe file access ----------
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

# ---------- Dataset with casual bilingual phrasing ----------
PERSPECTIVE = {
    "1970s": {
        "context": [
            "Bachpan aur jawani 1970s mein guzri — family, izzat, aur mehnat important thi.",
            "Work-life: steady job aur ghar chalana; emotions zyada openly discuss nahi hote thay.",
        ],
        "values": [
            "Buzurgon ki izzat",
            "Majboot zimmedari (responsibility)",
            "Privacy aur sharmili feelings",
        ],
        "slang": [
            ("Aap kaise ho?", "How are you?"),
            ("Kaisa chal raha hai?", "How's it going?"),
            ("Bahut accha", "Very good"),
            ("Yaar", "Friend/familiar address"),
            ("Bas theek hoon", "I'm fine"),
        ],
        "starter_scripts": [
            {
                "title": "Chhota check-in",
                "script": "Aap kaise ho? Aaj din kaisa guzra? (Hey, how are you? How was your day?)"
            },
            {
                "title": "Yaadon ka sawaal",
                "script": "Batao zara jab aap chhote the to sabse yaadgar pal kaunsa tha? (Tell me a memorable moment from when you were young.)"
            },
            {
                "title": "Madad offer",
                "script": "Agar kuch mushkil ho raha hai to batao, main madad kar dunga/dungi. (If something's hard, tell me—I'll help.)"
            },
        ],
        "activities": [
            "Purani photos dekho aur unke baare mein pucho. (Look through old photos and ask about them.)",
            "Ghar ka koi aasan recipe saath banaao. (Cook a simple family recipe together.)",
            "Unki kahani record karo—voice ya short video. (Record their stories.)",
            "Halka sa walk pe jao aur baatein share karo. (Go for a gentle walk and talk.)",
        ],
        "health_tips": {
            "hearing": "Aawaz dheemi aur saaf rakho; background noise kam karo. (Speak clearly, reduce noise.)",
            "vision": "Bade fonts aur high contrast use karo; padhne mein madad karo. (Use larger text/high contrast.)",
            "mobility": "Ghar ke aas paas ya ghar ke andar aasaan activities suggest karo. (Suggest home-friendly activities.)",
            "memory": "Photos aur specific prompts do; seedhe aur simple sawaal pucho. (Use photos and simple questions.)",
        },
    }
}

# ---------- Load/save plans ----------
def load_plans():
    return safe_load_json(PLANS_FILE)

def save_plans(plans):
    safe_save_json(PLANS_FILE, plans)

# ---------- Simple empathy scorer ----------
EMPATHY_KEYWORDS = {
    "thank": 2, "thanks": 2, "appreciate": 2, "sorry": 1, "samajh": 2, "samajhta":2, "samajhti":2,
    "kaise": 1, "kya": 1, "help": 1, "madad": 1, "pyar": 1
}
def score_empathy(text):
    t = text.lower()
    score = 0
    for k, v in EMPATHY_KEYWORDS.items():
        if k in t:
            score += v
    if len(t.split()) < 3:
        score -= 1
    return max(0, score)

# ---------- Plan generator ----------
def generate_plan(profile):
    decade = profile.get("birth_decade", DEFAULT_DECADE)
    base = PERSPECTIVE.get(decade, PERSPECTIVE[DEFAULT_DECADE])

    comm = []
    comm.append(base["context"][0])
    comm.append("Tone: garamjoshi aur izzat se—soft, respectful, casual. (Warmth + respect.)")
    tech = profile.get("tech", "moderate")
    if tech == "low":
        comm.append("Phone call ya face-to-face prefer karo—text kam use karo. (Prefer phone/in-person.)")
    else:
        comm.append("Simple apps aur bada font use karo jab messages bhejo. (Use simple apps + large text.)")

    health = profile.get("health", [])
    access = []
    for h in health:
        tip = base["health_tips"].get(h)
        if tip:
            access.append(f"{h.title()} tip: {tip}")

    scripts = []
    name = profile.get("name") or "aap"
    scripts.append({"title": "Personalized opener", "script": f"Aap kaise ho, {name}? Thoda time hai baat karne ke liye? (How are you, {name}? Got time to chat?)"})
    for s in base["starter_scripts"]:
        scripts.append({"title": s["title"], "script": s["script"]})

    activities = base["activities"][:]

    slang_line = "Friendly phrases to sprinkle: " + ", ".join([f"{w} — {d}" for w, d in base["slang"][:4]])
    comm.append(slang_line)

    micro = [
        "10 minute call—ek khula sawaal pucho (ask one open question).",
        "Ek purani photo share karo aur ek kahani maango. (Share one photo + ask story.)",
        "Ek chhota sa madad ka offer do—concrete help. (Offer concrete help.)"
    ]

    rationale = "Seedha, izzat bhara, aur practical communication zyada chalti hai—photos aur concrete madad ka bohot asar hota hai."

    return {
        "generated_at": datetime.utcnow().isoformat(),
        "communication": comm,
        "accessibility": access,
        "scripts": scripts,
        "activities": activities,
        "micro_goals": micro,
        "rationale": rationale,
    }

# ---------- Streamlit UI ----------
st.set_page_config(page_title=APP_TITLE, layout="centered")
st.title(APP_TITLE)
st.markdown("Casual bilingual app: mix of English and conversational Hindi/Urdu phrases (e.g., 'Aap kaise ho?') to help connect with 1970s parents.")

# Initialize session state keys
if "current_plan_id" not in st.session_state:
    st.session_state.current_plan_id = None
if "last_generated" not in st.session_state:
    st.session_state.last_generated = None
if "score_result" not in st.session_state:
    st.session_state.score_result = None

# Sidebar: saved plans (reloaded each run)
st.sidebar.header("Saved Plans")
plans = load_plans() or {}
if plans:
    for pid, pdata in sorted(plans.items(), key=lambda x: x[1].get("saved_at", ""), reverse=True):
        if st.sidebar.button(f"Open: {pdata['profile'].get('name','Profile')} ({pdata['profile'].get('birth_year','')})", key=f"open_{pid}"):
            st.session_state.current_plan_id = pid
st.sidebar.write("----")
if st.sidebar.button("New profile"):
    st.session_state.current_plan_id = None
    st.session_state.last_generated = None
    st.session_state.score_result = None

# Main: form to create profile
st.header("Create Parent Profile — Aap kaise ho style")
with st.form("profile_form"):
    name = st.text_input("Naam (optional)")
    birth_year = st.number_input("Janam saal (Birth year)", min_value=1900, max_value=2026, value=1975, step=1)
    birth_decade = f"{(birth_year//10)*10}s"
    col1, col2 = st.columns(2)
    with col1:
        tech = st.selectbox("Tech comfort (kitna aata hai?)", options=["low", "moderate", "high"], index=1)
        mobility = st.selectbox("Mobility", options=["good", "limited", "needs assistance"], index=0)
    with col2:
        hearing = st.checkbox("Sunnne mein dikkat (Hearing difficulty)")
        vision = st.checkbox("Dekhne mein dikkat (Vision difficulty)")
        memory = st.checkbox("Yaadasht concerns (Memory concerns)")
    notes = st.text_area("Quick notes (hobbies, zubaan, etc.)", height=80)
    submit = st.form_submit_button("Plan banao (Generate plan)")

if submit:
    profile = {
        "id": str(uuid.uuid4()),
        "name": name.strip() or None,
        "birth_year": int(birth_year),
        "birth_decade": birth_decade,
        "tech": tech,
        "mobility": mobility,
        "health": [],
        "notes": notes.strip(),
    }
    if hearing:
        profile["health"].append("hearing")
    if vision:
        profile["health"].append("vision")
    if memory:
        profile["health"].append("memory")

    plan = generate_plan(profile)
    st.session_state.last_generated = {"profile": profile, "plan": plan}
    st.session_state.current_plan_id = None
    st.session_state.score_result = None
    st.success("Plan generated. Scroll down to preview and save.")

# If a generated plan exists in session state, show preview and actions
if st.session_state.get("last_generated"):
    pdata = st.session_state.last_generated
    profile = pdata["profile"]
    plan = pdata["plan"]

    st.subheader("Preview — Profile")
    st.write(profile)
    st.subheader("Preview — Communication Suggestions (Baatein karne ke tareeke)")
    for p in plan["communication"]:
        st.write("- " + p)
    st.subheader("Accessibility / Health tips")
    if plan["accessibility"]:
        for a in plan["accessibility"]:
            st.write("- " + a)
    else:
        st.write("Koi khaas health flag nahi select kiya gaya. (No special flags selected.)")
    st.subheader("Starter scripts (Seedhi boli)")
    for s in plan["scripts"]:
        st.write(f"**{s['title']}**")
        st.write(s['script'])
    st.subheader("Activities")
    for a in plan["activities"]:
        st.write("- " + a)
    st.subheader("Daily micro-goals")
    for m in plan["micro_goals"]:
        st.write("- " + m)

    # Draft message + empathy scoring using session state
    st.subheader("Draft message — empathy check")
    if "draft_text" not in st.session_state:
        st.session_state.draft_text = f"Aap kaise ho, {profile.get('name','aap')}. Bas pooch raha tha, sab theek? (How are you—just checking.)"
    st.session_state.draft_text = st.text_area("Apna message likho (Type a short message)", value=st.session_state.draft_text, key="draft_area")
    if st.button("Score karo (Score message)"):
        s = score_empathy(st.session_state.draft_text)
        st.session_state.score_result = s

    if st.session_state.score_result is not None:
        s = st.session_state.score_result
        st.info(f"Empathy score: {s} (zyaada score = zyada warmth).")
        if s < 2:
            st.warning("Thoda appreciation ya khula sawaal jodho — jaise 'Aapka kya haal hai?'. (Add appreciation or open question.)")

    # Save the generated plan
    if st.button("Is plan ko save karo (Save this plan)"):
        plans = load_plans() or {}
        pid = profile["id"]
        plans[pid] = {
            "profile": profile,
            "plan": plan,
            "saved_at": datetime.utcnow().isoformat()
        }
        save_plans(plans)
        st.success("Plan saved locally.")
        st.session_state.current_plan_id = pid
        # refresh the plans variable for sidebar next rerun
        st.experimental_rerun()

# If a saved plan is selected in sidebar, show it
if st.session_state.get("current_plan_id"):
    pid = st.session_state.current_plan_id
    plans = load_plans() or {}
    if pid in plans:
        pdata = plans[pid]
        st.header("Saved Plan — Dekho")
        st.write(pdata["profile"])
        st.subheader("Plan summary")
        p = pdata["plan"]
        st.write("Rationale: " + p.get("rationale", ""))
        st.write("Generated at: " + p.get("generated_at", ""))
        st.write("----")
        st.subheader("Communication")
        for c in p["communication"]:
            st.write("- " + c)
        st.subheader("Scripts")
        for s in p["scripts"]:
            st.write(f"**{s['title']}** — {s['script']}")
        st.subheader("Activities")
        for a in p["activities"]:
            st.write("- " + a)
        st.subheader("Accessibility")
        for a in p.get("accessibility", []):
            st.write("- " + a)
        if st.button("Printable summary / Download"):
            st.download_button("Download plan as JSON", data=json.dumps(pdata, indent=2, ensure_ascii=False), file_name=f"plan_{pid}.json", mime="application/json")
            st.markdown("### Print-friendly summary")
            st.markdown(f"**Profile:** {pdata['profile'].get('name','')} — Born {pdata['profile'].get('birth_year')}")
            st.markdown("**Communication suggestions:**")
            for c in p["communication"]:
                st.markdown(f"- {c}")
            st.markdown("**Starter scripts:**")
            for s in p["scripts"]:
                st.markdown(f"- **{s['title']}**: {s['script']}")
            st.markdown("**Activities:**")
            for a in p["activities"]:
                st.markdown(f"- {a}")
            st.info("Browser se Print (Ctrl/Cmd+P) use karke PDF bana sakte ho. (Use browser Print to save as PDF.)")
    else:
        st.warning("Selected plan not found. It may have been moved or deleted.")

st.markdown("---")
st.write("Tip: Short, respectful, aur specific sawaal zyada kaam karte hain. (Short, respectful, specific questions work best.)")
