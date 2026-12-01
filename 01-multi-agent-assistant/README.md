
# Multi-agent assistant

Four specialists handle reports, dispute intake, identity and support, and operations. The orchestrator chooses a specialist and that specialist chooses from its tool set. The comparison mode uses one generalist with all 30 tools.

```sh
portfolio assistant chat --trace --turn "Open dispute" --turn "ACCT-002" --turn "duplicate" --turn "yes"
portfolio assistant chat --role analyst --trace --turn "Review case CASE-002"
portfolio assistant eval
```

The first call shows the missing fields, the action presented for confirmation, and the final case ID. You can answer `no` to cancel a ready action or `cancel` during intake. Trace entries include masking decisions, routing, authorization, confirmation, and API outcomes.

- [catalog.py](catalog.py) defines tool contracts, access levels, and domain phrases.
- [assistant.py](assistant.py) implements routing, deterministic confirmations, and typed field collection.
- [api.py](api.py) implements the synthetic endpoints and enforces role and record ownership checks.
- [evaluation.py](evaluation.py) contains the 60 fixtures, expected outcomes, and both routing runs.

PII filters recognize email addresses, North American phone patterns, and common digit patterns. The injection and topic filters use a small published vocabulary. Use the provided synthetic identifiers and prompts when experimenting with either provider mode.
