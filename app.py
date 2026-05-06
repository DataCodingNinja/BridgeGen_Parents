# app.py
import streamlit as st
import json
import os
import uuid
from datetime import datetime

# ---------- Config ----------
DATA_DIR = "data"
PLANS_FILE = os.path.join(DATA_DIR, "plans.json")
APP_TITLE = "BridgeGen — Talk to Your 1970s Parent"
DEFAULT_DECade = "1970s"

# Ensure data dir
os.makedirs(DATA_DIR, exist_ok=True)

# ---------- Lightweight dataset (1970s context + slang) ----------
PERSPECTIVE = {
    "1970s": {
        "context": [
            "Grew up during shifting social norms, emphasis on stability, respect for family bonds.",
            "Work ethic: steady employment, pride in craftsmanship and providing for family.",
            "Communication tended to be more formal and face-to-face; emotional topics often indirect.",
        ],
        "values": [
            "Respect for elders and authority",
            "Pragmatism and responsibility",
            "Privacy and modesty about feelings",
        ],
        "slang": [
            ("Groovy", "Good, positive, or pleasing"),
            ("Far out", "Amazing or surprising"),
            ("Right on", "Agreement or approval"),
            ("Dig it", "Understand/appreciate"),
            ("Sock it to me", "Tell me straight"),
        ],
        "starter_scripts": [
            {
                "title": "Check-in (short)",
                "script": "Hey (Name), I was thinking about you—how've you been lately? Would love to hear something from your day."
            },
            {
                "title": "Memory prompt",
                "script": "Tell me about something from when you were young that made you feel proud. I'd really dig hearing it."
            },
            {
                "title": "Help offer",
                "script": "If anything's getting tricky, tell me and we'll sort it together. I'm here."
            },
        ],
        "activities": [
            "Look through old photos together and ask about each one.",
            "Cook a simple family recipe while video-calling or in-person.",
            "Create a short voice recording of their stories.",
            "Go for a gentle walk and ask about daily memories.",
        ],
        "health_tips": {
            "hearing": "Speak slowly, clearly, face them, reduce background noise.",
            "vision": "Use larger text, high contrast, offer to read aloud.",
            "mobility": "Suggest home-friendly activities; avoid long walks if needed.",
            "memory": "Use photos and concrete prompts; keep questions specific and gentle.",
        },
    }
}

# ---------- Utility: load/save plans ----------
def load_plans():
    if not os.path.exists(PLANS_FILE):
        return {}
    try:
        with open(PLANS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}

def save_plans(plans):
    with open(PLANS_FILE, "w", encoding="utf-8") as f:
        json.dump(plans, f, indent=2, ensure_ascii=False)

# ---------- Simple rule-based empathy scorer ----------
EMPATHY_KEYWORDS = {
    "appreciate": 2, "thanks": 2, "thank": 2, "sorry": 1, "i hear": 2, "i understand": 2,
    "how": 1, "would you": 1, "could i": 1, "feel": 1, "help": 1
}
def score_empaty(text):
    t = text.lower()
    score = 0
    for k, v in EMPATHY_KEYWORDS.items():
        if k in t:
            score += v
    # length and softness adjustments
    if len(t.split()) < 3:
        score -= 1
    return max(0, score)

# ---------- Engine: generate plan based on profile ----------
def generate_plan(profile):
    decade = profile.get("birth_decade", DEFAULT_DECade)
    base = PERSPECTIVE.get(decade, PERSPECTIVE[DEFAULT_DECade])

    # Communication suggestions
    comm = []
    comm.append(f"Context: {base['context'][0]}")
    comm.append("Be patient, keep tone warm and respectful.")
    tech = profile.get("tech", "moderate")
    if tech == "low":
        comm.append("Prefer phone calls or in-person chats over texts.")
    else:
        comm.append("Use simple apps and large text if using messages or video calls.")
    # Health-aware tips
    health = profile.get("health", [])
    access = []
    for h in health:
        tip = base["health_tips"].get(h)
        if tip:
            access.append(f"{h.title()} tip: {tip}")
    # Scripts and activities
    scripts = []
    for s in base["starter_scripts"]:
        scripts.append({"title": s["title"], "script": s["script"]})
    activities = base["activities"][:]
    # Add personalized script example
    name = profile.get("name") or "there"
    scripts.insert(0, {"title": "Personalized opener", "script": f"Hey {name}, I was thinking about you—got a minute to chat?"})

    # Add 70s slang sprinkling
    slang_line = "Try a gentle slang nod (only if they'd like it): " + ", ".join([f"{w} ({d})" for w, d in base["slang"][:3]])
    comm.append(slang_line)

    # Daily micro-goals
    micro = [
        "Call for 10 minutes and ask one open question about a memory.",
        "Share one photo and request one story about it.",
        "Offer one specific help (run an errand, set up meds reminder)."
    ]

    rationale = "Family-first, respectful, and concrete communication works best with this generation."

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
st.markdown("A lightweight tool to help Gen Zs and Millennials connect with parents from the 1970s — with empathy, health-aware adjustments, and a dash of 70s slang.")

# Sidebar: saved plans
st.sidebar.header("Saved Plans")
plans = load_plans()
if plans:
    for pid, pdata in sorted(plans.items(), key=lambda x: x[1].get("saved_at", ""), reverse=True):
        if st.sidebar.button(f"Open: {pdata['profile'].get('name','Profile')} ({pdata['profile'].get('birth_year','')})", key=f"open_{pid}"):
            st.session_state.get_plan = pid
st.sidebar.write("----")
if st.sidebar.button("New profile"):
    st.session_state.get_plan = None

# Main: form to create profile
st.header("Create Parent Profile")
with st.form("profile_form"):
    name = st.text_input("Name (optional)")
    birth_year = st.number_input("Birth year", min_value=1900, max_value=2026, value=1975, step=1)
    # deduce decade
    birth_decade = f"{(birth_year//10)*10}s"
    col1, col2 = st.columns(2)
    with col1:
        tech = st.selectbox("Tech comfort", options=["low", "moderate", "high"], index=1, help="How comfortable are they with phones/apps?")
        mobility = st.selectbox("Mobility", options=["good", "limited", "needs assistance"], index=0)
    with col2:
        hearing = st.checkbox("Hearing difficulty")
        vision = st.checkbox("Vision difficulty")
        memory = st.checkbox("Memory concerns")
    notes = st.text_area("Quick notes (e.g., favorite hobbies, language)", height=80)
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
        "notes": notes.strip(),
    }
    if hearing:
        profile["health"].append("hearing")
    if vision:
        profile["health"].append("vision")
    if memory:
        profile["health"].append("memory")
    plan = generate_plan(profile)
    # preview
    st.success("Plan generated — pick actions below.")
    st.subheader("Profile")
    st.write(profile)
    st.subheader("Communication Suggestions")
    for p in plan["communication"]:
        st.write("- " + p)
    st.subheader("Accessibility / Health-aware tips")
    if plan["accessibility"]:
        for a in plan["accessibility"]:
            st.write("- " + a)
    else:
        st.write("No special health flags selected.")
    st.subheader("Starter scripts")
    for s in plan["scripts"]:
        st.write(f"**{s['title']}**")
        st.write(s['script'])
    st.subheader("Activities")
    for a in plan["activities"]:
        st.write("- " + a)
    st.subheader("Daily micro-goals")
    for m in plan["micro_goals"]:
        st.write("- " + m)

    # empathy scorer
    st.subheader("Draft a message and get a quick empathy score")
    draft = st.text_area("Type a short message you'd send", value=f"Hi {profile.get('name','there')}, just checking in—love you.")
    if st.button("Score message"):
        s = score_empaty(draft)
        st.info(f"Empathy score: {s} (higher is more empathetic).")
        if s < 2:
            st.warning("Consider adding appreciation or an open question to increase warmth.")
    # Save option
    if st.button("Save this plan"):
        saved = plans
        pid = profile["id"]
        saved[pid] = {
            "profile": profile,
            "plan": plan,
            "saved_at": datetime.utcnow().isoformat()
        }
        save_plans(saved)
        st.success("Plan saved locally.")
        st.session_state.get_plan = pid

# If a saved plan is selected in sidebar, show it
if st.session_state.get("get_plan"):
    pid = st.session_state.get_plan
    if pid and pid in plans:
        pdata = plans[pid]
        st.header("Saved Plan")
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
        if st.button("Export printable summary"):
            # Render minimal printable view by opening in new tab is not straightforward in Streamlit;
            # so we provide a downloadable JSON and show the print-friendly text.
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
            st.info("Use your browser Print (Ctrl/Cmd+P) to save as PDF or print a hard copy.")

# Footer / help
st.markdown("---")
st.write("Quick tips: Keep conversations short and specific, use photos or objects to prompt memories, and offer concrete help.")
st.write("Sprinkle a gentle 70s nod like 'That was groovy to hear' only if they appreciate old-school slang.")
