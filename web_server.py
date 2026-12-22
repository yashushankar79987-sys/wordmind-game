from flask import Flask, render_template, request, jsonify
import os

from wordmind_core import QUESTIONS, VOCAB, WordMindML, pick_question

base_dir = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__, template_folder=os.path.join(base_dir, "templates"))

ml_model = WordMindML(VOCAB)

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/api/new_word", methods=["GET"])
def new_word():
    item = pick_question(request.args.get("exclude", ""))
    return jsonify({"word": item["word"], "question": item["question"]})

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