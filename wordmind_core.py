from collections import Counter
import math
import random

QUESTIONS = [
    {"word": "ALGORITHM", "question": "What is a step-by-step procedure used to solve a problem or perform a computation?"},
    {"word": "COMPILER", "question": "Which program translates entire source code into machine code before execution?"},
    {"word": "DATABASE", "question": "What is an organized collection of structured data stored electronically?"},
    {"word": "FIREWALL", "question": "What network security system monitors and filters incoming and outgoing traffic?"},
    {"word": "KERNEL", "question": "What is the core part of an operating system that manages hardware and resources?"},
    {"word": "NETWORK", "question": "What do you call two or more computers connected to share resources?"},
    {"word": "POINTER", "question": "In C programming, what variable stores the memory address of another variable?"},
    {"word": "PYTHON", "question": "Which popular high-level programming language is named after a comedy group?"},
    {"word": "SERVER", "question": "What computer or program provides data and services to other computers?"},
    {"word": "SYNTAX", "question": "What are the grammatical rules that define valid statements in a programming language?"},
    {"word": "BINARY", "question": "Which number system uses only the digits 0 and 1?"},
    {"word": "RECURSION", "question": "What is it called when a function calls itself to solve a smaller sub-problem?"}
]

VOCAB = [q["word"] for q in QUESTIONS]


def pick_question(exclude=""):
    """Pick a random question, avoiding immediate repeats when possible."""
    exclude_upper = (exclude or "").strip().upper()
    pool = [q for q in QUESTIONS if q["word"] != exclude_upper] or QUESTIONS
    return random.choice(pool)


class WordMindML:
    """Frequency-based candidate word analyzer for next-letter hints."""

    def __init__(self, vocab):
        self.vocab = [w.upper() for w in vocab]

    def analyze_state(self, pattern, guessed):
        pattern = str(pattern).strip().upper()
        if not pattern:
            return {"hint": "?", "confidence": 0, "win_prob": 0}

        if isinstance(guessed, str):
            guessed_set = {c.upper() for c in guessed if c.isalpha()}
        else:
            guessed_set = {
                str(c).strip().upper()
                for c in (guessed or [])
                if isinstance(c, str) and c.strip().isalpha()
            }

        if "_" not in pattern:
            return {"hint": "?", "confidence": 0, "win_prob": 100}

        candidates = []
        for word in self.vocab:
            if len(word) != len(pattern):
                continue
            match = True
            for p_char, w_char in zip(pattern, word):
                if p_char != "_" and p_char != w_char:
                    match = False
                    break
                if p_char == "_" and w_char in guessed_set:
                    match = False
                    break
            if match:
                candidates.append(word)

        source = "".join(candidates) if candidates else "".join(self.vocab)
        counts = Counter(c for c in source if c not in guessed_set and c.isalpha())

        if not counts:
            return {"hint": "?", "confidence": 0, "win_prob": 0}

        best_letter, best_count = counts.most_common(1)[0]
        total_remaining = sum(counts.values())
        confidence = int((best_count / total_remaining) * 100)
        effective_space = len(candidates) if candidates else len(self.vocab)
        win_prob = min(98, max(15, int(100 - (math.log2(effective_space + 1) * 12))))

        return {"hint": best_letter, "confidence": confidence, "win_prob": win_prob}
