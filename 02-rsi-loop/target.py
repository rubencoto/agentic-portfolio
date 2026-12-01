
"""Toy issue classifier. Policies are declarative mappings with ordered rules."""

from dataclasses import dataclass
import re


LABELS = ("identity", "balance", "duplicate", "status", "other")
BASELINE = {
    "identity": ("fraud",),
    "balance": ("balance",),
    "duplicate": ("duplicate",),
    "status": ("closed",),
}
TRAIN = (
    ("An account was opened without my consent", "identity"),
    ("Someone stole my identity", "identity"),
    ("The amount owed is inaccurate", "balance"),
    ("The same debt is listed twice", "duplicate"),
    ("A duplicate tradeline appears", "duplicate"),
    ("It shows a late payment after settlement", "status"),
    ("The account was paid off", "status"),
    ("I would like a report copy", "other"),
)
# Frozen examples used for candidate comparison. The builder never receives them.
VALIDATION = (
    ("This loan was opened without my consent", "identity"),
    ("Someone stole my identity to request credit", "identity"),
    ("It is reporting fraud on a card", "identity"),
    ("The amount owed is overstated", "balance"),
    ("The balance on this account is too high", "balance"),
    ("My report lists the card twice", "duplicate"),
    ("There is a duplicate entry", "duplicate"),
    ("It still says late payment", "status"),
    ("This loan was paid off last month", "status"),
    ("The account was closed three months ago", "status"),
    ("Please send me a report copy", "other"),
    ("What is the support schedule?", "other"),
    ("The bank finally returned my call", "other"),
    ("Where can I find the report date?", "other"),
    ("Which policies cover credit freezes?", "other"),
    ("I received a letter about identity verification", "other"),
)
RULE_CANDIDATES = {
    "identity": ("opened without my consent", "stole my identity", "identity", "fraud"),
    "balance": ("amount owed", "balance"),
    "duplicate": ("listed twice", "twice", "duplicate"),
    "status": ("late payment", "paid off", "closed"),
}


@dataclass(frozen=True)
class Metrics:
    correct: int
    total: int
    identity_misses: int
    false_positives: int


def detects(text: str, phrase: str) -> bool:
    return re.search(r"\b" + re.escape(phrase) + r"\b", text.casefold()) is not None


def classify(rules: dict, text: str) -> str:
    return next((label for label in LABELS if any(detects(text, phrase)
                for phrase in rules.get(label, ()))), "other")


def measure(rules: dict, examples: tuple[tuple[str, str], ...]) -> Metrics:
    correct = identity_misses = false_positives = 0
    for text, label in examples:
        predicted = classify(rules, text)
        correct += predicted == label
        identity_misses += label == "identity" and predicted != label
        false_positives += label == "other" and predicted != label
    return Metrics(correct, len(examples), identity_misses, false_positives)
