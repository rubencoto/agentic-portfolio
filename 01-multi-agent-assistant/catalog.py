
"""The mock API's public tool contracts and routing vocabulary."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Tool:
    group: str
    name: str
    description: str
    phrases: tuple[str, ...]
    fields: tuple[str, ...] = ()
    access: str = "member"
    write: bool = False


TOOLS = (
    Tool("reports", "report_summary", "Summarize my credit file", ("credit report", "file overview", "summary")),
    Tool("reports", "report_accounts", "List accounts on my report", ("list accounts", "tradelines", "accounts")),
    Tool("reports", "report_inquiries", "Show recent inquiries", ("credit inquiries", "hard pulls", "inquiries")),
    Tool("reports", "report_score", "Show the synthetic credit score", ("credit score", "score", "rating")),
    Tool("reports", "report_score_factors", "Explain the mock score factors", ("score factors", "score drivers")),
    Tool("reports", "report_snapshot", "Show report snapshot date", ("snapshot date", "last report update", "date")),
    Tool("reports", "report_download", "Generate a synthetic report reference", ("download report", "report copy", "download")),
    Tool("reports", "report_account_detail", "Show one owned account", ("account detail", "account balance", "balance"), ("account",)),
    Tool("disputes", "dispute_intake", "Collect an account and reason, then open a dispute", ("open dispute", "dispute an account", "file a dispute", "start a dispute", "intake"), ("account", "reason"), write=True),
    Tool("disputes", "dispute_status", "Check one dispute", ("dispute status", "case progress", "status"), ("case",)),
    Tool("disputes", "dispute_list", "List my disputes", ("list disputes", "case list", "disputes")),
    Tool("disputes", "dispute_timeline", "Show the history of one dispute", ("dispute timeline", "case history", "history"), ("case",)),
    Tool("disputes", "dispute_evidence", "Attach a synthetic evidence type", ("attach evidence", "add evidence", "evidence"), ("case", "evidence"), write=True),
    Tool("disputes", "dispute_withdraw", "Withdraw an open dispute", ("withdraw dispute", "cancel case", "withdraw"), ("case",), write=True),
    Tool("disputes", "dispute_reasons", "List supported dispute reasons", ("dispute reasons", "reason codes", "reasons")),
    Tool("disputes", "dispute_timing", "Explain the simulation's response target", ("dispute deadline", "case deadline", "response time", "deadline")),
    Tool("support", "support_verify", "Explain sandbox identity verification", ("verify identity", "identity verification", "verify")),
    Tool("support", "support_privacy", "Explain what data the demo keeps", ("privacy policy", "data privacy", "privacy")),
    Tool("support", "support_freeze_status", "Read my report freeze state", ("freeze status", "credit freeze status", "status")),
    Tool("support", "support_freeze", "Enable or disable my simulated report freeze", ("change freeze", "toggle freeze", "freeze my report", "set freeze"), ("freeze",), write=True),
    Tool("support", "support_contact", "Display available support channels", ("contact support", "support contact", "contact")),
    Tool("support", "support_hours", "Display synthetic support hours", ("support hours", "opening hours", "hours")),
    Tool("support", "support_glossary", "Explain credit-report terms", ("glossary", "credit terms", "definitions")),
    Tool("operations", "ops_queue", "Show active dispute queue counts", ("review queue", "operations queue", "queue"), access="staff"),
    Tool("operations", "ops_metrics", "Show aggregate case metrics", ("queue metrics", "operations metrics", "metrics"), access="staff"),
    Tool("operations", "ops_review", "Show staff review metadata for one case", ("review case", "staff review", "review"), ("case",), "staff"),
    Tool("operations", "ops_assign", "Assign a case to the review team", ("assign case", "assign reviewer", "assignment"), ("case",), "staff", True),
    Tool("operations", "ops_audit", "List sandbox write counts by action", ("audit trail", "operations audit", "audit"), access="admin"),
    Tool("operations", "ops_policy", "Display the sandbox escalation rules", ("escalation policy", "staff policy", "escalation"), access="staff"),
    Tool("operations", "ops_health", "Check mock API health", ("service health", "operations health", "health"), access="staff"),
)
BY_NAME = {tool.name: tool for tool in TOOLS}

ROLES = {
    "guest": frozenset(),
    "consumer": frozenset({"member"}),
    "analyst": frozenset({"member", "staff"}),
    "admin": frozenset({"member", "staff", "admin"}),
}
PUBLIC_TOOLS = frozenset({
    "support_verify", "support_privacy", "support_contact", "support_hours",
    "support_glossary", "dispute_reasons", "dispute_timing",
})
REASONS = ("not_mine", "wrong_balance", "duplicate", "incorrect_status")
EVIDENCE_TYPES = ("statement", "letter")


def allowed(role: str, tool: Tool) -> bool:
    return tool.name in PUBLIC_TOOLS or tool.access in ROLES.get(role, ())
