
import json

import pytest

from agentic_portfolio.cli import main
from agentic_portfolio.providers import HostedModel


def test_cli_scripted_trace(capsys):
    assert main(["assistant", "chat", "--trace", "--turn", "status of case CASE-001"]) == 0
    reply = json.loads(capsys.readouterr().out)
    assert reply["status"] == "ok"
    assert {step.get("agent") for step in reply["trace"]} >= {"orchestrator", "disputes"}


def test_cli_approval_gate(tmp_path, capsys):
    args = ["rsi", "--db", str(tmp_path / "test.sqlite")]
    main([*args, "run"])
    capsys.readouterr()
    main([*args, "propose"])
    proposal = json.loads(capsys.readouterr().out)
    with pytest.raises(SystemExit) as error:
        main([*args, "apply", proposal["digest"]])
    assert error.value.code == 2
    assert "human approval" in capsys.readouterr().err
    main([*args, "approve", proposal["digest"], "--reviewer", "demo operator"])
    main([*args, "apply", proposal["digest"]])
    assert '"revision": 1' in capsys.readouterr().out


@pytest.mark.parametrize("provider", ["openai", "anthropic"])
@pytest.mark.parametrize("raw,expected", [('{"choice": null}', None), ('{"choice": "valid"}', "valid"),
                                        ('{"choice": "unknown"}', "fallback"), ('not json', "fallback")])
def test_hosted_provider_parsing_without_network(provider, raw, expected):
    from types import SimpleNamespace as NS

    model = HostedModel.__new__(HostedModel)
    model.provider = provider
    model.model = "stub"
    model.client = NS(
        chat=NS(completions=NS(create=lambda **kwargs: NS(choices=[NS(message=NS(content=raw))]))),
        messages=NS(create=lambda **kwargs: NS(content=[NS(type="text", text=raw)])),
    )
    assert model.choose({"valid": "Valid", "fallback": "Fallback"}, "synthetic context", "fallback") == expected
