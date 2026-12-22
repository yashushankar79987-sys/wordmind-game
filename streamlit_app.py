import html
import streamlit as st
import streamlit.components.v1 as components

from wordmind_core import VOCAB, WordMindML, pick_question

st.set_page_config(page_title="Word Mind", page_icon="🧠", layout="centered")

ml_model = WordMindML(VOCAB)


def def render_stage_html(state):
    """Build standalone HTML + CSS + SVG for the animated stage iframe."""
    svg_markup = build_stage_svg(state)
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
          background: #0f172a;
          border-radius: 12px;
          height: 184px;
          display: flex;
          align-items: center;
          justify-content: center;
          border: 1px solid #334155;
          overflow: hidden;
          box-sizing: border-box;
        }}
        @keyframes kissTowardsScreen {{
          0% {{ transform: translate(0px, 0px) scale(0.35); opacity: 0; }}
          20% {{ opacity: 1; }}
          80% {{ opacity: 1; }}
          100% {{ transform: translate(0px, 18px) scale(3.6); opacity: 0; }}
        }}
        .kiss-toward-1 {{
          animation: kissTowardsScreen 1.6s ease-in infinite;
          transform-box: fill-box;
          transform-origin: center;
        }}
        .kiss-toward-2 {{
          animation: kissTowardsScreen 1.6s ease-in 0.5s infinite;
          transform-box: fill-box;
          transform-origin: center;
        }}
        .kiss-toward-3 {{
          animation: kissTowardsScreen 1.6s ease-in 1.0s infinite;
          transform-box: fill-box;
          transform-origin: center;
        }}
        @keyframes hangDropAndSwing {{
          0% {{ transform: translateY(-10px) rotate(0deg); }}
          20% {{ transform: translateY(4px) rotate(4deg); }}
          45% {{ transform: translateY(0px) rotate(-5deg); }}
          70% {{ transform: translateY(0px) rotate(4deg); }}
          100% {{ transform: translateY(0px) rotate(0deg); }}
        }}
        .hang-drop {{
          transform-box: view-box;
          transform-origin: 145px 18px;
          animation: hangDropAndSwing 2.2s ease-in-out infinite;
        }}
      </style>
    </head>
    <body>
      <div class="wm-stage">{svg_markup}</div>
    </body>
    </html>
    """


init_state():
    """Initialize Streamlit session state for Q&A gameplay."""
    if "secret" not in st.session_state:
        item = pick_question()
        st.session_state.secret = item["word"].upper()
        st.session_state.question = item["question"]
        st.session_state.hint_letters = []
        st.session_state.wins = 0
        st.session_state.losses = 0
        st.session_state.game_over = False
        st.session_state.result = ""
        st.session_state.last_guess = ""


def start_new_game():
    """Load the next question, avoiding immediate repeats."""
    item = pick_question(st.session_state.get("secret", ""))
    st.session_state.secret = item["word"].upper()
    st.session_state.question = item["question"]
    st.session_state.hint_letters = []
    st.session_state.game_over = False
    st.session_state.result = ""
    st.session_state.last_guess = ""


def get_clue_pattern():
    """Return masked clue pattern showing any revealed hint letters."""
    if st.session_state.game_over:
        return st.session_state.secret
    revealed = set(st.session_state.hint_letters)
    return "".join(ch if ch in revealed else "_" for ch in st.session_state.secret)


def use_hint():
    """Reveal one helpful letter using the ML model without ending the round."""
    if st.session_state.game_over:
        return
    pattern = get_clue_pattern()
    if "_" not in pattern:
        return
    ml = ml_model.analyze_state(pattern, st.session_state.hint_letters)
    suggested = ml.get("hint", "?")
    if suggested == "?" or suggested not in st.session_state.secret:
        for ch in st.session_state.secret:
            if ch not in st.session_state.hint_letters:
                suggested = ch
                break
    if suggested != "?" and suggested not in st.session_state.hint_letters:
        st.session_state.hint_letters.append(suggested)


def submit_answer(raw_answer):
    """Evaluate the user's answer and set win/lose state."""
    if st.session_state.game_over:
        return
    cleaned = "".join(ch for ch in (raw_answer or "").strip().upper() if ch.isalpha())
    if not cleaned:
        return

    st.session_state.last_guess = cleaned
    if cleaned == st.session_state.secret:
        st.session_state.game_over = True
        st.session_state.result = "win"
        st.session_state.wins += 1
    else:
        st.session_state.game_over = True
        st.session_state.result = "lose"
        st.session_state.losses += 1


def build_stage_svg(state):
    """Render the idle, flying-kiss-towards-screen (win), or hanging-on-rope (lose) SVG."""
    if state == "win":
        return """
        <svg width="260" height="175" viewBox="0 0 260 175">
          <!-- Front-facing smiling man giving a flying kiss toward the viewer -->
          <circle cx="130" cy="52" r="24" fill="#fde047" stroke="#facc15" stroke-width="2.5"/>
          <!-- Left eye -->
          <circle cx="121" cy="47" r="3.2" fill="#0f172a"/>
          <!-- Right winking eye -->
          <path d="M135 47 Q140 42 145 47" stroke="#0f172a" stroke-width="2.8" fill="none" stroke-linecap="round"/>
          <!-- Rosy cheeks -->
          <circle cx="115" cy="56" r="3.5" fill="#fb7185" opacity="0.55"/>
          <circle cx="145" cy="56" r="3.5" fill="#fb7185" opacity="0.55"/>
          <!-- Kissing lips -->
          <circle cx="130" cy="61" r="4" fill="#f43f5e"/>
          <!-- Body -->
          <line x1="130" y1="76" x2="130" y2="128" stroke="#38bdf8" stroke-width="7" stroke-linecap="round"/>
          <!-- Arms: right hand raised near mouth blowing kiss toward screen -->
          <line x1="130" y1="92" x2="152" y2="70" stroke="#38bdf8" stroke-width="5.5" stroke-linecap="round"/>
          <line x1="130" y1="92" x2="104" y2="112" stroke="#38bdf8" stroke-width="5.5" stroke-linecap="round"/>
          <!-- Legs -->
          <line x1="130" y1="128" x2="112" y2="162" stroke="#38bdf8" stroke-width="5.5" stroke-linecap="round"/>
          <line x1="130" y1="128" x2="148" y2="162" stroke="#38bdf8" stroke-width="5.5" stroke-linecap="round"/>
          <!-- Flying kisses zooming directly toward the screen -->
          <g class="kiss-toward-1">
            <text x="130" y="68" text-anchor="middle" font-size="22">💋</text>
          </g>
          <g class="kiss-toward-2">
            <text x="130" y="68" text-anchor="middle" font-size="20">❤️</text>
          </g>
          <g class="kiss-toward-3">
            <text x="130" y="68" text-anchor="middle" font-size="18">😘</text>
          </g>
        </svg>
        """

    if state == "lose":
        return """
        <svg width="240" height="175" viewBox="0 0 240 175">
          <!-- Gallows -->
          <line x1="35" y1="162" x2="125" y2="162" stroke="#94a3b8" stroke-width="4.5" stroke-linecap="round"/>
          <line x1="65" y1="162" x2="65" y2="18" stroke="#94a3b8" stroke-width="4.5" stroke-linecap="round"/>
          <line x1="65" y1="18" x2="145" y2="18" stroke="#94a3b8" stroke-width="4.5" stroke-linecap="round"/>
          <line x1="65" y1="42" x2="88" y2="18" stroke="#94a3b8" stroke-width="3.5" stroke-linecap="round"/>
          <!-- Rope and hanging stick figure -->
          <g class="hang-drop">
            <line x1="145" y1="18" x2="145" y2="46" stroke="#d97706" stroke-width="3.5"/>
            <ellipse cx="145" cy="52" rx="6" ry="3.5" stroke="#d97706" stroke-width="2.5" fill="none"/>
            <!-- Head tilted -->
            <circle cx="145" cy="64" r="15" stroke="#f8fafc" stroke-width="3.5" fill="#1e293b"/>
            <text x="145" y="65" text-anchor="middle" fill="#ef4444" font-size="10" font-weight="bold">X  X</text>
            <path d="M138 73 Q145 68 152 73" stroke="#ef4444" stroke-width="2" fill="none"/>
            <!-- Body -->
            <line x1="145" y1="79" x2="145" y2="122" stroke="#f8fafc" stroke-width="3.5" stroke-linecap="round"/>
            <!-- Limp arms -->
            <line x1="145" y1="88" x2="128" y2="112" stroke="#f8fafc" stroke-width="3.5" stroke-linecap="round"/>
            <line x1="145" y1="88" x2="162" y2="112" stroke="#f8fafc" stroke-width="3.5" stroke-linecap="round"/>
            <!-- Limp legs -->
            <line x1="145" y1="122" x2="132" y2="152" stroke="#f8fafc" stroke-width="3.5" stroke-linecap="round"/>
            <line x1="145" y1="122" x2="158" y2="152" stroke="#f8fafc" stroke-width="3.5" stroke-linecap="round"/>
          </g>
        </svg>
        """

    # Waiting / active question state
    return """
    <svg width="240" height="175" viewBox="0 0 240 175">
      <line x1="35" y1="162" x2="125" y2="162" stroke="#475569" stroke-width="4" stroke-linecap="round"/>
      <line x1="65" y1="162" x2="65" y2="18" stroke="#475569" stroke-width="4" stroke-linecap="round"/>
      <line x1="65" y1="18" x2="145" y2="18" stroke="#475569" stroke-width="4" stroke-linecap="round"/>
      <line x1="145" y1="18" x2="145" y2="44" stroke="#d97706" stroke-width="3" stroke-dasharray="4 3"/>
      <!-- Thinking man waiting for answer -->
      <circle cx="178" cy="66" r="15" fill="#fde047" stroke="#facc15" stroke-width="2"/>
      <circle cx="173" cy="63" r="2.3" fill="#0f172a"/>
      <circle cx="183" cy="63" r="2.3" fill="#0f172a"/>
      <line x1="173" y1="72" x2="183" y2="72" stroke="#0f172a" stroke-width="2" stroke-linecap="round"/>
      <line x1="178" y1="81" x2="178" y2="126" stroke="#38bdf8" stroke-width="5" stroke-linecap="round"/>
      <line x1="178" y1="94" x2="162" y2="108" stroke="#38bdf8" stroke-width="4.5" stroke-linecap="round"/>
      <line x1="178" y1="94" x2="194" y2="108" stroke="#38bdf8" stroke-width="4.5" stroke-linecap="round"/>
      <line x1="178" y1="126" x2="166" y2="156" stroke="#38bdf8" stroke-width="4.5" stroke-linecap="round"/>
      <line x1="178" y1="126" x2="190" y2="156" stroke="#38bdf8" stroke-width="4.5" stroke-linecap="round"/>
      <text x="202" y="54" fill="#38bdf8" font-size="18" font-weight="bold">?</text>
    </svg>
    """


def render_stage_html(state):
    """Build standalone HTML + CSS + SVG for the animated stage iframe."""
    svg_markup = build_stage_svg(state)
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
          background: #0f172a;
          border-radius: 12px;
          height: 184px;
          display: flex;
          align-items: center;
          justify-content: center;
          border: 1px solid #334155;
          overflow: hidden;
          box-sizing: border-box;
        }}
        @keyframes kissTowardsScreen {{
          0% {{ transform: translate(0px, 0px) scale(0.35); opacity: 0; }}
          20% {{ opacity: 1; }}
          80% {{ opacity: 1; }}
          100% {{ transform: translate(0px, 18px) scale(3.6); opacity: 0; }}
        }}
        .kiss-toward-1 {{
          animation: kissTowardsScreen 1.6s ease-in infinite;
          transform-box: fill-box;
          transform-origin: center;
        }}
        .kiss-toward-2 {{
          animation: kissTowardsScreen 1.6s ease-in 0.5s infinite;
          transform-box: fill-box;
          transform-origin: center;
        }}
        .kiss-toward-3 {{
          animation: kissTowardsScreen 1.6s ease-in 1.0s infinite;
          transform-box: fill-box;
          transform-origin: center;
        }}
        @keyframes hangDropAndSwing {{
          0% {{ transform: translateY(-10px) rotate(0deg); }}
          20% {{ transform: translateY(4px) rotate(4deg); }}
          45% {{ transform: translateY(0px) rotate(-5deg); }}
          70% {{ transform: translateY(0px) rotate(4deg); }}
          100% {{ transform: translateY(0px) rotate(0deg); }}
        }}
        .hang-drop {{
          transform-box: view-box;
          transform-origin: 145px 18px;
          animation: hangDropAndSwing 2.2s ease-in-out infinite;
        }}
      </style>
    </head>
    <body>
      <div class="wm-stage">{svg_markup}</div>
    </body>
    </html>
    """


init_state()

clue_pattern = get_clue_pattern()
state = st.session_state.result if st.session_state.game_over else "playing"
spaced_pattern = " ".join(clue_pattern)
safe_question = html.escape(st.session_state.question)
word_len = len(st.session_state.secret)

if st.session_state.result == "win":
    status_html = f'<div class="wm-status win">CORRECT! "{st.session_state.secret}" — Flying kiss for you! 💋</div>'
elif st.session_state.result == "lose":
    status_html = (
        f'<div class="wm-status lose">WRONG! You answered "{html.escape(st.session_state.last_guess)}". '
        f'The answer was {st.session_state.secret}.</div>'
    )
else:
    status_html = f'<div class="wm-clue-meta">{word_len} letters — Type your answer below</div>'

st.html(
    f"""
    <style>
      .stApp {{
        background: #0f172a;
        color: #f8fafc;
      }}
      .block-container {{
        padding-top: 1.1rem !important;
        padding-bottom: 1.5rem !important;
        padding-left: 0.75rem !important;
        padding-right: 0.75rem !important;
        max-width: 640px !important;
      }}
      .wm-card {{
        background: #1e293b;
        padding: 1.25rem;
        border-radius: 16px;
        box-shadow: 0 10px 30px rgba(0,0,0,0.45);
        text-align: center;
        margin-bottom: 0.85rem;
      }}
      .wm-title {{
        margin: 0 0 0.75rem 0;
        color: #38bdf8;
        font-size: 1.85rem;
        font-weight: 700;
      }}
      .wm-scoreboard {{
        display: flex;
        justify-content: center;
        gap: 0.75rem;
        flex-wrap: wrap;
        margin-bottom: 0.85rem;
      }}
      .wm-tab {{
        background: #0f172a;
        border: 1px solid #334155;
        border-radius: 8px;
        padding: 0.4rem 1rem;
        font-weight: bold;
        font-size: 0.92rem;
      }}
      .wm-tab.wins {{ color: #4ade80; border-color: #166534; }}
      .wm-tab.losses {{ color: #f87171; border-color: #991b1b; }}
      .wm-stage {{
        background: #0f172a;
        border-radius: 12px;
        height: 180px;
        display: flex;
        align-items: center;
        justify-content: center;
        margin-bottom: 0.85rem;
        border: 1px solid #334155;
        overflow: hidden;
      }}
      .wm-question {{
        font-size: 1.05rem;
        color: #e2e8f0;
        background: #0f172a;
        padding: 0.75rem 0.95rem;
        border-radius: 8px;
        border-left: 4px solid #38bdf8;
        margin-bottom: 0.75rem;
        text-align: left;
      }}
      .wm-word {{
        font-size: clamp(1.3rem, 6vw, 1.95rem);
        letter-spacing: clamp(0.16rem, 1.1vw, 0.32rem);
        margin: 0.55rem 0;
        font-weight: bold;
        color: #f8fafc;
        word-break: break-word;
      }}
      .wm-clue-meta {{
        font-size: 0.9rem;
        color: #94a3b8;
        min-height: 1.4rem;
      }}
      .wm-status {{
        font-size: 1.05rem;
        font-weight: bold;
        min-height: 1.4rem;
        margin-top: 0.35rem;
      }}
      .wm-status.win {{ color: #4ade80; }}
      .wm-status.lose {{ color: #f87171; }}

      .st-key-answer_input input {{
        text-align: center !important;
        font-size: 1.05rem !important;
        font-weight: 600 !important;
        text-transform: uppercase;
      }}

      /* Flying kiss zooming directly toward the screen */
      @keyframes kissTowardsScreen {{
        0% {{ transform: translate(0px, 0px) scale(0.35); opacity: 0; }}
        20% {{ opacity: 1; }}
        80% {{ opacity: 1; }}
        100% {{ transform: translate(0px, 18px) scale(3.6); opacity: 0; }}
      }}
      .kiss-toward-1 {{
        animation: kissTowardsScreen 1.6s ease-in infinite;
        transform-box: fill-box;
        transform-origin: center;
      }}
      .kiss-toward-2 {{
        animation: kissTowardsScreen 1.6s ease-in 0.5s infinite;
        transform-box: fill-box;
        transform-origin: center;
      }}
      .kiss-toward-3 {{
        animation: kissTowardsScreen 1.6s ease-in 1.0s infinite;
        transform-box: fill-box;
        transform-origin: center;
      }}

      /* Hangman drop and swing animation on wrong answer */
      @keyframes hangDropAndSwing {{
        0% {{ transform: translateY(-10px) rotate(0deg); }}
        20% {{ transform: translateY(4px) rotate(4deg); }}
        45% {{ transform: translateY(0px) rotate(-5deg); }}
        70% {{ transform: translateY(0px) rotate(4deg); }}
        100% {{ transform: translateY(0px) rotate(0deg); }}
      }}
      .hang-drop {{
        transform-box: view-box;
        transform-origin: 145px 18px;
        animation: hangDropAndSwing 2.2s ease-in-out infinite;
      }}
    </style>

    <div class="wm-card">
      <div class="wm-title">Word Mind</div>
      <div class="wm-scoreboard">
        <div class="wm-tab wins">Wins: {st.session_state.wins}</div>
        <div class="wm-tab losses">Losses: {st.session_state.losses}</div>
      </div>
    </div>
    """
)

stage_html = render_stage_html(state)
if hasattr(st, "iframe"):
    st.iframe(stage_html, height=188)
else:
    components.html(stage_html, height=188)

st.html(
    f"""
    <div class="wm-card">
      <div class="wm-question"><strong>Question:</strong> {safe_question}</div>
      <div class="wm-word">{spaced_pattern}</div>
      {status_html}
    </div>
    """
)

if not st.session_state.game_over:
    with st.form("answer_form", clear_on_submit=True):
        typed = st.text_input(
            "Your Answer",
            key="answer_input",
            autocomplete="off",
            placeholder="Type your answer and press Enter / Submit",
            label_visibility="collapsed",
        )
        c1, c2 = st.columns([3, 1])
        submitted = c1.form_submit_button("Submit Answer", type="primary", use_container_width=True)
        hint_clicked = c2.form_submit_button("💡 Hint", use_container_width=True)

    if submitted and typed.strip():
        submit_answer(typed)
        st.rerun()
    elif hint_clicked:
        use_hint()
        st.rerun()
else:
    st.button("Next Question →", key="next_btn", type="primary", on_click=start_new_game, use_container_width=True)

components_script = """
<script>
  (function () {
    try {
      const parentDoc = window.parent.document;
      const parentWin = window.parent;

      const configureInput = () => {
        const inp = parentDoc.querySelector(".st-key-answer_input input");
        if (inp) {
          inp.setAttribute("inputmode", "text");
          inp.setAttribute("autocapitalize", "characters");
          inp.setAttribute("autocorrect", "off");
          inp.setAttribute("spellcheck", "false");
          inp.setAttribute("enterkeyhint", "send");
        }
      };
      configureInput();

      if (parentWin.__wordmindQABound) return;
      parentWin.__wordmindQABound = true;

      parentDoc.addEventListener("focusin", configureInput);
      parentDoc.addEventListener("keydown", (e) => {
        if (e.ctrlKey || e.altKey || e.metaKey) return;
        if (e.key === "Enter") {
          const nextBtn = parentDoc.querySelector(".st-key-next_btn button");
          if (nextBtn && !nextBtn.disabled) {
            e.preventDefault();
            nextBtn.click();
          }
        }
      });
    } catch (err) {}
  })();
</script>
"""

if hasattr(st, "iframe"):
    st.iframe(components_script, height=1)
else:
    components.html(components_script, height=0)
