
"""In-memory API with record-level checks and minimal synthetic records."""

from collections import Counter
from dataclasses import dataclass, field
import re

from .catalog import BY_NAME, EVIDENCE_TYPES, REASONS, allowed


class ApiError(ValueError):
    pass


@dataclass(frozen=True)
class Principal:
    role: str = "consumer"
    subject: str = "PERSON-001"


@dataclass
class Dispute:
    owner: str
    account: str
    reason: str
    state: str = "open"
    evidence: list[str] = field(default_factory=list)
    history: list[str] = field(default_factory=lambda: ["opened"])
    team: str | None = None


class MockAPI:
    def __init__(self):
        self.accounts = {
            "ACCT-001": ("PERSON-001", 220, "current"),
            "ACCT-002": ("PERSON-001", 0, "closed"),
            "ACCT-003": ("PERSON-002", 610, "current"),
        }
        self.disputes = {
            "CASE-001": Dispute("PERSON-001", "ACCT-001", "wrong_balance"),
            "CASE-002": Dispute("PERSON-002", "ACCT-003", "incorrect_status"),
        }
        self.freezes: dict[str, bool] = {}
        self.audit: Counter[str] = Counter()

    @staticmethod
    def validate_fields(fields: dict[str, str]) -> None:
        choices = {"reason": REASONS, "evidence": EVIDENCE_TYPES, "freeze": ("on", "off")}
        for name, value in fields.items():
            if name in choices and value not in choices[name]:
                raise ApiError(f"Use {name} from {', '.join(choices[name])}.")
            if name in {"account", "case"}:
                prefix = "ACCT" if name == "account" else "CASE"
                if not re.fullmatch(prefix + r"-[0-9]{3,}", value):
                    raise ApiError(f"Use a sandbox {name} ID.")

    def account(self, principal: Principal, reference: str) -> dict:
        row = self.accounts.get(reference)
        if row is None or row[0] != principal.subject:
            raise ApiError("Account not found for this session.")
        return {"account": reference, "balance": row[1], "state": row[2]}

    def case(self, principal: Principal, reference: str, staff: bool = False) -> Dispute:
        dispute = self.disputes.get(reference)
        if dispute is None or (not staff and dispute.owner != principal.subject):
            raise ApiError("Dispute not found for this session.")
        return dispute

    def call(self, name: str, principal: Principal, fields: dict[str, str]) -> dict:
        tool = BY_NAME[name]
        if not allowed(principal.role, tool):
            raise ApiError("This session lacks access to the tool.")
        if set(fields) != set(tool.fields):
            raise ApiError("Tool arguments do not match its contract.")
        self.validate_fields(fields)
        handler = {
            "reports": self._reports, "disputes": self._disputes,
            "support": self._support, "operations": self._operations,
        }[tool.group]
        result = handler(name, principal, fields)
        if tool.write:
            self.audit[name] += 1
        return result

    def _reports(self, name: str, principal: Principal, fields: dict[str, str]) -> dict:
        owned = [key for key, row in self.accounts.items() if row[0] == principal.subject]
        if name == "report_account_detail":
            return self.account(principal, fields["account"])
        if name == "report_accounts":
            return {"accounts": [self.account(principal, key) for key in owned]}
        return {
            "report_summary": {"accounts": len(owned), "snapshot": "2030-01-01"},
            "report_inquiries": {"inquiries": [{"kind": "soft", "date": "2029-12-05"}]},
            "report_score": {"score": 690 + 10 * len(owned), "scale": "synthetic"},
            "report_score_factors": {"factors": ["payment history", "credit utilization"]},
            "report_snapshot": {"snapshot": "2030-01-01"},
            "report_download": {"report_reference": f"DEMO-REPORT-{principal.subject}"},
        }[name]

    def _disputes(self, name: str, principal: Principal, fields: dict[str, str]) -> dict:
        if name == "dispute_intake":
            self.account(principal, fields["account"])
            reference = f"CASE-{len(self.disputes) + 1:03d}"
            self.disputes[reference] = Dispute(principal.subject, fields["account"], fields["reason"])
            return {"case": reference, "state": "open"}
        if name == "dispute_list":
            return {"cases": [key for key, row in self.disputes.items() if row.owner == principal.subject]}
        if name == "dispute_reasons":
            return {"reasons": list(REASONS)}
        if name == "dispute_timing":
            return {"simulation_target_days": 14}

        reference = fields["case"]
        dispute = self.case(principal, reference)
        if name == "dispute_status":
            return {"case": reference, "state": dispute.state}
        if name == "dispute_timeline":
            return {"case": reference, "history": list(dispute.history)}
        if dispute.state == "withdrawn":
            raise ApiError("The dispute has already been withdrawn.")
        if name == "dispute_evidence":
            dispute.evidence.append(fields["evidence"])
            dispute.history.append("evidence added")
            return {"case": reference, "attachments": len(dispute.evidence)}
        if name == "dispute_withdraw":
            dispute.state = "withdrawn"
            dispute.history.append("withdrawn")
            return {"case": reference, "state": dispute.state}
        raise AssertionError(f"Unhandled dispute tool: {name}")

    def _support(self, name: str, principal: Principal, fields: dict[str, str]) -> dict:
        if name == "support_freeze":
            self.freezes[principal.subject] = fields["freeze"] == "on"
        return {
            "support_verify": {"instructions": "Use the preconfigured demo session."},
            "support_privacy": {"storage": "In-memory synthetic session records."},
            "support_freeze_status": {"frozen": self.freezes.get(principal.subject, False)},
            "support_freeze": {"frozen": self.freezes.get(principal.subject, False)},
            "support_contact": {"channels": ["simulated help desk"]},
            "support_hours": {"support_window": "Weekdays 09:00–17:00 UTC (simulation)"},
            "support_glossary": {"tradeline": "A credit account listed in a report."},
        }[name]

    def _operations(self, name: str, principal: Principal, fields: dict[str, str]) -> dict:
        if name in {"ops_review", "ops_assign"}:
            reference = fields["case"]
            dispute = self.case(principal, reference, staff=True)
            if name == "ops_assign":
                if dispute.state != "open":
                    raise ApiError("Only open cases can be assigned.")
                dispute.team = "review"
                dispute.history.append("assigned")
            return {"case": reference, "state": dispute.state, "team": dispute.team}
        return {
            "ops_queue": {"open": sum(case.state == "open" for case in self.disputes.values())},
            "ops_metrics": {"cases_by_state": dict(Counter(row.state for row in self.disputes.values()))},
            "ops_audit": {"writes_by_action": dict(self.audit)},
            "ops_policy": {"escalation": "Flag simulated cases past the queue target."},
            "ops_health": {"mock_api": "ready"},
        }[name]
