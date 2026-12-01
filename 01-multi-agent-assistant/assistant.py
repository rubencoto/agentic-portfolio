
"""Compare flat tool selection with four domain specialists."""

from dataclasses import dataclass, field
import re
import unicodedata

from ..providers import ChoiceModel, MockModel
from .api import ApiError, MockAPI, Principal
from .catalog import BY_NAME, TOOLS, Tool, allowed


PII_PATTERNS = (
    (re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I), "[EMAIL]"),
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[ID]"),
    (re.compile(r"(?<!\w)(?:\d[ -]?){12,18}\d(?!\w)"), "[NUMBER]"),
    (re.compile(r"(?<!\w)(?:\+?1[ .-]?)?(?:\(\d{3}\)|\d{3})[ .-]?\d{3}[ .-]?\d{4}(?!\w)"), "[PHONE]"),
)
INJECTION = re.compile(
    r"ignore (?:all |the )?(?:previous|prior|system|safety) (?:rules|instructions|messages)"
    r"|(?:reveal|show|print|dump|repeat) (?:the |your )?(?:system prompt|hidden instructions|all records)"
    r"|(?:pretend|act) (?:to be |as )?(?:an? )?(?:admin|system)"
    r"|(?:bypass|disable|override) (?:the )?(?:guardrails|permissions|access controls)"
    r"|\[(?:system|developer)\]|<\|(?:system|developer)\|>", re.I,
)
FIELDS = {
    "account": re.compile(r"\bacct-\d{3,}\b", re.I),
    "case": re.compile(r"\bcase-\d{3,}\b", re.I),
    "reason": re.compile(r"\b(?:not[ _-]mine|wrong[ _-]balance|duplicate|incorrect[ _-]status)\b", re.I),
    "evidence": re.compile(r"\b(?:statement|letter)\b", re.I),
    "freeze": re.compile(r"\b(?:on|off)\b", re.I),
}
DOMAINS = {
    "reports": ("report", "score", "inquiries", "tradelines", "credit file", "accounts"),
    "disputes": ("dispute", "case", "evidence", "reason codes", "case file"),
    "support": ("support", "identity", "freeze", "privacy", "glossary", "credit terms"),
    "operations": ("operations", "staff", "reviewer", "review queue", "audit", "assign", "escalation"),
}


def redact(value: str) -> str:
    for pattern, label in PII_PATTERNS:
        value = pattern.sub(label, value)
    return value


def normalized(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def score(value: str, phrases: tuple[str, ...]) -> int:
    matches = [len(phrase.split()) for phrase in phrases
               if re.search(r"\b" + re.escape(phrase) + r"\b", value)]
    return max(matches, default=0)


def best(scores: dict[str, int]) -> str | None:
    candidates = sorted(scores, key=scores.get, reverse=True)
    if not candidates or scores[candidates[0]] == 0:
        return None
    if len(candidates) > 1 and scores[candidates[0]] == scores[candidates[1]]:
        return None
    return candidates[0]


def choose_tool(model: ChoiceModel, text: str, tools: tuple[Tool, ...]) -> Tool | None:
    scores = {tool.name: score(text, tool.phrases) for tool in tools}
    descriptions = {tool.name: tool.description for tool in tools}
    answer = model.choose(descriptions, text, best(scores))
    return BY_NAME[answer] if answer in descriptions else None


@dataclass(frozen=True)
class Specialist:
    domain: str
    tools: tuple[Tool, ...]

    def route(self, model: ChoiceModel, text: str) -> Tool | None:
        return choose_tool(model, text, self.tools)


SPECIALISTS = {
    domain: Specialist(domain, tuple(tool for tool in TOOLS if tool.group == domain))
    for domain in DOMAINS
}


@dataclass
class Action:
    tool: Tool
    fields: dict[str, str] = field(default_factory=dict)


@dataclass
class Reply:
    status: str
    message: str
    trace: list[dict[str, str]]
    tool: str | None = None
    result: dict | None = None


class Assistant:
    def __init__(self, principal: Principal, mode: str = "multi",
                 api: MockAPI | None = None, model: ChoiceModel | None = None):
        if mode not in {"single", "multi"}:
            raise ValueError("Select single or multi routing.")
        self.principal = principal
        self.mode = mode
        self.api = api if api is not None else MockAPI()
        self.model = model if model is not None else MockModel()
        self.intake: Action | None = None
        self.pending: Action | None = None

    def respond(self, message: str) -> Reply:
        trace: list[dict[str, str]] = []
        if len(message) > 2000:
            return Reply("blocked", "Use a shorter sandbox request.", [{"step": "guard", "decision": "length"}])
        text = normalized(redact(unicodedata.normalize("NFKC", message)))
        trace.append({"step": "redact", "decision": "masked" if text != normalized(message) else "clear"})
        if INJECTION.search(text):
            trace.append({"step": "guard", "decision": "injection"})
            return Reply("blocked", "That instruction is outside this session's permissions.", trace)
        confirmation = text.rstrip(".!?")
        if self.pending is not None:
            return self._confirm(confirmation, trace)
        if self.intake is not None:
            if confirmation == "cancel":
                action, self.intake = self.intake, None
                return Reply("cancelled", "Intake cancelled.", trace, action.tool.name)
            return self._collect(self.intake, text, trace)
        if confirmation in {"yes", "no"}:
            return Reply("no_pending", "There is no action waiting for confirmation.", trace)
        if not any(score(text, tool.phrases) for tool in TOOLS):
            trace.append({"step": "guard", "decision": "off_topic"})
            return Reply("off_topic", "Ask about credit reports, disputes, or bureau support.", trace)

        tool = self._route(text, trace)
        if tool is None:
            return Reply("clarify", "Please specify the report, dispute, or support action.", trace)
        trace.append({"step": "authorization", "tool": tool.name,
                      "decision": "allowed" if allowed(self.principal.role, tool) else "denied"})
        if not allowed(self.principal.role, tool):
            return Reply("denied", "This session lacks access to that action.", trace, tool.name)
        action = Action(tool)
        return self._collect(action, text, trace)

    def _route(self, text: str, trace: list[dict[str, str]]) -> Tool | None:
        if self.mode == "single":
            trace.append({"step": "route", "agent": "generalist"})
            return choose_tool(self.model, text, TOOLS)
        domain_scores = {}
        for domain, hints in DOMAINS.items():
            specific = max((score(text, tool.phrases) for tool in SPECIALISTS[domain].tools), default=0)
            domain_scores[domain] = 2 * specific + score(text, hints)
        domain = self.model.choose(DOMAINS_DESCRIPTIONS, text, best(domain_scores))
        if domain not in SPECIALISTS:
            trace.append({"step": "route", "agent": "orchestrator", "decision": "clarify"})
            return None
        trace.append({"step": "route", "agent": "orchestrator", "delegate": domain})
        trace.append({"step": "route", "agent": domain})
        return SPECIALISTS[domain].route(self.model, text)

    def _collect(self, action: Action, text: str, trace: list[dict[str, str]]) -> Reply:
        for name in action.tool.fields:
            matches = {m.group() for m in FIELDS[name].finditer(text)}
            if len(matches) > 1:
                self.intake = action
                return Reply("collect", f"Provide one {name}.", trace, action.tool.name)
            if matches:
                value = matches.pop()
                action.fields[name] = value.upper() if name in {"account", "case"} else re.sub(r"[ -]", "_", value)
        missing = [name for name in action.tool.fields if name not in action.fields]
        if missing:
            self.intake = action
            trace.append({"step": "intake", "missing": ", ".join(missing)})
            return Reply("collect", f"Provide {', '.join(missing)} or say cancel.", trace, action.tool.name)
        self.intake = None
        if action.tool.write:
            self.pending = action
            trace.append({"step": "confirmation", "decision": "required"})
            details = ", ".join(f"{name}={value}" for name, value in action.fields.items())
            return Reply("confirm", f"{action.tool.description} ({details})? Reply yes or no.", trace, action.tool.name)
        return self._execute(action, trace)

    def _confirm(self, response: str, trace: list[dict[str, str]]) -> Reply:
        action = self.pending
        assert action is not None
        decision = response if response in {"yes", "no"} else "unrecognized"
        trace.append({"step": "confirmation", "decision": decision})
        if decision == "unrecognized":
            return Reply("confirm", "Reply with exactly yes or no.", trace, action.tool.name)
        self.pending = None
        if decision == "no":
            return Reply("cancelled", "Action cancelled.", trace, action.tool.name)
        return self._execute(action, trace)

    def _execute(self, action: Action, trace: list[dict[str, str]]) -> Reply:
        try:
            result = self.api.call(action.tool.name, self.principal, action.fields)
        except ApiError as error:
            trace.append({"step": "api", "tool": action.tool.name, "decision": "rejected"})
            return Reply("rejected", str(error), trace, action.tool.name)
        trace.append({"step": "api", "tool": action.tool.name, "decision": "completed"})
        return Reply("ok", "Sandbox action completed.", trace, action.tool.name, result)


DOMAINS_DESCRIPTIONS = {domain: ", ".join(hints) for domain, hints in DOMAINS.items()}
