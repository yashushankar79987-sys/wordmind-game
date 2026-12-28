from flask import Flask, render_template, request, jsonify, send_from_directory, send_file, redirect
from werkzeug.exceptions import NotFound
import os
import tempfile
import urllib.request

from wordmind_core import VOCAB, WordMindML, pick_word

base_dir = os.path.dirname(os.path.abspath(__file__))
static_dir = os.path.join(base_dir, "static")
GITHUB_RAW_STATIC_BASE = "https://raw.githubusercontent.com/yashushankar79987-sys/wordmind-game/main/static"
REMOTE_STATIC_ASSETS = {
    "bg.jpg": "image/jpeg",
    "poster.jpg": "image/jpeg",
}

app = Flask(
    __name__,
    template_folder=os.path.join(base_dir, "templates"),
    static_folder=None,
)

ml_model = WordMindML(VOCAB)

@app.route("/static/<path:filename>")
def serve_static(filename):
    try:
        return send_from_directory(static_dir, filename)
    except NotFound:
        mimetype = REMOTE_STATIC_ASSETS.get(filename)
        if mimetype:
            safe_name = os.path.basename(filename)
            cache_path = os.path.join(tempfile.gettempdir(), f"wordmind_{safe_name}")
            raw_url = f"{GITHUB_RAW_STATIC_BASE}/{safe_name}"
            if not os.path.isfile(cache_path):
                try:
                    with urllib.request.urlopen(raw_url, timeout=10) as resp:
                        data = resp.read()
                    tmp_path = f"{cache_path}.tmp"
                    with open(tmp_path, "wb") as f:
                        f.write(data)
                    os.replace(tmp_path, cache_path)
                except Exception:
                    return redirect(raw_url, code=302)
            return send_file(cache_path, mimetype=mimetype, max_age=86400)
        raise

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/api/new_word", methods=["GET"])
def new_word():
    category = request.args.get("category", "All")
    difficulty = request.args.get("difficulty", "medium")
    exclude_raw = request.args.get("exclude", "")
    exclude = [w for w in exclude_raw.split(",") if w.strip()]
    item = pick_word(category=category, difficulty=difficulty, exclude=exclude)
    return jsonify({
        "word": item["word"],
        "hint": item["hint"],
        "question": item["hint"],
        "category": item["category"],
        "difficulty": item["difficulty"],
    })

@app.route("/api/hint", methods=["POST"])
def get_hint():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON body"}), 400

    pattern = data.get("pattern", "")
    guessed = data.get("guessed", [])
    if not isinstance(pattern, str) or not isinstance(guessed, (list, str)):
        return jsonify({"error": "Invalid 'pattern' or 'guessed' field"}), 400

    result = ml_model.analyze_state(pattern, guessed)
    return jsonify(result)

if __name__ == "__main__":
    app.run(debug=True, port=5001)