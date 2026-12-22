import socket
import math
from collections import Counter

# Built-in training dataset (No external files needed!)
WORDS = [
    "algorithm", "compiler", "database", "encryption", "firewall",
    "framework", "hardware", "interface", "javascript", "kernel",
    "machine", "network", "operating", "pointer", "protocol",
    "python", "recursion", "server", "software", "syntax",
    "terminal", "variable", "vector", "binary", "cluster"
]

class WordMindML:
    def __init__(self, vocab):
        self.vocab = [w.upper() for w in vocab]
        self.char_freq = Counter("".join(self.vocab))
        self.total_chars = sum(self.char_freq.values())

    def analyze_state(self, pattern, guessed_str):
        """
        ML Inference: Filters matching vocabulary patterns and calculates
        probability distribution for the best next letter.
        """
        pattern = pattern.strip().upper()
        if not pattern:
            return "?", 0, 0

        guessed = {c for c in guessed_str.upper() if c.isalpha()}
        if '_' not in pattern:
            return "?", 0, 100

        # Filter candidate words matching the current pattern length & known letters
        candidates = []
        for word in self.vocab:
            if len(word) != len(pattern):
                continue
            match = True
            for p_char, w_char in zip(pattern, word):
                if p_char != '_' and p_char != w_char:
                    match = False
                    break
                if p_char == '_' and w_char in guessed:
                    match = False
                    break
            if match:
                candidates.append(word)

        # Fallback to overall dataset frequency if no exact candidate matches
        source = "".join(candidates) if candidates else "".join(self.vocab)
        counts = Counter(c for c in source if c not in guessed and c.isalpha())

        if not counts:
            return "?", 0, 0

        best_letter, best_count = counts.most_common(1)[0]
        total_remaining = sum(counts.values())
        confidence = int((best_count / total_remaining) * 100)

        # Simple win-probability heuristic based on candidate space reduction
        effective_space = len(candidates) if candidates else len(self.vocab)
        win_prob = min(98, max(15, int(100 - (math.log2(effective_space + 1) * 12))))
        return best_letter, confidence, win_prob

def start_server():
    ml_model = WordMindML(WORDS)
    HOST = '127.0.0.1'
    PORT = 5000

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((HOST, PORT))
        s.listen()
        print(f"[ML Backend] Model trained on {len(WORDS)} CS terms.")
        print(f"[ML Backend] Listening on {HOST}:{PORT}...")

        try:
            while True:
                conn, addr = s.accept()
                with conn:
                    try:
                        data = conn.recv(1024).decode('utf-8', errors='replace').strip()
                        if not data:
                            continue
                        # Expected format: "PATTERN|GUESSED" (e.g., "_Y_H__|YH")
                        parts = data.split('|', 1)
                        pattern = parts[0]
                        guessed = parts[1] if len(parts) > 1 else ""

                        hint, conf, win_prob = ml_model.analyze_state(pattern, guessed)
                        response = f"{hint}|{conf}|{win_prob}\n"
                        conn.sendall(response.encode('utf-8'))
                    except Exception:
                        conn.sendall(b"?|0|0\n")
        except KeyboardInterrupt:
            print("\n[ML Backend] Shutting down.")

if __name__ == "__main__":
    start_server()