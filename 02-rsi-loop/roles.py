
"""Five roles with explicit inputs and decisions for the two loops."""

from dataclasses import asdict

from ..providers import ChoiceModel
from .contracts import checked
from .target import BASELINE, LABELS, RULE_CANDIDATES, TRAIN, VALIDATION, detects, measure


POLICIES = {
    "broad": "Allow one-word additions when they cover a matching training example.",
    "qualified": "Require multi-word additions and cover matching training examples.",
}


class Architect:
    def plan(self, policy: str, revision: int) -> dict:
        return checked("plan", {"policy": policy, "policy_revision": revision,
                                "objective": "Improve issue classification on synthetic examples."})


class Builder:
    def build(self, plan: dict) -> dict:
        qualified = plan["policy"] == "qualified"
        candidate = {}
        for label, terms in RULE_CANDIDATES.items():
            additions = (
                term for term in terms
                if (not qualified or len(term.split()) > 1 or term == "twice")
                and any(expected == label and detects(text, term) for text, expected in TRAIN)
            )
            candidate[label] = sorted(set(BASELINE[label]).union(additions))
        return candidate


class Reviewer:
    def review(self, candidate: dict, plan: dict) -> dict:
        findings = []
        if set(candidate) != set(LABELS) - {"other"}:
            findings.append("Unexpected issue categories.")
        for label, terms in candidate.items():
            if len(terms) > 6 or len(set(terms)) != len(terms):
                findings.append(f"Rule budget or uniqueness failed for {label}.")
            if not set(terms).issubset(RULE_CANDIDATES.get(label, ())):
                findings.append(f"Unknown rule in {label}.")
            if not set(BASELINE.get(label, ())).issubset(terms):
                findings.append(f"Baseline rules must be preserved for {label}.")
            if plan["policy"] == "qualified" and label == "identity" and "identity" in terms:
                findings.append("Identity classification needs a qualifying phrase.")
        return checked("review", {"accepted": not findings, "findings": findings})


class Evaluator:
    def compare(self, candidate: dict) -> dict:
        baseline = measure(BASELINE, VALIDATION)
        after = measure(candidate, VALIDATION)
        promoted = (
            after.correct > baseline.correct
            and after.identity_misses <= baseline.identity_misses
            and after.false_positives <= baseline.false_positives
        )
        return checked("evaluation", {
            "baseline": asdict(baseline), "candidate": asdict(after), "would_promote": promoted,
        })


class Improver:
    def propose(self, run_id: int, run: dict, model: ChoiceModel) -> dict | None:
        current = run["plan"]["policy"]
        if current != "broad":
            return None
        before, after = (run["evaluation"][key] for key in ("baseline", "candidate"))
        if after["false_positives"] <= before["false_positives"]:
            return None
        alternatives = {"qualified": POLICIES["qualified"]}
        choice = model.choose(alternatives, "The candidate introduced a false positive.", "qualified")
        if choice not in alternatives:
            return None
        return checked("proposal", {
            "source_run": run_id, "from_policy": current,
            "from_revision": run["plan"]["policy_revision"], "to_policy": choice,
            "rationale": "The broader rules introduced a false positive on the comparison set.",
        })
