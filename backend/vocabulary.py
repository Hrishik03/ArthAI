"""A small curated difficulty list for the first English reading demo."""

import re

WORDS = re.compile(r"[A-Za-z]+")
INTERMEDIATE = frozenset("""
adapt analyse approach assess assume benefit clarify compare concern context contrast
decline determine distinguish estimate evidence expand frequent illustrate impact
interpret maintain obtain omit outcome preserve prior process recover reduce require
retain revise source sufficient transfer verify
""".split())
ADVANCED = frozenset("""
ambiguous anticipate approximate chronological coherent collaborate compensate
comprehension concise concurrent constrain convey correlate cumulative deduce
degrade deliberate demonstrate derive dilemma diminish elaborate equivalent
establish evaluate infer inevitable intrinsic mitigate provisional reconcile
redundant reinforce relevant resilient simultaneous substantial synthesize
underlying validate
""".split())


def candidates(text: str, mode: str, proficiency: str) -> dict[str, tuple[int, int]]:
    if mode == "independent":
        return {}
    eligible = INTERMEDIATE | ADVANCED if mode == "guided" and proficiency == "beginner" else ADVANCED
    matches = {}
    for match in WORDS.finditer(text):
        word = match[0].lower()
        if word in eligible:
            matches.setdefault(word, match.span())
    return matches


def highlight_spans(candidates, mastered, mode):
    limit = 12 if mode == "guided" else 5
    ranked = sorted(candidates, key=lambda word: (word not in ADVANCED, candidates[word]))
    return sorted([candidates[word] for word in ranked if word not in mastered][:limit])
