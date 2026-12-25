from flask import Flask, render_template, request, jsonify
import os

from wordmind_core import VOCAB, WordMindML, pick_word

base_dir = os.path.dirname(os.path.abspath(__file__))
app = Flask(
    __name__,
    template_folder=os.path.join(base_dir, "templates"),
    static_folder=os.path.join(base_dir, "static"),
)

ml_model = WordMindML(VOCAB)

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