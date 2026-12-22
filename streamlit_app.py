import html
import string
import streamlit as st

from wordmind_core import VOCAB, WordMindML, pick_question

MAX_TRIES = 5

st.set_page_config(page_title="Word Mind", page_icon="🧠", layout="centered")

ml_model = WordMindML(VOCAB)


def init_state():
    """Initialize Streamlit session state for the game."""
    if "secret" not in st.session_state:
        item = pick_question()
        st.session_state.secret = item["word"].upper()
        st.session_state.question = item["question"]
        st.session_state.guessed = []
        st.session_state.tries = MAX_TRIES
        st.session_state.wins = 0
        st.session_state.losses = 0
        st.session_state.game_over = False
        st.session_state.result = ""


def start_new_game():
    """Start a fresh round, excluding the previous secret word."""
    item = pick_question(st.session_state.get("secret", ""))
    st.session_state.secret = item["word"].upper()
    st.session_state.question = item["question"]
    st.session_state.guessed = []
    st.session_state.tries = MAX_TRIES
    st.session_state.game_over = False
    st.session_state.result = ""


def get_pattern():
    """Return the masked word pattern from the current guessed letters."""
    guessed_set = set(st.session_state.guessed)
    return "".join(ch if ch in guessed_set else "_" for ch in st.session_state.secret)


def make_guess(letter):
    """Handle a single letter guess and update win/loss state once."""
    if st.session_state.game_over or not st.session_state.secret:
        return
    letter = letter.upper()
    if letter in st.session_state.guessed:
        return

    st.session_state.guessed.append(letter)
    if letter not in st.session_state.secret:
        st.session_state.tries = max(0, st.session_state.tries - 1)

    pattern = get_pattern()
    if "_" not in pattern:
        st.session_state.game_over = True
        st.session_state.result = "win"
        st.session_state.wins += 1
    elif st.session_state.tries <= 0:
        st.session_state.game_over = True
        st.session_state.result = "lose"
        st.session_state.losses += 1


def build_stage_svg(state, tries):
    """Render the hangman SVG matching the current game state."""
    if state == "win":
        return """
        <svg width="240" height="150" viewBox="0 0 240 150">
          <circle cx="95" cy="48" r="22" fill="#fde047" stroke="#facc15" stroke-width="2"/>
          <circle cx="88" cy="44" r="3" fill="#0f172a"/>
          <path d="M98 44 Q102 40 106 44" stroke="#0f172a" stroke-width="2.5" fill="none" stroke-linecap="round"/>
          <circle cx="101" cy="56" r="3.5" fill="#f43f5e"/>
          <line x1="95" y1="70" x2="95" y2="115" stroke="#38bdf8" stroke-width="6" stroke-linecap="round"/>
          <line x1="95" y1="85" x2="118" y2="66" stroke="#38bdf8" stroke-width="5" stroke-linecap="round"/>
          <line x1="95" y1="85" x2="72" y2="100" stroke="#38bdf8" stroke-width="5" stroke-linecap="round"/>
          <line x1="95" y1="115" x2="78" y2="142" stroke="#38bdf8" stroke-width="5" stroke-linecap="round"/>
          <line x1="95" y1="115" x2="112" y2="142" stroke="#38bdf8" stroke-width="5" stroke-linecap="round"/>
          <text x="122" y="64" font-size="22" class="kiss-heart">💋</text>
          <text x="135" y="75" font-size="18" class="kiss-heart-2">❤️</text>
        </svg>
        """

    wrong = MAX_TRIES - tries
    head = '<circle cx="120" cy="52" r="14" stroke="#f8fafc" stroke-width="3.5" fill="none"/>' if wrong >= 1 else ""
    body = '<line x1="120" y1="66" x2="120" y2="104" stroke="#f8fafc" stroke-width="3.5" stroke-linecap="round"/>' if wrong >= 2 else ""
    left_arm = '<line x1="120" y1="76" x2="98" y2="92" stroke="#f8fafc" stroke-width="3.5" stroke-linecap="round"/>' if wrong >= 3 else ""
    right_arm = '<line x1="120" y1="76" x2="142" y2="92" stroke="#f8fafc" stroke-width="3.5" stroke-linecap="round"/>' if wrong >= 4 else ""
    legs_and_face = (
        '<line x1="120" y1="104" x2="102" y2="128" stroke="#f8fafc" stroke-width="3.5" stroke-linecap="round"/>'
        '<line x1="120" y1="104" x2="138" y2="128" stroke="#f8fafc" stroke-width="3.5" stroke-linecap="round"/>'
        '<text x="111" y="54" fill="#ef4444" font-size="11" font-weight="bold">X X</text>'
        '<path d="M113 60 Q120 55 127 60" stroke="#ef4444" stroke-width="2" fill="none"/>'
        if wrong >= 5
        else ""
    )
    group_class = "sway" if state == "lose" else ""

    return f"""
    <svg width="200" height="150" viewBox="0 0 200 150">
      <line x1="30" y1="140" x2="110" y2="140" stroke="#94a3b8" stroke-width="4" stroke-linecap="round"/>
      <line x1="55" y1="140" x2="55" y2="18" stroke="#94a3b8" stroke-width="4" stroke-linecap="round"/>
      <line x1="55" y1="18" x2="120" y2="18" stroke="#94a3b8" stroke-width="4" stroke-linecap="round"/>
      <g class="{group_class}">
        <line x1="120" y1="18" x2="120" y2="38" stroke="#d97706" stroke-width="3"/>
        {head}{body}{left_arm}{right_arm}{legs_and_face}
      </g>
    </svg>
    """


init_state()

pattern = get_pattern()
state = st.session_state.result if st.session_state.game_over else "playing"
spaced_pattern = " ".join(pattern)
safe_question = html.escape(st.session_state.question)

if st.session_state.result == "win":
    ml_text = "Awesome job! Click Next for the next question."
    status_html = f'<div class="wm-status win">YOU WIN! The answer was {st.session_state.secret}.</div>'
elif st.session_state.result == "lose":
    ml_text = "Out of attempts! Click Next to try another question."
    status_html = f'<div class="wm-status lose">GAME OVER! The answer was {st.session_state.secret}.</div>'
else:
    ml = ml_model.analyze_state(pattern, st.session_state.guessed)
    ml_text = f"Suggested Letter: '{ml['hint']}' ({ml['confidence']}% confidence) | Est. Win Chance: {ml['win_prob']}%"
    status_html = '<div class="wm-status">&nbsp;</div>'

st.html(
    f"""
    <style>
      .stApp {{
        background: #0f172a;
        color: #f8fafc;
      }}
      .wm-card {{
        background: #1e293b;
        padding: 1.5rem;
        border-radius: 16px;
        box-shadow: 0 10px 30px rgba(0,0,0,0.45);
        text-align: center;
        margin-bottom: 1rem;
      }}
      .wm-title {{
        margin: 0 0 0.9rem 0;
        color: #38bdf8;
        font-size: 2rem;
        font-weight: 700;
      }}
      .wm-scoreboard {{
        display: flex;
        justify-content: center;
        gap: 0.9rem;
        flex-wrap: wrap;
        margin-bottom: 1rem;
      }}
      .wm-tab {{
        background: #0f172a;
        border: 1px solid #334155;
        border-radius: 8px;
        padding: 0.45rem 1.1rem;
        font-weight: bold;
        font-size: 0.95rem;
      }}
      .wm-tab.wins {{ color: #4ade80; border-color: #166534; }}
      .wm-tab.losses {{ color: #f87171; border-color: #991b1b; }}
      .wm-tab.tries {{ color: #facc15; border-color: #854d0e; }}
      .wm-stage {{
        background: #0f172a;
        border-radius: 12px;
        height: 165px;
        display: flex;
        align-items: center;
        justify-content: center;
        margin-bottom: 1rem;
        border: 1px solid #334155;
        overflow: hidden;
      }}
      .wm-question {{
        font-size: 1.05rem;
        color: #e2e8f0;
        background: #0f172a;
        padding: 0.75rem 1rem;
        border-radius: 8px;
        border-left: 4px solid #38bdf8;
        margin-bottom: 0.8rem;
        text-align: left;
      }}
      .wm-word {{
        font-size: 2rem;
        letter-spacing: 0.35rem;
        margin: 0.8rem 0;
        font-weight: bold;
        color: #f8fafc;
      }}
      .wm-ml {{
        background: #0f172a;
        border: 1px solid #334155;
        border-radius: 10px;
        padding: 0.65rem;
        margin-bottom: 0.6rem;
        font-size: 0.92rem;
        color: #a5f3fc;
      }}
      .wm-status {{
        font-size: 1.1rem;
        font-weight: bold;
        min-height: 1.5rem;
        margin-top: 0.4rem;
      }}
      .wm-status.win {{ color: #4ade80; }}
      .wm-status.lose {{ color: #f87171; }}
      @keyframes floatKiss {{
        0% {{ transform: translate(0, 0) scale(0.6); opacity: 0; }}
        25% {{ opacity: 1; }}
        100% {{ transform: translate(55px, -35px) scale(1.7); opacity: 0; }}
      }}
      .kiss-heart {{
        animation: floatKiss 1.5s ease-out infinite;
        transform-box: fill-box;
        transform-origin: center;
      }}
      .kiss-heart-2 {{
        animation: floatKiss 1.5s ease-out 0.5s infinite;
        transform-box: fill-box;
        transform-origin: center;
      }}
      @keyframes swing {{
        0%, 100% {{ transform: rotate(-4deg); }}
        50% {{ transform: rotate(4deg); }}
      }}
      .sway {{
        transform-box: view-box;
        transform-origin: 120px 18px;
        animation: swing 2s ease-in-out infinite;
      }}
    </style>

    <div class="wm-card">
      <div class="wm-title">Word Mind</div>
      <div class="wm-scoreboard">
        <div class="wm-tab wins">Wins: {st.session_state.wins}</div>
        <div class="wm-tab losses">Losses: {st.session_state.losses}</div>
        <div class="wm-tab tries">Attempts: {st.session_state.tries} / {MAX_TRIES}</div>
      </div>
      <div class="wm-stage">{build_stage_svg(state, st.session_state.tries)}</div>
      <div class="wm-question"><strong>Question:</strong> {safe_question}</div>
      <div class="wm-word">{spaced_pattern}</div>
      <div class="wm-ml">{html.escape(ml_text)}</div>
      {status_html}
    </div>
    """
)

letters = list(string.ascii_uppercase)
for row_start in range(0, len(letters), 9):
    row_letters = letters[row_start : row_start + 9]
    cols = st.columns(9)
    for col, ch in zip(cols, row_letters):
        already_guessed = ch in st.session_state.guessed
        if already_guessed:
            label = f"✓ {ch}" if ch in st.session_state.secret else f"✕ {ch}"
        else:
            label = ch
        col.button(
            label,
            key=f"key_{ch}",
            disabled=already_guessed or st.session_state.game_over,
            on_click=make_guess,
            args=(ch,),
            use_container_width=True,
        )

if st.session_state.game_over:
    st.button("Next →", type="primary", on_click=start_new_game, use_container_width=True)
elif st.session_state.guessed:
    st.caption(f"Guessed letters: {', '.join(st.session_state.guessed)}")
