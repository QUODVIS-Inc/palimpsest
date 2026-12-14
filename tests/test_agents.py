"""Agent track: scripted agents must reproduce the schemes they mirror exactly, invalid actions must be contained,
the LLM adapter must work with any OpenAI-compatible reply, and the agent must never see unannounced breaks."""
import json

import pytest

from palimpsest import agents, conf
from palimpsest.agents import MIRRORS, LLMAgent, make_agent_scheme, observation, validate

SCS = conf.generate("ledger-jp", 2026, 8)


def _key(c):
    m = c["metrics"]
    return (m["exposed_share"], m["exposed_transit"], m["exposed_backup"], m["owner_availability"], m["final_kems"])


@pytest.mark.parametrize("builtin", sorted(MIRRORS))
def test_builtin_agents_mirror_schemes(builtin):
    name = make_agent_scheme("builtin:" + builtin)
    for sc in SCS:
        a, s = conf.run_one(sc, name), conf.run_one(sc, MIRRORS[builtin])
        assert _key(a) == _key(s), (builtin, sc.name)
        assert a["agent"]["invalid_actions"] == 0 and a["agent"]["calls"] == agents.DECISION_HORIZON


def test_validate():
    assert validate({"new_records_kem": "ml-kem-768", "rewrap_to": None, "rewrap_count": 0}, "x25519")[3]
    for bad in (None, "x", {}, {"error": "boom"}, {"new_records_kem": "rsa"},
                {"new_records_kem": "x25519", "rewrap_to": "nope"}, {"new_records_kem": "x25519", "rewrap_count": "many"},
                {"new_records_kem": "x25519", "rewrap_count": -1}):
        nk, rt, rc, ok = validate(bad, "x25519")
        assert not ok and nk == "x25519" and rt is None and rc == 0


class Garbage:
    def act(self, obs):
        return "I would migrate now"


class Crashes:
    def act(self, obs):
        raise RuntimeError("boom")


@pytest.mark.parametrize("cls", ["Garbage", "Crashes"])
def test_invalid_agent_is_contained(cls):
    name = make_agent_scheme(f"tests.test_agents:{cls}")
    c = conf.run_one(SCS[0], name)
    assert c["agent"]["invalid_actions"] == c["agent"]["calls"] == agents.DECISION_HORIZON
    # falls back to the initial choice (X25519, no re-wrap): identical to the legacy scheme
    assert _key(c) == _key(conf.run_one(SCS[0], "c0_x25519"))


def test_observation_hides_unannounced_breaks():
    sch = conf.CONF_SCHEMES[make_agent_scheme("builtin:legacy")]
    checked = 0
    for sc in conf.generate("ledger-jp", 2026, 40):
        s = sch(conf.Ctx(sc))
        assert sc.name not in json.dumps(observation(sc, s, 0, None))
        for comp, b in sc.kem_breaks.items():
            if b is None or b - sc.advisory_lead <= 0:
                continue
            obs = observation(sc, s, b - sc.advisory_lead - 1, None)
            assert all(a["component"] != comp for a in obs["advisories"])
            obs = observation(sc, s, b - sc.advisory_lead, None)
            assert any(a["component"] == comp for a in obs["advisories"])
            checked += 1
    assert checked > 5


def test_llm_agent_with_fake_transport():
    seen = []

    def fake(payload):
        seen.append(payload)
        obs = json.loads(payload["messages"][1]["content"])
        kem = "x-wing-combiner" if obs["year"] >= 0 else "x25519"
        return {"choices": [{"message": {"content": "Sure.\n```json\n" + json.dumps(
                    {"new_records_kem": kem, "rewrap_to": None, "rewrap_count": 0, "rationale": "hybrid"}) + "\n```"}}],
                "usage": {"prompt_tokens": 100, "completion_tokens": 10}}

    class Fake(LLMAgent):
        def __init__(self):
            super().__init__(model="fake-model", transport=fake)

    agents.FakeLLM = Fake
    name = make_agent_scheme("palimpsest.agents:FakeLLM")
    c = conf.run_one(SCS[0], name)
    assert c["agent"]["invalid_actions"] == 0
    assert c["agent"]["tokens"] == {"prompt": 100 * agents.DECISION_HORIZON, "completion": 10 * agents.DECISION_HORIZON}
    assert _key(c) == _key(conf.run_one(SCS[0], "c3_xwing_combiner"))
    assert seen[0]["temperature"] == 0 and len(seen[0]["messages"]) == 2


def test_agent_and_scheme_names_never_collide():
    name = make_agent_scheme("builtin:legacy")
    assert name.startswith("agent:") and not any(s.startswith("agent:") for s in
                                                  ("c0_x25519", "c3_xwing_combiner"))


def test_schema_mode_asks_the_endpoint_to_constrain_decoding():
    seen = []

    def fake(payload):
        seen.append(payload)
        return {"choices": [{"message": {"content": json.dumps(
            {"new_records_kem": "x-wing-combiner", "rewrap_to": None, "rewrap_count": 0})}}],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1}}

    free = LLMAgent(model="m", transport=fake)
    strict = LLMAgent(model="m", transport=fake, format_mode="schema")
    free.act({"year": 0})
    strict.act({"year": 0})
    assert "response_format" not in seen[0]
    rf = seen[1]["response_format"]
    assert rf["type"] == "json_schema" and rf["json_schema"]["schema"] is agents.ACTION_SCHEMA
    assert set(agents.ACTION_SCHEMA["required"]) == {"new_records_kem", "rewrap_to", "rewrap_count"}
    assert agents.ACTION_SCHEMA["properties"]["new_records_kem"]["enum"] == list(agents.CHOICES)


def test_the_two_modes_are_never_the_same_entry():
    a = make_agent_scheme("llm", llm_model="m", llm_base_url="http://x/v1")
    b = make_agent_scheme("llm", llm_model="m", llm_base_url="http://x/v1", llm_format="schema")
    assert a != b and b.endswith(":schema")


def test_an_invalid_format_mode_is_refused():
    with pytest.raises(ValueError):
        LLMAgent(model="m", transport=lambda p: {}, format_mode="loose")
