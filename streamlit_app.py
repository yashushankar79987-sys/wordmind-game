import base64
import html
import importlib
import os
import sys
import streamlit as st
import streamlit.components.v1 as components

_APP_DIR = os.path.dirname(os.path.abspath(__file__))
if _APP_DIR not in sys.path:
    sys.path.insert(0, _APP_DIR)

import wordmind_core

if not hasattr(wordmind_core, "CATEGORIES") or not hasattr(wordmind_core, "pick_word"):
    importlib.invalidate_caches()
    try:
        wordmind_core = importlib.reload(wordmind_core)
    except Exception:
        sys.modules.pop("wordmind_core", None)
        import wordmind_core

from wordmind_core import CATEGORIES, DIFFICULTIES, VOCAB, WordMindML, pick_word

MAX_LIVES = 6
MAX_HINTS = 2
QWERTY_ROWS = [
    ["Q", "W", "E", "R", "T", "Y", "U", "I", "O", "P"],
    ["A", "S", "D", "F", "G", "H", "J", "K", "L"],
    ["Z", "X", "C", "V", "B", "N", "M"],
]

st.set_page_config(page_title="Word Mind", page_icon="🧠", layout="centered")
ml_model = WordMindML(VOCAB)


@st.cache_data
def load_bg_data_uri():
    """Load static/bg.jpg as a base64 data URI for the app background."""
    bg_path = os.path.join(_APP_DIR, "static", "bg.jpg")
    if not os.path.exists(bg_path):
        return ""
    with open(bg_path, "rb") as f:
        encoded = base64.b64encode(f.read()).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"


def _load_round(category, difficulty, exclude):
    """Pick and populate a new round in session state."""
    picked = pick_word(category=category, difficulty=difficulty, exclude=exclude)
    st.session_state.secret = picked["word"]
    st.session_state.target_category = picked["category"]
    st.session_state.target_difficulty = picked["difficulty"]
    st.session_state.target_hint = picked["hint"]
    st.session_state.guessed = []
    st.session_state.wrong_count = 0
    st.session_state.status = "playing"
    st.session_state.hints_used = 0
    st.session_state.revealed_hint_letters = []
    st.session_state.letter_input = ""
    st.session_state.pending_sfx = ""
    recent = list(st.session_state.get("recent_words", []))
    recent.append(picked["word"])
    if len(recent) > 20:
        recent.pop(0)
    st.session_state.recent_words = recent


def init_state():
    """Initialize Streamlit session state safely, even across app version updates."""
    st.session_state.setdefault("wins", 0)
    st.session_state.setdefault("losses", 0)
    st.session_state.setdefault("streak", 0)
    st.session_state.setdefault("best", 0)
    st.session_state.setdefault("muted", False)
    st.session_state.setdefault("category", "All")
    st.session_state.setdefault("difficulty", "medium")
    st.session_state.setdefault("recent_words", [])

    required_round_keys = (
        "secret",
        "target_category",
        "target_difficulty",
        "target_hint",
        "guessed",
        "wrong_count",
        "status",
        "hints_used",
        "revealed_hint_letters",
    )
    if any(k not in st.session_state for k in required_round_keys):
        _load_round(
            st.session_state.category,
            st.session_state.difficulty,
            st.session_state.recent_words,
        )


def start_new_round():
    """Start a new round using the active category and difficulty."""
    _load_round(
        st.session_state.category,
        st.session_state.difficulty,
        st.session_state.get("recent_words", []),
    )


def on_category_change():
    """Start a fresh round when category changes."""
    st.session_state.category = st.session_state.cat_select
    start_new_round()


def on_difficulty_change():
    """Start a fresh round when difficulty changes."""
    st.session_state.difficulty = st.session_state.diff_select.lower()
    start_new_round()


def toggle_sound():
    """Toggle sound mute state."""
    st.session_state.muted = not st.session_state.muted
    st.session_state.pending_sfx = ""


def reveal_hint():
    """Allow up to 2 letter-reveal hints per question while Question stays visible."""
    if st.session_state.status != "playing" or st.session_state.hints_used >= MAX_HINTS:
        return

    guessed_set = set(st.session_state.guessed)
    unguessed = [ch for ch in st.session_state.secret if ch.isalpha() and ch not in guessed_set]
    if not unguessed:
        return

    pattern = "".join(ch if (not ch.isalpha() or ch in guessed_set) else "_" for ch in st.session_state.secret)
    ml = ml_model.analyze_state(pattern, st.session_state.guessed)
    reveal_char = ml.get("hint", "?")
    if reveal_char not in unguessed:
        reveal_char = unguessed[0]

    st.session_state.hints_used += 1
    revealed = list(st.session_state.get("revealed_hint_letters", []))
    revealed.append(reveal_char)
    st.session_state.revealed_hint_letters = revealed
    make_guess(reveal_char)
    if st.session_state.status == "playing":
        st.session_state.pending_sfx = "hint"


def is_word_solved():
    """Check whether all alphabetic characters in secret have been guessed."""
    guessed_set = set(st.session_state.guessed)
    return all((not ch.isalpha()) or (ch in guessed_set) for ch in st.session_state.secret)


def make_guess(letter):
    """Handle a single A-Z letter guess."""
    st.session_state.letter_input = ""
    if st.session_state.status != "playing":
        return
    letter = (letter or "").strip().upper()
    if len(letter) != 1 or not letter.isalpha():
        return
    if letter in st.session_state.guessed:
        return

    st.session_state.guessed.append(letter)
    if letter in st.session_state.secret:
        if is_word_solved():
            st.session_state.status = "won"
            st.session_state.wins += 1
            st.session_state.streak += 1
            if st.session_state.streak > st.session_state.best:
                st.session_state.best = st.session_state.streak
            st.session_state.pending_sfx = "win"
        else:
            st.session_state.pending_sfx = "correct"
    else:
        st.session_state.wrong_count += 1
        if st.session_state.wrong_count >= MAX_LIVES:
            st.session_state.status = "lost"
            st.session_state.losses += 1
            st.session_state.streak = 0
            st.session_state.pending_sfx = "lose"
        else:
            st.session_state.pending_sfx = "wrong"


def handle_text_guess():
    """Handle mobile/desktop text input guess."""
    raw = st.session_state.get("letter_input", "")
    st.session_state.letter_input = ""
    for ch in raw:
        if ch.isalpha():
            make_guess(ch)


def build_stage_svg(status, wrong_count):
    """Render progressive 6-part hangman SVG or flying-kiss-toward-screen win SVG."""
    if status == "won":
        return """
        <svg width="240" height="150" viewBox="0 0 240 150">
          <circle cx="120" cy="48" r="22" fill="#fde047" stroke="#facc15" stroke-width="2"/>
          <circle cx="112" cy="44" r="3" fill="#0f172a"/>
          <path d="M124 44 Q128 40 132 44" stroke="#0f172a" stroke-width="2.5" fill="none" stroke-linecap="round"/>
          <circle cx="120" cy="56" r="3.5" fill="#f43f5e"/>
          <line x1="120" y1="70" x2="120" y2="115" stroke="#fb7185" stroke-width="6" stroke-linecap="round"/>
          <line x1="120" y1="85" x2="142" y2="66" stroke="#fb7185" stroke-width="5" stroke-linecap="round"/>
          <line x1="120" y1="85" x2="96" y2="100" stroke="#fb7185" stroke-width="5" stroke-linecap="round"/>
          <line x1="120" y1="115" x2="103" y2="142" stroke="#fb7185" stroke-width="5" stroke-linecap="round"/>
          <line x1="120" y1="115" x2="137" y2="142" stroke="#fb7185" stroke-width="5" stroke-linecap="round"/>
          <g class="kiss-toward-1"><text x="120" y="64" text-anchor="middle" font-size="20">💋</text></g>
          <g class="kiss-toward-2"><text x="120" y="64" text-anchor="middle" font-size="18">❤️</text></g>
          <g class="kiss-toward-3"><text x="120" y="64" text-anchor="middle" font-size="16">😘</text></g>
        </svg>
        """

    remaining = MAX_LIVES - wrong_count
    face = ""
    if wrong_count >= 1:
        if status == "lost":
            face = (
                '<text x="120" y="54" text-anchor="middle" fill="#ef4444" font-size="10" font-weight="bold">X  X</text>'
                '<path d="M113 60 Q120 55 127 60" stroke="#ef4444" stroke-width="2" fill="none"/>'
            )
        elif remaining <= 1:
            face = (
                '<circle cx="115" cy="49" r="1.7" fill="#f8fafc"/>'
                '<circle cx="125" cy="49" r="1.7" fill="#f8fafc"/>'
                '<path d="M135 45c2 3 2 5 0 6c-2-1-2-3 0-6z" fill="#38bdf8"/>'
                '<path d="M114 59 Q120 55 126 59" stroke="#facc15" stroke-width="2" fill="none"/>'
            )
        else:
            face = (
                '<circle cx="115" cy="49" r="1.6" fill="#f8fafc"/>'
                '<circle cx="125" cy="49" r="1.6" fill="#f8fafc"/>'
                '<line x1="115" y1="58" x2="125" y2="58" stroke="#f8fafc" stroke-width="2" stroke-linecap="round"/>'
            )

    head = '<circle cx="120" cy="52" r="14" stroke="#f8fafc" stroke-width="3.5" fill="#0f172a"/>' if wrong_count >= 1 else ""
    torso = '<line x1="120" y1="66" x2="120" y2="104" stroke="#f8fafc" stroke-width="3.5" stroke-linecap="round"/>' if wrong_count >= 2 else ""
    l_arm = '<line x1="120" y1="76" x2="98" y2="92" stroke="#f8fafc" stroke-width="3.5" stroke-linecap="round"/>' if wrong_count >= 3 else ""
    r_arm = '<line x1="120" y1="76" x2="142" y2="92" stroke="#f8fafc" stroke-width="3.5" stroke-linecap="round"/>' if wrong_count >= 4 else ""
    l_leg = '<line x1="120" y1="104" x2="102" y2="128" stroke="#f8fafc" stroke-width="3.5" stroke-linecap="round"/>' if wrong_count >= 5 else ""
    r_leg = '<line x1="120" y1="104" x2="138" y2="128" stroke="#f8fafc" stroke-width="3.5" stroke-linecap="round"/>' if wrong_count >= 6 else ""

    return f"""
    <svg width="200" height="150" viewBox="0 0 200 150">
      <line x1="30" y1="140" x2="110" y2="140" stroke="#94a3b8" stroke-width="4" stroke-linecap="round"/>
      <line x1="55" y1="140" x2="55" y2="18" stroke="#94a3b8" stroke-width="4" stroke-linecap="round"/>
      <line x1="55" y1="18" x2="120" y2="18" stroke="#94a3b8" stroke-width="4" stroke-linecap="round"/>
      <g class="{'sway' if status == 'lost' else ''}">
        <line x1="120" y1="18" x2="120" y2="38" stroke="#d97706" stroke-width="3"/>
        {head}{face}{torso}{l_arm}{r_arm}{l_leg}{r_leg}
      </g>
    </svg>
    """


def render_stage_iframe(status, wrong_count, remaining, category, difficulty, sfx_event, muted):
    """Render animated SVG stage + optional confetti + Web Audio SFX inside st.iframe."""
    dots_html = []
    for i in range(MAX_LIVES):
        cls = "life-dot"
        if i >= remaining:
            cls += " lost"
        elif remaining == 1:
            cls += " danger"
        dots_html.append(f'<span class="{cls}"></span>')

    svg_markup = build_stage_svg(status, wrong_count)
    safe_cat = html.escape(category)
    safe_diff = html.escape(difficulty)
    confetti_js = "launchConfetti();" if status == "won" else ""

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
      <style>
        html, body {{
          margin: 0;
          padding: 0;
          background: transparent;
          height: 100%;
          overflow: hidden;
          font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
        }}
        .wm-stage {{
          background: rgba(17, 11, 19, 0.9);
          border-radius: 12px;
          height: 186px;
          display: flex;
          flex-direction: column;
          align-items: center;
          justify-content: center;
          border: 1px solid #593545;
          padding: 6px 10px;
          box-sizing: border-box;
          position: relative;
        }}
        #confetti {{
          position: absolute;
          inset: 0;
          width: 100%;
          height: 100%;
          pointer-events: none;
        }}
        .lives-bar {{
          width: 100%;
          display: flex;
          align-items: center;
          justify-content: space-between;
          z-index: 2;
        }}
        .lives-dots {{ display: flex; gap: 5px; align-items: center; }}
        .life-dot {{
          width: 10px; height: 10px; border-radius: 999px; background: #4ade80;
        }}
        .life-dot.lost {{ background: #334155; }}
        .life-dot.danger {{ background: #f87171; animation: warnPulse 1s ease-in-out infinite; }}
        .badges {{ display: flex; gap: 5px; }}
        .badge {{
          background: #2c1d28; color: #fda4af; border: 1px solid #593545;
          border-radius: 999px; padding: 2px 8px; font-size: 11px; font-weight: 600;
          text-transform: capitalize;
        }}
        @keyframes warnPulse {{
          0%, 100% {{ transform: scale(1); }}
          50% {{ transform: scale(1.22); }}
        }}
        @keyframes kissTowardsScreen {{
          0% {{ transform: translate(0px, 0px) scale(0.35); opacity: 0; }}
          20% {{ opacity: 1; }}
          80% {{ opacity: 1; }}
          100% {{ transform: translate(0px, 16px) scale(3.2); opacity: 0; }}
        }}
        .kiss-toward-1 {{ animation: kissTowardsScreen 1.6s ease-in infinite; transform-box: fill-box; transform-origin: center; }}
        .kiss-toward-2 {{ animation: kissTowardsScreen 1.6s ease-in 0.5s infinite; transform-box: fill-box; transform-origin: center; }}
        .kiss-toward-3 {{ animation: kissTowardsScreen 1.6s ease-in 1.0s infinite; transform-box: fill-box; transform-origin: center; }}
        @keyframes swing {{
          0%, 100% {{ transform: rotate(-4deg); }}
          50% {{ transform: rotate(4deg); }}
        }}
        .sway {{ transform-box: view-box; transform-origin: 120px 18px; animation: swing 2s ease-in-out infinite; }}
      </style>
    </head>
    <body>
      <div class="wm-stage">
        <canvas id="confetti"></canvas>
        <div class="lives-bar">
          <div class="lives-dots">{''.join(dots_html)}</div>
          <div class="badges">
            <span class="badge">{safe_cat}</span>
            <span class="badge">{safe_diff}</span>
          </div>
        </div>
        {svg_markup}
      </div>
      <script>
        function launchConfetti() {{
          const canvas = document.getElementById('confetti');
          const ctx = canvas.getContext('2d');
          canvas.width = canvas.offsetWidth;
          canvas.height = canvas.offsetHeight;
          const colors = ['#4ade80', '#38bdf8', '#fbbf24', '#f472b6', '#a78bfa'];
          let parts = [];
          for (let i = 0; i < 65; i++) {{
            const left = i % 2 === 0;
            parts.push({{
              x: left ? canvas.width * 0.2 : canvas.width * 0.8,
              y: canvas.height * 0.5,
              vx: (left ? 1 : -1) * (2 + Math.random() * 5),
              vy: -(4 + Math.random() * 5),
              w: 5 + Math.random() * 4,
              h: 3 + Math.random() * 3,
              c: colors[i % colors.length],
              life: 1
            }});
          }}
          function tick() {{
            ctx.clearRect(0, 0, canvas.width, canvas.height);
            parts.forEach(p => {{
              p.x += p.vx; p.y += p.vy; p.vy += 0.22; p.life -= 0.015;
              ctx.globalAlpha = Math.max(0, p.life);
              ctx.fillStyle = p.c;
              ctx.fillRect(p.x, p.y, p.w, p.h);
            }});
            parts = parts.filter(p => p.life > 0 && p.y < canvas.height + 10);
            if (parts.length) requestAnimationFrame(tick);
          }}
          tick();
        }}
        {confetti_js}
      </script>
    </body>
    </html>
    """


def render_word_slots():
    """Render word slots matching the dark Word Mind template."""
    guessed_set = set(st.session_state.guessed)
    is_lost = st.session_state.status == "lost"
    groups = []
    for word in st.session_state.secret.split(" "):
        slots = []
        for ch in word:
            if not ch.isalpha():
                slots.append(f'<div class="wm-slot">{html.escape(ch)}</div>')
            elif ch in guessed_set:
                slots.append(f'<div class="wm-slot revealed">{html.escape(ch)}</div>')
            elif is_lost:
                slots.append(f'<div class="wm-slot missed">{html.escape(ch)}</div>')
            else:
                slots.append('<div class="wm-slot"></div>')
        groups.append(f'<div class="wm-word-group">{"".join(slots)}</div>')
    return f'<div class="wm-word-display">{"".join(groups)}</div>'


init_state()

remaining = MAX_LIVES - st.session_state.wrong_count
sfx_to_play = st.session_state.get("pending_sfx", "")
st.session_state.pending_sfx = ""
bg_data_uri = load_bg_data_uri()
app_bg_css = (
    f'linear-gradient(rgba(18, 12, 20, 0.42), rgba(18, 12, 20, 0.5)), url("{bg_data_uri}") center center / cover no-repeat fixed'
    if bg_data_uri
    else "#160f19"
)

st.markdown(
    f"""
    <style>
      .stApp {{
        background: {app_bg_css} !important;
        color: #fff1f2;
      }}
      [data-testid="stHeader"] {{
        background: transparent !important;
      }}
      .stApp [data-testid="stButton"] button[kind="secondary"] {{
        background: rgba(44, 29, 40, 0.92) !important;
        color: #fff1f2 !important;
        border: 1px solid #6b3b4e !important;
        border-radius: 8px !important;
        transition: all 0.16s ease !important;
      }}
      .stApp [data-testid="stButton"] button[kind="secondary"]:hover:not(:disabled) {{
        background: #fb7185 !important;
        color: #180f18 !important;
        border-color: #fda4af !important;
      }}
      .stApp [data-testid="stButton"] button[kind="primary"] {{
        background: linear-gradient(135deg, #e11d48, #f97316) !important;
        color: #ffffff !important;
        border: 1px solid #fda4af !important;
        border-radius: 8px !important;
      }}
      .stApp [data-testid="stButton"] button[kind="primary"]:hover:not(:disabled) {{
        background: linear-gradient(135deg, #f43f5e, #fb923c) !important;
      }}
      .stApp [data-baseweb="select"] > div,
      .stApp .st-key-letter_input input {{
        background: rgba(25, 17, 28, 0.92) !important;
        color: #fff1f2 !important;
        border: 1px solid #6b3b4e !important;
        border-radius: 8px !important;
      }}
      .stApp .st-key-letter_input input:focus {{
        border-color: #fb7185 !important;
      }}
    </style>
    """,
    unsafe_allow_html=True,
)

st.html(
    f"""
    <style>
      .block-container {{
        padding: 1rem 0.75rem 1.5rem !important;
        max-width: 680px !important;
      }}
      .wm-card {{
        background: rgba(24, 16, 26, 0.84);
        backdrop-filter: blur(8px);
        border: 1px solid rgba(251, 113, 133, 0.28);
        padding: 1.15rem;
        border-radius: 16px;
        box-shadow: 0 12px 32px rgba(0,0,0,0.52);
        text-align: center;
        margin-bottom: 0.75rem;
      }}
      .wm-title {{
        margin: 0 0 0.7rem 0;
        color: #fda4af;
        text-shadow: 0 2px 10px rgba(225, 29, 72, 0.45);
        font-size: 1.85rem;
        font-weight: 700;
      }}
      .wm-scoreboard {{
        display: flex;
        justify-content: center;
        gap: 0.55rem;
        flex-wrap: wrap;
      }}
      .wm-tab {{
        background: rgba(17, 11, 19, 0.88);
        border: 1px solid #593545;
        border-radius: 8px;
        padding: 0.35rem 0.85rem;
        font-weight: bold;
        font-size: 0.88rem;
      }}
      .wm-tab.wins {{ color: #4ade80; border-color: #166534; }}
      .wm-tab.losses {{ color: #fb7185; border-color: #9f1239; }}
      .wm-tab.streak {{ color: #fb923c; border-color: #9a3412; }}
      .wm-tab.best {{ color: #fde047; border-color: #854d0e; }}
      .wm-tab.tries {{ color: #fda4af; border-color: #881337; }}
      .wm-question {{
        font-size: 0.96rem;
        color: #ffe4e6;
        background: rgba(17, 11, 19, 0.88);
        padding: 0.65rem 0.9rem;
        border-radius: 8px;
        border-left: 4px solid #fb7185;
        margin-bottom: 0.75rem;
        text-align: left;
      }}
      .wm-word-display {{
        display: flex;
        flex-wrap: wrap;
        justify-content: center;
        gap: 0.75rem 1rem;
        margin: 0.35rem 0;
      }}
      .wm-word-group {{
        display: inline-flex;
        gap: 5px;
        flex-wrap: nowrap;
      }}
      .wm-slot {{
        width: 34px;
        height: 42px;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        border-radius: 8px;
        background: rgba(17, 11, 19, 0.9);
        border-bottom: 3px solid #7f4b60;
        font-size: 1.3rem;
        font-weight: 700;
        color: #fff1f2;
      }}
      .wm-slot.revealed {{ border-bottom-color: #4ade80; }}
      .wm-slot.missed {{ border-bottom-color: #fb7185; color: #fb7185; }}
      .wm-status {{
        font-size: 1.02rem;
        font-weight: bold;
        margin-top: 0.55rem;
        min-height: 1.35rem;
      }}
      .wm-status.win {{ color: #4ade80; }}
      .wm-status.lose {{ color: #f87171; }}

      .st-key-wm_qwerty [data-testid="stHorizontalBlock"] {{
        display: flex !important;
        flex-direction: row !important;
        flex-wrap: nowrap !important;
        justify-content: center !important;
        gap: 4px !important;
        width: 100% !important;
      }}
      .st-key-wm_qwerty [data-testid="stColumn"],
      .st-key-wm_qwerty [data-testid="column"] {{
        flex: 1 1 0 !important;
        min-width: 0 !important;
        max-width: 44px !important;
        width: auto !important;
      }}
      .st-key-wm_qwerty button {{
        min-height: 2.35rem !important;
        padding: 0.15rem 0 !important;
        font-weight: 700 !important;
      }}
      .st-key-wm_qwerty button p {{
        font-size: 0.9rem !important;
        margin: 0 !important;
      }}
      .st-key-letter_input input {{
        text-align: center !important;
        font-size: 0.98rem !important;
        font-weight: 600 !important;
      }}
      .st-key-letter_input [data-testid="InputInstructions"] {{
        display: none !important;
      }}
      @media (max-width: 540px) {{
        .wm-slot {{ width: 27px; height: 35px; font-size: 1.1rem; }}
        .st-key-wm_qwerty [data-testid="stHorizontalBlock"] {{ gap: 3px !important; }}
        .st-key-wm_qwerty button {{ min-height: 2.1rem !important; }}
        .st-key-wm_qwerty button p {{ font-size: 0.8rem !important; }}
      }}
    </style>

    <div class="wm-card">
      <div class="wm-title">Word Mind</div>
      <div class="wm-scoreboard">
        <div class="wm-tab wins">Wins: {st.session_state.wins}</div>
        <div class="wm-tab losses">Losses: {st.session_state.losses}</div>
        <div class="wm-tab streak">Streak: {st.session_state.streak}</div>
        <div class="wm-tab best">Best: {st.session_state.best}</div>
        <div class="wm-tab tries">Lives: {remaining} / {MAX_LIVES}</div>
      </div>
    </div>
    """
)

# Category, Difficulty, Hint, New Word, and Sound controls
ctrl1, ctrl2, ctrl3, ctrl4, ctrl5 = st.columns([2.1, 1.5, 1.0, 1.2, 1.0])
with ctrl1:
    st.selectbox(
        "Category",
        CATEGORIES,
        index=CATEGORIES.index(st.session_state.category),
        key="cat_select",
        format_func=lambda c: "All / Random" if c == "All" else c,
        on_change=on_category_change,
        label_visibility="collapsed",
    )
with ctrl2:
    diff_labels = [d.capitalize() for d in DIFFICULTIES]
    st.selectbox(
        "Difficulty",
        diff_labels,
        index=DIFFICULTIES.index(st.session_state.difficulty),
        key="diff_select",
        on_change=on_difficulty_change,
        label_visibility="collapsed",
    )
with ctrl3:
    hints_left = max(0, MAX_HINTS - st.session_state.hints_used)
    st.button(
        f"💡 Hint ({hints_left})",
        key="hint_btn",
        disabled=st.session_state.status != "playing" or st.session_state.hints_used >= MAX_HINTS,
        on_click=reveal_hint,
        use_container_width=True,
    )
with ctrl4:
    st.button("↻ New", key="new_word_btn", on_click=start_new_round, use_container_width=True)
with ctrl5:
    st.button(
        "🔇 Off" if st.session_state.muted else "🔊 On",
        key="sound_btn",
        on_click=toggle_sound,
        use_container_width=True,
    )

stage_html = render_stage_iframe(
    st.session_state.status,
    st.session_state.wrong_count,
    remaining,
    st.session_state.target_category,
    st.session_state.target_difficulty,
    sfx_to_play,
    st.session_state.muted,
)
if hasattr(st, "iframe"):
    st.iframe(stage_html, height=190)
else:
    components.html(stage_html, height=190)

revealed_list = st.session_state.get("revealed_hint_letters", [])
extra = (
    f" (Hint letters: {', '.join(html.escape(c) for c in revealed_list)})"
    if revealed_list
    else ""
)
hint_block = f'<div class="wm-question"><strong>Question:</strong> {html.escape(st.session_state.target_hint)}{extra}</div>'

if st.session_state.status == "won":
    status_html = (
        f'<div class="wm-status win">Brilliant! You solved "{st.session_state.secret}" '
        f'with {remaining} {"life" if remaining == 1 else "lives"} left.</div>'
    )
elif st.session_state.status == "lost":
    status_html = f'<div class="wm-status lose">Out of tries! The word was {st.session_state.secret}.</div>'
else:
    status_html = '<div class="wm-status">&nbsp;</div>'

st.html(
    f"""
    <div class="wm-card">
      {hint_block}
      {render_word_slots()}
      {status_html}
    </div>
    """
)

st.text_input(
    "Keyboard Input",
    key="letter_input",
    autocomplete="off",
    placeholder="Tap here to type with mobile / PC keyboard (A–Z)",
    disabled=st.session_state.status != "playing",
    on_change=handle_text_guess,
    label_visibility="collapsed",
)

with st.container(key="wm_qwerty"):
    for row in QWERTY_ROWS:
        cols = st.columns(len(row))
        for col, ch in zip(cols, row):
            already = ch in st.session_state.guessed
            col.button(
                ch,
                key=f"key_{ch}",
                type="primary" if (already and ch in st.session_state.secret) else "secondary",
                disabled=already or st.session_state.status != "playing",
                on_click=make_guess,
                args=(ch,),
                use_container_width=True,
            )

if st.session_state.status != "playing":
    st.button("Play Again ↵", key="next_btn", type="primary", on_click=start_new_round, use_container_width=True)
elif st.session_state.guessed:
    guessed_display = [
        f"✓{c}" if c in st.session_state.secret else f"✕{c}"
        for c in st.session_state.guessed
    ]
    st.caption(f"Guessed: {'  '.join(guessed_display)}")

sfx_script = f"""
<script>
  (function () {{
    const sfxEvent = "{sfx_to_play}";
    const muted = {str(st.session_state.muted).lower()};
    const isPlaying = {str(st.session_state.status == "playing").lower()};
    try {{
      const parentWin = window.parent;
      const parentDoc = window.parent.document;

      if (!muted && sfxEvent) {{
        const AudioCtx = parentWin.AudioContext || parentWin.webkitAudioContext;
        if (AudioCtx) {{
          if (!parentWin.__wmAudioCtx) parentWin.__wmAudioCtx = new AudioCtx();
          const ctx = parentWin.__wmAudioCtx;
          if (ctx.state === "suspended") ctx.resume().catch(() => {{}});
          const tone = (freq, type, dur, peak, delay) => {{
            const now = ctx.currentTime + delay;
            const osc = ctx.createOscillator();
            const g = ctx.createGain();
            osc.type = type;
            osc.frequency.setValueAtTime(freq, now);
            g.gain.setValueAtTime(0.0001, now);
            g.gain.exponentialRampToValueAtTime(peak, now + 0.012);
            g.gain.exponentialRampToValueAtTime(0.0001, now + dur);
            osc.connect(g); g.connect(ctx.destination);
            osc.start(now); osc.stop(now + dur + 0.02);
          }};
          if (sfxEvent === "correct") {{ tone(523.25,"triangle",0.14,0.07,0); tone(659.25,"triangle",0.18,0.06,0.055); }}
          else if (sfxEvent === "wrong") {{ tone(175,"sawtooth",0.16,0.045,0); tone(130,"triangle",0.22,0.06,0.04); }}
          else if (sfxEvent === "win") {{ [523.25,659.25,783.99,1046.5].forEach((f,i)=>tone(f,"triangle",0.34,0.07,i*0.09)); }}
          else if (sfxEvent === "lose") {{ [349.23,311.13,277.18,220].forEach((f,i)=>tone(f,"triangle",0.32,0.065,i*0.13)); }}
          else if (sfxEvent === "hint") {{ tone(587.33,"sine",0.18,0.06,0); tone(880,"sine",0.24,0.05,0.07); }}
        }}
      }}

      const configureInput = () => {{
        const inp = parentDoc.querySelector(".st-key-letter_input input");
        if (inp) {{
          inp.setAttribute("inputmode", "text");
          inp.setAttribute("autocapitalize", "characters");
          inp.setAttribute("autocomplete", "off");
          inp.setAttribute("autocorrect", "off");
          inp.setAttribute("spellcheck", "false");
          inp.setAttribute("enterkeyhint", "go");
        }}
        return inp;
      }};
      const currentInp = configureInput();
      if (!isPlaying) {{
        parentWin.__wmKeepInputFocus = false;
      }} else if (parentWin.__wmKeepInputFocus && currentInp && !currentInp.disabled) {{
        if (parentDoc.activeElement !== currentInp) {{
          currentInp.focus({{ preventScroll: true }});
        }}
      }}

      if (parentWin.__wmKeyCleanup) {{
        parentWin.__wmKeyCleanup();
      }}

      const clearInput = (inp) => {{
        const setter = Object.getOwnPropertyDescriptor(
          parentWin.HTMLInputElement.prototype,
          "value"
        )?.set;
        if (setter) setter.call(inp, "");
        else inp.value = "";
      }};

      const clickLetter = (letter) => {{
        const btn = parentDoc.querySelector(`.st-key-key_${{letter}} button`);
        if (btn && !btn.disabled) {{ btn.click(); return true; }}
        return false;
      }};

      const submitFromInput = (inp) => {{
        const lettersOnly = (inp.value || "").replace(/[^a-zA-Z]/g, "");
        if (!lettersOnly) {{
          if (inp.value) clearInput(inp);
          return;
        }}
        const letter = lettersOnly.slice(-1).toUpperCase();
        parentWin.__wmKeepInputFocus = true;
        clearInput(inp);
        clickLetter(letter);
        if (!inp.disabled) {{
          setTimeout(() => inp.focus({{ preventScroll: true }}), 10);
        }}
      }};

      const onFocusIn = (e) => {{
        configureInput();
        if (e.target && e.target.closest && e.target.closest(".st-key-letter_input")) {{
          parentWin.__wmKeepInputFocus = true;
        }}
      }};

      const onPointerDown = (e) => {{
        if (e.target && e.target.closest && e.target.closest(".wm-word-display")) {{
          const inp = configureInput();
          if (inp && !inp.disabled) {{
            parentWin.__wmKeepInputFocus = true;
            setTimeout(() => inp.focus({{ preventScroll: true }}), 0);
          }}
          return;
        }}
        if (e.target && e.target.closest && !e.target.closest(".st-key-letter_input")) {{
          parentWin.__wmKeepInputFocus = false;
        }}
      }};

      const onInput = (e) => {{
        const inp = e.target;
        if (!inp || !inp.closest || !inp.closest(".st-key-letter_input")) return;
        if (e.isComposing) return;
        submitFromInput(inp);
      }};

      const onCompositionEnd = (e) => {{
        const inp = e.target;
        if (!inp || !inp.closest || !inp.closest(".st-key-letter_input")) return;
        submitFromInput(inp);
      }};

      const onKeyDown = (e) => {{
        if (e.ctrlKey || e.altKey || e.metaKey) return;
        const active = parentDoc.activeElement;
        const inLetterInput = active && active.closest && active.closest(".st-key-letter_input");

        if (e.key === "Enter") {{
          const nextBtn = parentDoc.querySelector(".st-key-next_btn button");
          if (nextBtn && !nextBtn.disabled) {{
            e.preventDefault();
            nextBtn.click();
          }}
          return;
        }}
        if (inLetterInput) return;
        if (
          active &&
          !(active.closest && active.closest('[data-baseweb="select"]')) &&
          (active.tagName === "INPUT" || active.tagName === "TEXTAREA")
        ) return;
        if (/^[a-zA-Z]$/.test(e.key)) {{
          if (clickLetter(e.key.toUpperCase())) e.preventDefault();
        }}
      }};

      parentDoc.addEventListener("focusin", onFocusIn);
      parentDoc.addEventListener("pointerdown", onPointerDown);
      parentDoc.addEventListener("input", onInput);
      parentDoc.addEventListener("compositionend", onCompositionEnd);
      parentDoc.addEventListener("keydown", onKeyDown);

      parentWin.__wmKeyCleanup = () => {{
        parentDoc.removeEventListener("focusin", onFocusIn);
        parentDoc.removeEventListener("pointerdown", onPointerDown);
        parentDoc.removeEventListener("input", onInput);
        parentDoc.removeEventListener("compositionend", onCompositionEnd);
        parentDoc.removeEventListener("keydown", onKeyDown);
      }};
    }} catch (err) {{}}
  }})();
</script>
"""

if hasattr(st, "iframe"):
    st.iframe(sfx_script, height=1)
else:
    components.html(sfx_script, height=0)
