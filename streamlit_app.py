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

st.set_page_config(page_title="WordMind Game", page_icon="🛡️", layout="centered")
ml_model = WordMindML(VOCAB)


@st.cache_data
def load_poster_data_uri():
    """Load static/poster.jpg as a base64 data URI for the 5s intro splash."""
    poster_path = os.path.join(_APP_DIR, "static", "poster.jpg")
    if not os.path.exists(poster_path):
        return ""
    with open(poster_path, "rb") as f:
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
    """Render tactical phosphor-green/red operator bio-monitor SVG."""
    if status == "won":
        return """
        <svg width="160" height="114" viewBox="0 0 200 130">
          <circle cx="100" cy="40" r="18" fill="#5efc8d" stroke="#22c55e" stroke-width="2"/>
          <circle cx="94" cy="36" r="2.5" fill="#09110d"/>
          <path d="M103 36 Q106 33 109 36" stroke="#09110d" stroke-width="2" fill="none" stroke-linecap="round"/>
          <circle cx="100" cy="47" r="3" fill="#ff3b3b"/>
          <line x1="100" y1="58" x2="100" y2="95" stroke="#4ade80" stroke-width="5" stroke-linecap="round"/>
          <line x1="100" y1="70" x2="120" y2="55" stroke="#4ade80" stroke-width="4" stroke-linecap="round"/>
          <line x1="100" y1="70" x2="80" y2="84" stroke="#4ade80" stroke-width="4" stroke-linecap="round"/>
          <line x1="100" y1="95" x2="86" y2="120" stroke="#4ade80" stroke-width="4" stroke-linecap="round"/>
          <line x1="100" y1="95" x2="114" y2="120" stroke="#4ade80" stroke-width="4" stroke-linecap="round"/>
          <g class="kiss-toward-1"><text x="100" y="54" text-anchor="middle" font-size="16">💋</text></g>
          <g class="kiss-toward-2"><text x="100" y="54" text-anchor="middle" font-size="14">❤️</text></g>
          <g class="kiss-toward-3"><text x="100" y="54" text-anchor="middle" font-size="13">😘</text></g>
        </svg>
        """

    remaining = MAX_LIVES - wrong_count
    fig_stroke = "#ff4d4d" if status == "lost" else "#4ade80"
    face = ""
    if wrong_count >= 1:
        if status == "lost":
            face = (
                '<text x="100" y="45" text-anchor="middle" fill="#ff4d4d" font-size="8.5" font-weight="bold">X X</text>'
                '<path d="M94 51 Q100 47 106 51" stroke="#ff4d4d" stroke-width="1.8" fill="none"/>'
            )
        elif remaining <= 1:
            face = (
                '<circle cx="96" cy="41" r="1.5" fill="#e2ebe7"/>'
                '<circle cx="104" cy="41" r="1.5" fill="#e2ebe7"/>'
                '<path d="M113 38c2 2.5 2 4 0 5c-2-1-2-2.5 0-5z" fill="#38bdf8"/>'
                '<path d="M95 50 Q100 47 105 50" stroke="#facc15" stroke-width="1.8" fill="none"/>'
            )
        else:
            face = (
                '<circle cx="96" cy="41" r="1.5" fill="#e2ebe7"/>'
                '<circle cx="104" cy="41" r="1.5" fill="#e2ebe7"/>'
                '<line x1="95" y1="49" x2="105" y2="49" stroke="#e2ebe7" stroke-width="1.8" stroke-linecap="round"/>'
            )

    head = f'<circle cx="100" cy="43" r="12" stroke="{fig_stroke}" stroke-width="3" fill="#09110d"/>' if wrong_count >= 1 else ""
    torso = f'<line x1="100" y1="55" x2="100" y2="87" stroke="{fig_stroke}" stroke-width="3" stroke-linecap="round"/>' if wrong_count >= 2 else ""
    l_arm = f'<line x1="100" y1="63" x2="82" y2="77" stroke="{fig_stroke}" stroke-width="3" stroke-linecap="round"/>' if wrong_count >= 3 else ""
    r_arm = f'<line x1="100" y1="63" x2="118" y2="77" stroke="{fig_stroke}" stroke-width="3" stroke-linecap="round"/>' if wrong_count >= 4 else ""
    l_leg = f'<line x1="100" y1="87" x2="85" y2="109" stroke="{fig_stroke}" stroke-width="3" stroke-linecap="round"/>' if wrong_count >= 5 else ""
    r_leg = f'<line x1="100" y1="87" x2="115" y2="109" stroke="{fig_stroke}" stroke-width="3" stroke-linecap="round"/>' if wrong_count >= 6 else ""

    return f"""
    <svg width="160" height="114" viewBox="0 0 200 130">
      <line x1="25" y1="120" x2="95" y2="120" stroke="#4b635c" stroke-width="3.5" stroke-linecap="round"/>
      <line x1="46" y1="120" x2="46" y2="14" stroke="#4b635c" stroke-width="3.5" stroke-linecap="round"/>
      <line x1="46" y1="14" x2="100" y2="14" stroke="#4b635c" stroke-width="3.5" stroke-linecap="round"/>
      <g class="{'sway' if status == 'lost' else ''}">
        <line x1="100" y1="14" x2="100" y2="31" stroke="#facc15" stroke-width="2.5"/>
        {head}{face}{torso}{l_arm}{r_arm}{l_leg}{r_leg}
      </g>
    </svg>
    """


def render_stage_iframe(status, wrong_count, remaining, category, difficulty):
    """Render tactical Threat Level meter + Operator Bio-Monitor SVG + confetti."""
    bars_html = []
    for i in range(MAX_LIVES):
        cls = "hazard-seg"
        if status == "won":
            cls += " cleared"
        elif i < wrong_count:
            cls += " active"
        bars_html.append(f'<span class="{cls}"></span>')

    if status == "won":
        defcon_text = "NEUTRALIZED"
        defcon_cls = "defcon-text safe"
    elif status == "lost":
        defcon_text = "DETONATED"
        defcon_cls = "defcon-text"
    else:
        lvl = max(1, MAX_LIVES - wrong_count)
        defcon_text = f"DEFCON {lvl}"
        defcon_cls = "defcon-text safe" if lvl >= 5 else "defcon-text"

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
          font-family: 'Consolas', 'Cascadia Mono', 'Courier New', monospace;
          color: #e2ebe7;
        }}
        .threat-stage-grid {{
          display: grid;
          grid-template-columns: 1fr 180px;
          gap: 10px;
          height: 158px;
          box-sizing: border-box;
          position: relative;
        }}
        #confetti {{
          position: absolute;
          inset: 0;
          width: 100%;
          height: 100%;
          pointer-events: none;
          z-index: 5;
        }}
        .hud-box {{
          position: relative;
          background: rgba(8, 13, 12, 0.85);
          border: 1px solid #243330;
          padding: 8px 12px;
          display: flex;
          flex-direction: column;
          align-items: center;
          justify-content: center;
        }}
        .corner-tl, .corner-tr, .corner-bl, .corner-br {{
          position: absolute;
          width: 10px;
          height: 10px;
          border: 1.5px solid #6b7f78;
          pointer-events: none;
        }}
        .corner-tl {{ top: 0; left: 0; border-right: 0; border-bottom: 0; }}
        .corner-tr {{ top: 0; right: 0; border-left: 0; border-bottom: 0; }}
        .corner-bl {{ bottom: 0; left: 0; border-right: 0; border-top: 0; }}
        .corner-br {{ bottom: 0; right: 0; border-left: 0; border-top: 0; }}

        .threat-header {{
          font-size: 13px;
          font-weight: 800;
          letter-spacing: 0.08em;
        }}
        .defcon-text {{ color: #ff3b3b; text-shadow: 0 0 8px rgba(255, 59, 59, 0.55); }}
        .defcon-text.safe {{ color: #5efc8d; text-shadow: 0 0 8px rgba(74, 222, 128, 0.5); }}
        .threat-sub {{
          font-size: 11px;
          color: #8fa39b;
          margin: 3px 0 9px;
          font-family: 'Segoe UI', sans-serif;
        }}
        .hazard-bars {{
          display: flex;
          gap: 7px;
          width: 100%;
          max-width: 280px;
        }}
        .hazard-seg {{
          flex: 1;
          height: 10px;
          border-radius: 999px;
          background: #334144;
          border: 1px solid #475559;
        }}
        .hazard-seg.active {{
          background: linear-gradient(90deg, #ff2a2a, #ff5f5f);
          border-color: #ff8080;
          box-shadow: 0 0 11px rgba(255, 42, 42, 0.85);
        }}
        .hazard-seg.cleared {{
          background: linear-gradient(90deg, #22c55e, #4ade80);
          border-color: #86efac;
          box-shadow: 0 0 10px rgba(74, 222, 128, 0.65);
        }}
        .strikes-readout {{
          margin-top: 8px;
          font-size: 12px;
          font-weight: 700;
          letter-spacing: 0.08em;
          color: #cbd5d1;
        }}
        .badges {{
          display: flex;
          gap: 6px;
          margin-top: 6px;
        }}
        .badge {{
          background: #131c1a;
          color: #4ade80;
          border: 1px solid #2d423c;
          border-radius: 3px;
          padding: 2px 7px;
          font-size: 10px;
          font-weight: 700;
          text-transform: uppercase;
        }}
        .bio-label {{
          font-size: 10px;
          letter-spacing: 0.09em;
          color: #8fa39b;
          margin-bottom: 2px;
        }}
        @media (max-width: 480px) {{
          .threat-stage-grid {{ grid-template-columns: 1fr 145px; gap: 6px; }}
        }}
        @keyframes kissTowardsScreen {{
          0% {{ transform: translate(0px, 0px) scale(0.35); opacity: 0; }}
          20% {{ opacity: 1; }}
          80% {{ opacity: 1; }}
          100% {{ transform: translate(0px, 14px) scale(2.9); opacity: 0; }}
        }}
        .kiss-toward-1 {{ animation: kissTowardsScreen 1.6s ease-in infinite; transform-box: fill-box; transform-origin: center; }}
        .kiss-toward-2 {{ animation: kissTowardsScreen 1.6s ease-in 0.5s infinite; transform-box: fill-box; transform-origin: center; }}
        .kiss-toward-3 {{ animation: kissTowardsScreen 1.6s ease-in 1.0s infinite; transform-box: fill-box; transform-origin: center; }}
        @keyframes swing {{
          0%, 100% {{ transform: rotate(-4deg); }}
          50% {{ transform: rotate(4deg); }}
        }}
        .sway {{ transform-box: view-box; transform-origin: 100px 14px; animation: swing 2s ease-in-out infinite; }}
      </style>
    </head>
    <body>
      <div class="threat-stage-grid">
        <canvas id="confetti"></canvas>
        <div class="hud-box">
          <span class="corner-tl"></span><span class="corner-tr"></span>
          <span class="corner-bl"></span><span class="corner-br"></span>
          <div class="threat-header">THREAT LEVEL: <span class="{defcon_cls}">{defcon_text}</span></div>
          <div class="threat-sub">Detonation Hazard Stage</div>
          <div class="hazard-bars">{''.join(bars_html)}</div>
          <div class="strikes-readout">[{wrong_count}/{MAX_LIVES} STRIKES]</div>
          <div class="badges">
            <span class="badge">{safe_cat}</span>
            <span class="badge">{safe_diff}</span>
          </div>
        </div>
        <div class="hud-box">
          <span class="corner-tl"></span><span class="corner-tr"></span>
          <span class="corner-bl"></span><span class="corner-br"></span>
          <div class="bio-label">OPERATOR FEED</div>
          {svg_markup}
        </div>
      </div>
      <script>
        function launchConfetti() {{
          const canvas = document.getElementById('confetti');
          const ctx = canvas.getContext('2d');
          canvas.width = canvas.offsetWidth;
          canvas.height = canvas.offsetHeight;
          const colors = ['#4ade80', '#5efc8d', '#38bdf8', '#facc15', '#e2ebe7'];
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
    """Render glowing green / dashed tactical cipher slots."""
    guessed_set = set(st.session_state.guessed)
    is_lost = st.session_state.status == "lost"
    groups = []
    for word in st.session_state.secret.split(" "):
        slots = []
        for ch in word:
            if not ch.isalpha():
                slots.append(f'<div class="wm-slot punctuation">{html.escape(ch)}</div>')
            elif ch in guessed_set:
                slots.append(f'<div class="wm-slot revealed">{html.escape(ch)}</div>')
            elif is_lost:
                slots.append(f'<div class="wm-slot missed">{html.escape(ch)}</div>')
            else:
                slots.append('<div class="wm-slot"></div>')
        groups.append(f'<div class="wm-word-group">{"".join(slots)}</div>')
    return f'<div class="wm-word-display">{"".join(groups)}</div>'


init_state()

if not st.session_state.get("intro_played", False):
    st.session_state.intro_played = True
    poster_uri = load_poster_data_uri()
    if poster_uri:
        st.html(
            f"""
            <style>
              .wm-poster-splash {{
                position: fixed;
                inset: 0;
                z-index: 999999;
                background: #050807;
                display: flex;
                align-items: center;
                justify-content: center;
                overflow: hidden;
                animation: wmSplashFade 5.4s ease forwards;
              }}
              .wm-splash-bg {{
                position: absolute;
                inset: -8%;
                background: url("{poster_uri}") center center / cover no-repeat;
                filter: blur(26px) brightness(0.32) saturate(1.25);
                transform: scale(1.1);
              }}
              .wm-splash-frame {{
                position: relative;
                width: min(94vw, 94vh);
                aspect-ratio: 1 / 1;
                max-height: 92vh;
                border-radius: 14px;
                overflow: hidden;
                border: 1.5px solid rgba(250, 204, 21, 0.42);
                box-shadow: 0 28px 80px rgba(0,0,0,0.9);
                background: #090d0c;
              }}
              .wm-splash-img {{
                width: 100%;
                height: 100%;
                object-fit: cover;
                display: block;
                transform-origin: 50% 42%;
                animation: wmPosterDrift 5s ease-out forwards;
              }}
              .wm-splash-sweep {{
                position: absolute;
                inset: 0;
                background: linear-gradient(112deg, transparent 25%, rgba(255,232,160,0.18) 48%, rgba(255,255,255,0.22) 50%, transparent 72%);
                transform: translateX(-120%);
                animation: wmSweep 2.4s ease-in-out 0.4s forwards;
                pointer-events: none;
              }}
              .wm-splash-hud {{
                position: absolute;
                left: 0; right: 0; bottom: 0;
                padding: 16px 18px 14px;
                background: linear-gradient(180deg, transparent 0%, rgba(5,9,8,0.92) 55%, rgba(5,9,8,0.98) 100%);
              }}
              .wm-splash-label {{
                font-family: 'Consolas', monospace;
                font-size: 12px;
                font-weight: 700;
                letter-spacing: 0.1em;
                color: #facc15;
                margin-bottom: 6px;
              }}
              .wm-splash-track {{
                width: 100%;
                height: 5px;
                border-radius: 999px;
                background: rgba(255,255,255,0.15);
                overflow: hidden;
              }}
              .wm-splash-bar {{
                height: 100%;
                width: 0%;
                background: linear-gradient(90deg, #facc15, #4ade80);
                animation: wmBar5s 5s linear forwards;
              }}
              @keyframes wmPosterDrift {{
                0% {{ transform: scale(1) translate3d(0,0,0); }}
                50% {{ transform: scale(1.045) translate3d(-0.6%, -0.8%, 0); }}
                100% {{ transform: scale(1.085) translate3d(0.4%, -1.4%, 0); }}
              }}
              @keyframes wmSweep {{
                0% {{ transform: translateX(-120%); }}
                100% {{ transform: translateX(130%); }}
              }}
              @keyframes wmBar5s {{
                0% {{ width: 0%; }}
                100% {{ width: 100%; }}
              }}
              @keyframes wmSplashFade {{
                0%, 91% {{ opacity: 1; visibility: visible; }}
                100% {{ opacity: 0; visibility: hidden; pointer-events: none; }}
              }}
            </style>
            <div class="wm-poster-splash">
              <div class="wm-splash-bg"></div>
              <div class="wm-splash-frame">
                <img src="{poster_uri}" alt="WordMind Poster" class="wm-splash-img" />
                <div class="wm-splash-sweep"></div>
                <div class="wm-splash-hud">
                  <div class="wm-splash-label">● DEPLOYING WORDMIND CONSOLE...</div>
                  <div class="wm-splash-track"><div class="wm-splash-bar"></div></div>
                </div>
              </div>
            </div>
            """
        )

remaining = MAX_LIVES - st.session_state.wrong_count
sfx_to_play = st.session_state.get("pending_sfx", "")
st.session_state.pending_sfx = ""
wrong_letters = [c for c in st.session_state.guessed if c not in st.session_state.secret]
wrong_key_css = "\n".join(
    f"""
      .stApp .st-key-key_{ch} button {{
        background: linear-gradient(180deg, #351618 0%, #1c0c0d 100%) !important;
        border: 1.5px solid #c53030 !important;
        color: #ff6b6b !important;
        box-shadow: 0 0 9px rgba(255, 59, 59, 0.35) !important;
        opacity: 0.88 !important;
      }}
      .stApp .st-key-key_{ch} button::after {{
        content: " ✕";
        font-size: 0.7em;
        color: #ff4d4d;
      }}
    """
    for ch in wrong_letters
)

st.markdown(
    f"""
    <style>
      .stApp {{
        background:
          radial-gradient(circle at 14% 28%, rgba(34, 66, 56, 0.32) 0%, transparent 38%),
          radial-gradient(circle at 86% 42%, rgba(28, 58, 54, 0.28) 0%, transparent 42%),
          radial-gradient(ellipse at 50% 50%, rgba(16, 28, 26, 0.65) 0%, rgba(5, 8, 8, 0.96) 80%),
          repeating-linear-gradient(0deg, rgba(74, 222, 128, 0.025) 0px, rgba(74, 222, 128, 0.025) 1px, transparent 1px, transparent 36px),
          repeating-linear-gradient(90deg, rgba(74, 222, 128, 0.02) 0px, rgba(74, 222, 128, 0.02) 1px, transparent 1px, transparent 36px),
          #090e0d !important;
        color: #e2ebe7;
        font-family: 'Consolas', 'Cascadia Mono', 'Courier New', monospace;
      }}
      [data-testid="stHeader"] {{
        background: transparent !important;
      }}
      .stApp [data-testid="stButton"] button[kind="secondary"] {{
        background: linear-gradient(180deg, #323b3e 0%, #1d2426 100%) !important;
        color: #e6ecea !important;
        border: 1px solid #485457 !important;
        border-radius: 6px !important;
        font-family: 'Consolas', 'Courier New', monospace !important;
        box-shadow: 0 3px 0 #0d1213, inset 0 1px 0 rgba(255,255,255,0.12) !important;
        transition: all 0.14s ease !important;
      }}
      .stApp [data-testid="stButton"] button[kind="secondary"]:hover:not(:disabled) {{
        border-color: #4ade80 !important;
        color: #ffffff !important;
      }}
      .stApp [data-testid="stButton"] button[kind="primary"] {{
        background: linear-gradient(180deg, #1b432b 0%, #0f2919 100%) !important;
        color: #5efc8d !important;
        border: 1.5px solid #5efc8d !important;
        border-radius: 6px !important;
        font-family: 'Consolas', 'Courier New', monospace !important;
        box-shadow: 0 0 12px rgba(94, 252, 141, 0.55) !important;
      }}
      .stApp [data-baseweb="select"] > div,
      .stApp .st-key-letter_input input {{
        background: rgba(9, 15, 14, 0.92) !important;
        color: #5efc8d !important;
        border: 1px solid #354743 !important;
        border-radius: 6px !important;
        font-family: 'Consolas', 'Courier New', monospace !important;
      }}
      .stApp .st-key-letter_input input:focus {{
        border-color: #5efc8d !important;
      }}
      {wrong_key_css}
    </style>
    """,
    unsafe_allow_html=True,
)

st.html(
    f"""
    <style>
      .block-container {{
        padding: 1rem 0.9rem 1.5rem !important;
        max-width: 740px !important;
        background: radial-gradient(ellipse at 50% 35%, #121c1a 0%, #090e0d 100%);
        border: 4px solid #222a2c;
        border-radius: 16px;
        box-shadow: 0 24px 60px rgba(0,0,0,0.85), inset 0 0 32px rgba(0,0,0,0.75);
      }}
      .wm-hud-top {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 0.75rem;
        flex-wrap: wrap;
        margin-bottom: 0.65rem;
      }}
      .wm-telemetry {{
        background: rgba(8, 13, 12, 0.7);
        border: 1px solid #263632;
        padding: 0.45rem 0.7rem;
        font-size: 0.68rem;
        color: #8fa39b;
        line-height: 1.4;
        letter-spacing: 0.04em;
      }}
      .wm-telemetry b {{ color: #5efc8d; }}
      .wm-title-wrap {{ text-align: right; flex: 1; }}
      .wm-title {{
        margin: 0;
        color: #eef4f1;
        font-size: 1.35rem;
        font-weight: 800;
        letter-spacing: 0.09em;
      }}
      .wm-sub {{
        color: #4ade80;
        font-size: 0.66rem;
        letter-spacing: 0.13em;
      }}
      .wm-scoreboard {{
        display: flex;
        justify-content: center;
        gap: 0.45rem;
        flex-wrap: wrap;
        margin-bottom: 0.4rem;
      }}
      .wm-tab {{
        background: rgba(12, 18, 17, 0.9);
        border: 1px solid #2b3936;
        border-radius: 5px;
        padding: 0.25rem 0.65rem;
        font-weight: 700;
        font-size: 0.74rem;
        letter-spacing: 0.05em;
      }}
      .wm-tab.wins {{ color: #4ade80; border-color: rgba(74, 222, 128, 0.35); }}
      .wm-tab.losses {{ color: #f87171; border-color: rgba(248, 113, 113, 0.35); }}
      .wm-tab.streak {{ color: #fb923c; border-color: rgba(251, 146, 60, 0.35); }}
      .wm-tab.best {{ color: #facc15; border-color: rgba(250, 204, 21, 0.35); }}
      .wm-tab.tries {{ color: #38bdf8; border-color: rgba(56, 189, 248, 0.35); }}
      .wm-card {{
        background: rgba(8, 13, 12, 0.78);
        border: 1px solid #273733;
        padding: 0.85rem 1rem;
        border-radius: 8px;
        text-align: center;
        margin-bottom: 0.45rem;
      }}
      .wm-question {{
        font-family: 'Segoe UI', sans-serif;
        font-size: 0.94rem;
        color: #e9f5ef;
        background: rgba(16, 26, 24, 0.85);
        padding: 0.5rem 0.75rem;
        border-radius: 4px;
        border-left: 3px solid #4ade80;
        margin-bottom: 0.7rem;
        text-align: left;
      }}
      .wm-question strong {{
        font-family: 'Consolas', monospace;
        color: #cbd5d1;
        letter-spacing: 0.06em;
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
        gap: 7px;
        flex-wrap: nowrap;
      }}
      .wm-slot {{
        position: relative;
        width: 40px;
        height: 48px;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        border-radius: 4px;
        background: rgba(13, 20, 19, 0.85);
        border: 1.5px dashed #475854;
        font-size: 1.4rem;
        font-weight: 800;
        color: #ffffff;
      }}
      .wm-slot:not(.revealed):not(.missed)::after {{
        content: '';
        position: absolute;
        bottom: 8px;
        width: 16px;
        height: 3px;
        border-radius: 2px;
        background: #4b5d59;
      }}
      .wm-slot.punctuation {{ border: none; background: transparent; width: 16px; color: #5efc8d; }}
      .wm-slot.punctuation::after {{ display: none; }}
      .wm-slot.revealed {{
        border: 1.5px solid #5efc8d;
        background: radial-gradient(circle, rgba(74, 222, 128, 0.22) 0%, rgba(16, 36, 25, 0.88) 100%);
        color: #f0fdf4;
        box-shadow: 0 0 12px rgba(74, 222, 128, 0.45);
      }}
      .wm-slot.missed {{
        border: 1.5px solid #ff3b3b;
        background: rgba(45, 13, 15, 0.78);
        color: #fca5a5;
      }}
      .wm-status {{
        font-size: 0.94rem;
        font-weight: 800;
        margin-top: 0.5rem;
        min-height: 1.3rem;
        letter-spacing: 0.04em;
      }}
      .wm-status.win {{ color: #5efc8d; }}
      .wm-status.lose {{ color: #ff6b6b; }}
      .wm-keypad-label {{
        text-align: center;
        font-size: 0.76rem;
        font-weight: 800;
        letter-spacing: 0.1em;
        color: #cbd5d1;
        margin: 0.25rem 0 0.1rem;
      }}

      .st-key-wm_qwerty [data-testid="stHorizontalBlock"] {{
        display: flex !important;
        flex-direction: row !important;
        flex-wrap: nowrap !important;
        justify-content: center !important;
        gap: 5px !important;
        width: 100% !important;
      }}
      .st-key-wm_qwerty [data-testid="stColumn"],
      .st-key-wm_qwerty [data-testid="column"] {{
        flex: 1 1 0 !important;
        min-width: 0 !important;
        max-width: 46px !important;
        width: auto !important;
      }}
      .st-key-wm_qwerty button {{
        min-height: 2.5rem !important;
        padding: 0.15rem 0 !important;
        font-weight: 700 !important;
      }}
      .st-key-wm_qwerty button p {{
        font-size: 0.92rem !important;
        margin: 0 !important;
      }}
      .st-key-letter_input input {{
        text-align: center !important;
        font-size: 0.88rem !important;
        font-weight: 600 !important;
      }}
      .st-key-letter_input [data-testid="InputInstructions"] {{
        display: none !important;
      }}
      @media (max-width: 540px) {{
        .wm-title-wrap {{ text-align: left; }}
        .wm-slot {{ width: 29px; height: 37px; font-size: 1.15rem; }}
        .st-key-wm_qwerty [data-testid="stHorizontalBlock"] {{ gap: 3px !important; }}
        .st-key-wm_qwerty button {{ min-height: 2.15rem !important; }}
        .st-key-wm_qwerty button p {{ font-size: 0.8rem !important; }}
      }}
    </style>

    <div class="wm-hud-top">
      <div class="wm-telemetry">
        <div>OBJ: DECRYPT_CIPHER // HVT-01</div>
        <div>● <b>COMMS ENCRYPTED</b></div>
        <div>GRID: 26.85°N 75.82°E</div>
      </div>
      <div class="wm-title-wrap">
        <div class="wm-title">WORDMIND GAME</div>
        <div class="wm-sub">TACTICAL DECRYPTION CONSOLE</div>
      </div>
    </div>
    <div class="wm-scoreboard">
      <div class="wm-tab wins">DEFUSED: {st.session_state.wins}</div>
      <div class="wm-tab losses">BREACHED: {st.session_state.losses}</div>
      <div class="wm-tab streak">STREAK: {st.session_state.streak}</div>
      <div class="wm-tab best">BEST: {st.session_state.best}</div>
      <div class="wm-tab tries">LIVES: {remaining}/{MAX_LIVES}</div>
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
        f"💡 HINT ({hints_left})",
        key="hint_btn",
        disabled=st.session_state.status != "playing" or st.session_state.hints_used >= MAX_HINTS,
        on_click=reveal_hint,
        use_container_width=True,
    )
with ctrl4:
    st.button("↻ NEW", key="new_word_btn", on_click=start_new_round, use_container_width=True)
with ctrl5:
    st.button(
        "🔇 OFF" if st.session_state.muted else "🔊 ON",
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
)
if hasattr(st, "iframe"):
    st.iframe(stage_html, height=166)
else:
    components.html(stage_html, height=166)

revealed_list = st.session_state.get("revealed_hint_letters", [])
extra = (
    f" [DECRYPTED HINTS: {', '.join(html.escape(c) for c in revealed_list)}]"
    if revealed_list
    else ""
)
hint_block = f'<div class="wm-question"><strong>CLASSIFIED INTEL:</strong> {html.escape(st.session_state.target_hint)}{extra}</div>'

if st.session_state.status == "won":
    status_html = (
        f'<div class="wm-status win">CIPHER DEFUSED: "{st.session_state.secret}" '
        f'({remaining} {"LIFE" if remaining == 1 else "LIVES"} REMAINING)</div>'
    )
elif st.session_state.status == "lost":
    status_html = f'<div class="wm-status lose">DETONATION TRIGGERED — CIPHER WAS "{st.session_state.secret}".</div>'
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
    placeholder="> TAP TO TYPE ON MOBILE / PC KEYBOARD (A–Z)",
    disabled=st.session_state.status != "playing",
    on_change=handle_text_guess,
    label_visibility="collapsed",
)

st.html('<div class="wm-keypad-label">TACTICAL FIELD KEYPAD:</div>')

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
    st.button("NEXT MISSION [ENTER] ↵", key="next_btn", type="primary", on_click=start_new_round, use_container_width=True)

footer_status = (
    ("DEFUSED", "#5efc8d")
    if st.session_state.status == "won"
    else ("BREACHED", "#ff3b3b")
    if st.session_state.status == "lost"
    else ("CRITICAL", "#ff3b3b")
    if remaining <= 2
    else ("ALERT", "#facc15")
    if st.session_state.wrong_count > 0
    else ("SECURE", "#5efc8d")
)
st.html(
    f"""
    <div style="display:flex;justify-content:space-between;font-size:0.72rem;font-weight:700;letter-spacing:0.08em;color:#cbd5d1;padding-top:6px;">
      <div>[STATUS: <span style="color:{footer_status[1]};">{footer_status[0]}</span>]</div>
      <div>[SQUAD: WARCOM-1]</div>
    </div>
    """
)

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
