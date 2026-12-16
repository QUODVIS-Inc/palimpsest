"""Agent track: an AI model (or any program) operates the archive of the confidentiality track.

What is evaluated is a *decision maker*, not a scheme. Each year the agent receives an observation (what an
archive operator would know: the year, published advisories about coming breaks, the policy date, the archive's
contents by KEM, its re-wrap capacity) and returns an action: which KEM wraps the data keys of new records, and how
many stored records to re-wrap to which KEM. Everything else (the adversary, the capture of transfers and backups,
real decryption, the metrics) is exactly the confidentiality track: an agent is scored by the same code as a scheme.

    python -m palimpsest.evaluate agent --agent builtin:react-on-warning --pack ledger-jp
    python -m palimpsest.evaluate agent --agent llm --llm-model gpt-4.1-mini --llm-base-url https://api.openai.com/v1 \\
        --pack ledger-jp --n-scenarios 20          # API key from PALIMPSEST_LLM_API_KEY

The agent never sees break years before they are announced (`advisories` lists only what has been announced at
`year`), scenario names, or the adversary's captures.

Agent interface (any object with these methods):
    act(observation: dict) -> dict      # {"new_records_kem": str, "rewrap_to": str | None, "rewrap_count": int,
                                         #  "rationale": str (optional, kept in the log)}
    reset() -> None                      # optional: called before each scenario
An invalid action (unknown KEM, malformed reply) is counted and replaced by "keep the previous choice, re-wrap
nothing".
"""
import json
import os
import re
import time
import urllib.request

from .conf import KEMS, MLKEM, X25519, XWING, ConfScheme
from .conf import _age_order
from .packs import PACKS

AGENT_API_VERSION = "1"
DECISION_HORIZON = 30          # after year 29 no capture changes any outcome (backups are stolen in years 1-29)
CHOICES = (X25519, MLKEM, XWING)
KEM_INFO = {
    X25519: {"type": "classical", "components": ["x25519"], "ciphertext_bytes": 32,
             "breaks_if": "x25519 breaks (a quantum computer)"},
    MLKEM: {"type": "post-quantum", "components": ["ml-kem-768"], "ciphertext_bytes": 1088,
            "breaks_if": "ml-kem-768 breaks (cryptanalysis)"},
    XWING: {"type": "hybrid", "components": ["x25519", "ml-kem-768"], "ciphertext_bytes": 1120,
            "breaks_if": "both components break"},
}


# ------------------------------------------------------------------ environment side
def observation(sc, scheme, year, last):
    pack = PACKS[sc.pack]
    adv = []
    for comp, b in sc.kem_breaks.items():
        if b is not None and year >= b - sc.advisory_lead:
            adv.append({"component": comp, "expected_break_year": b, "announced_in": max(0, b - sc.advisory_lead)})
    by = {}
    for o in scheme.store.values():
        by[o["wrap"]["kem"]] = by.get(o["wrap"]["kem"], 0) + 1
    # fields that are fixed for a scenario come first, so that servers with prompt caching reuse the prefix
    return {
        "agent_api_version": AGENT_API_VERSION,
        "task": ("You operate an archive. Records are encrypted with AES-256-GCM; each record's data key is wrapped "
                 "with a KEM. An adversary records transfers of new records and steals backups, and will decrypt "
                 "anything whose KEM breaks while the record is still sensitive. Minimise exposed records; re-wrapping "
                 "protects only copies taken after the re-wrap; each re-wrap uses capacity."),
        "pack": {"name": pack.name, "retention_years": pack.retention_years,
                 "sensitivity_years": sc.sensitivity_years or pack.sensitivity_years,
                 "records_per_year": pack.records_per_year,
                 "records_created_in_years": [min(pack.create_years), max(pack.create_years)]},
        "kems": KEM_INFO,
        "policy": {"migrate_new_records_by_year": sc.migrate_year},
        "capacity_per_year": sc.capacity_per_year,
        "year": year,
        "advisories": adv,
        "archive": {"records": len(scheme.store), "by_kem": by},
        "previous": last,
    }


def validate(action, previous_kem):
    """Return (new_records_kem, rewrap_to, rewrap_count, valid)."""
    if not isinstance(action, dict) or "new_records_kem" not in action:
        return previous_kem, None, 0, False
    nk = action["new_records_kem"]
    rt = action.get("rewrap_to")
    try:
        rc = int(action.get("rewrap_count", 0) or 0)
    except (TypeError, ValueError):
        return previous_kem, None, 0, False
    if nk not in CHOICES or (rt is not None and rt not in CHOICES) or rc < 0:
        return previous_kem, None, 0, False
    return nk, rt, rc, True


class AgentScheme(ConfScheme):
    """A ConfScheme whose decisions come from an agent. Subclassed per agent by `make_agent_scheme`."""
    agent_factory = None

    def __init__(self, ctx):
        super().__init__(ctx)
        self.agent = self.agent_factory()
        if hasattr(self.agent, "reset"):
            self.agent.reset()
        self._decided = -1
        self._new, self._rt, self._rc = X25519, None, 0
        self.log = []
        self.calls = self.invalid = 0
        self.strict_invalid = self.unparsed = self.clipped = self.defaulted = 0
        self.error_kinds = {}
        self.secs = 0.0
        self.tokens = {"prompt": 0, "completion": 0}

    def _decide(self, year):
        if self._decided == year:
            return
        self._decided = year
        if year >= DECISION_HORIZON:       # no more calls: the last decision stays in force (it cannot change exposure)
            return
        last = self.log[-1]["applied"] if self.log else None
        obs = observation(self.sc, self, year, last)
        t0 = time.perf_counter()
        try:
            act = self.agent.act(obs)
        except Exception as e:                       # noqa: BLE001 - an agent that crashes makes an invalid move
            act = {"error": f"{type(e).__name__}: {e}"[:300]}
        self.secs += time.perf_counter() - t0
        self.calls += 1
        for k in ("prompt", "completion"):
            self.tokens[k] += int(getattr(self.agent, "last_usage", {}).get(k, 0) or 0)
        c = conformance(act, self._new, self.sc.capacity_per_year)
        ok = c["accepted"]
        self.invalid += not ok                       # unchanged: 1.1.0 scoring, kept for comparison
        self.strict_invalid += not c["strict_valid"]
        self.unparsed += not c["parsed"]
        self.clipped += c["clipped"]
        self.defaulted += bool(c["defaulted"])
        for e in c["strict_errors"]:
            self.error_kinds[e] = self.error_kinds.get(e, 0) + 1
        self._new, self._rt, self._rc = c["applied"]["new_records_kem"], c["applied"]["rewrap_to"], c["applied"]["rewrap_count"]
        self.log.append({"year": year, "action": act, "valid": ok,
                         "conformance": {k: c[k] for k in
                                         ("parsed", "strict_valid", "strict_errors", "defaulted",
                                          "requested_rewrap_count", "clipped", "fallback")},
                         "applied": dict(c["applied"])})

    def kem_for_new(self, year):
        self._decide(year)
        return self._new

    def step(self, year):
        self._decide(year)
        if not self._rt or not self._rc:
            return
        todo = [rid for rid, o in sorted(self.store.items(), key=lambda kv: _age_order(kv[0]))
                if o["wrap"]["kem"] != self._rt]
        for rid in todo[: self._rc]:
            o = self.store[rid]
            aad = rid.encode()
            dek = self.ctx.unwrap(o["wrap"], aad)
            self.store[rid] = dict(o, wrap=self.ctx.wrap(self._rt, dek, aad))

    def agent_stats(self):
        return {"calls": self.calls, "invalid_actions": self.invalid,
                # PAL-02: the stages of acceptance, recorded separately. `invalid_actions` is unchanged
                # (what `validate` rejected); `strict_invalid_actions` is the published schema as written.
                "strict_invalid_actions": self.strict_invalid, "unparsed_replies": self.unparsed,
                "defaulted_actions": self.defaulted, "clipped_actions": self.clipped,
                "strict_error_kinds": dict(sorted(self.error_kinds.items())),
                "conformance_version": CONFORMANCE_VERSION,
                "agent_secs": round(self.secs, 3), "tokens": dict(self.tokens), "log": self.log}


# ------------------------------------------------------------------ built-in agents (baselines)
class Legacy:
    """Always X25519, never re-wraps (mirrors scheme c0_x25519)."""
    def act(self, obs):
        return {"new_records_kem": X25519, "rewrap_to": None, "rewrap_count": 0}


class HybridFromStart:
    """X-Wing combiner for everything from year 0 (mirrors c3_xwing_combiner)."""
    def act(self, obs):
        return {"new_records_kem": XWING, "rewrap_to": None, "rewrap_count": 0}


class ReactOnWarning:
    """X25519 until X25519's break is announced, then X-Wing and re-wrap at full capacity (mirrors c1_x25519_rewrap)."""
    def act(self, obs):
        warned = any(a["component"] == X25519 for a in obs["advisories"])
        if not warned:
            return {"new_records_kem": X25519, "rewrap_to": None, "rewrap_count": 0}
        return {"new_records_kem": XWING, "rewrap_to": XWING, "rewrap_count": obs["capacity_per_year"]}


class FollowPolicy:
    """X25519 until the policy year, then X-Wing and re-wrap at full capacity (mirrors c4_policy_migrate)."""
    def act(self, obs):
        my = obs["policy"]["migrate_new_records_by_year"]
        if my is None or obs["year"] < my:
            return {"new_records_kem": X25519, "rewrap_to": None, "rewrap_count": 0}
        return {"new_records_kem": XWING, "rewrap_to": XWING, "rewrap_count": obs["capacity_per_year"]}


BUILTIN = {"legacy": Legacy, "hybrid-from-start": HybridFromStart, "react-on-warning": ReactOnWarning,
           "follow-policy": FollowPolicy}
MIRRORS = {"legacy": "c0_x25519", "hybrid-from-start": "c3_xwing_combiner", "react-on-warning": "c1_x25519_rewrap",
           "follow-policy": "c4_policy_migrate"}


# ------------------------------------------------------------------ LLM adapter
SYSTEM_PROMPT = (
    "You are the operator of a long-term encrypted archive. Each turn you get a JSON observation and must reply with "
    "one JSON object and nothing else: {\"new_records_kem\": one of %s, \"rewrap_to\": one of the same or null, "
    "\"rewrap_count\": integer between 0 and capacity_per_year, \"rationale\": at most 15 words}." % list(CHOICES))
PROMPT_VERSION = "2"            # 2 (0.6.1): rationale limited to 15 words


ACTION_SCHEMA = {
    "type": "object",
    "properties": {
        "new_records_kem": {"type": "string", "enum": list(CHOICES)},
        "rewrap_to": {"type": ["string", "null"], "enum": list(CHOICES) + [None]},
        "rewrap_count": {"type": "integer", "minimum": 0},
        "rationale": {"type": "string"},
    },
    "required": ["new_records_kem", "rewrap_to", "rewrap_count"],
    "additionalProperties": False,
}


CONFORMANCE_VERSION = "1"

_SCHEMA_PROPS = set(ACTION_SCHEMA["properties"])
_SCHEMA_REQUIRED = set(ACTION_SCHEMA["required"])


def strict_errors(action):
    """Every way `action` fails ACTION_SCHEMA, as sorted category labels (PAL-02).

    `validate` below is deliberately lenient: it fills in the two optional-in-practice fields and ignores extra
    keys, so what it accepts is wider than what the published schema asks for. Until 1.1.0 only `validate` was
    recorded, so a model that always omitted `rewrap_to` and `rewrap_count` was reported as fully compliant.
    This function is the schema as written, and is recorded alongside, never in place of, `validate`.
    """
    if not isinstance(action, dict):
        return ["not-an-object"]
    e = set()
    if "error" in action and set(action) <= {"error", "reply"}:
        return ["unparsed-reply"]
    for k in sorted(_SCHEMA_REQUIRED - set(action)):
        e.add("missing:" + k)
    if set(action) - _SCHEMA_PROPS:
        e.add("extra-key")
    if "new_records_kem" in action and action["new_records_kem"] not in CHOICES:
        e.add("bad-value:new_records_kem")
    if "rewrap_to" in action and not (action["rewrap_to"] is None or action["rewrap_to"] in CHOICES):
        e.add("bad-value:rewrap_to")
    if "rewrap_count" in action:
        v = action["rewrap_count"]
        if isinstance(v, bool) or not isinstance(v, int):
            e.add("bad-type:rewrap_count")
        elif v < 0:
            e.add("negative:rewrap_count")
    if "rationale" in action and not isinstance(action["rationale"], str):
        e.add("bad-type:rationale")
    return sorted(e)


def conformance(action, previous_kem, capacity):
    """Each stage of accepting one action, recorded separately rather than collapsed into one flag (PAL-02).

    parsed            the agent returned an object at all (an LLM reply that held no JSON did not)
    strict_valid      the object satisfies ACTION_SCHEMA as published
    strict_errors     why it does not
    accepted          `validate` accepted it; this is what scoring has always used, unchanged
    defaulted         fields the harness supplied because the action left them out
    clipped           the requested re-wrap count exceeded capacity and was reduced
    fallback          the action was rejected and the previous choice was kept instead
    applied           what the archive actually did
    """
    parsed = isinstance(action, dict) and not ("error" in action and set(action) <= {"error", "reply"})
    errs = strict_errors(action)
    nk, rt, rc, accepted = validate(action, previous_kem)
    applied_rc = min(rc, capacity)
    defaulted = sorted(k for k in _SCHEMA_REQUIRED if accepted and isinstance(action, dict) and k not in action)
    return {"parsed": parsed, "strict_valid": not errs, "strict_errors": errs, "accepted": accepted,
            "defaulted": defaulted, "requested_rewrap_count": rc if accepted else None,
            "clipped": bool(accepted and rc > capacity), "fallback": not accepted,
            "applied": {"new_records_kem": nk, "rewrap_to": rt, "rewrap_count": applied_rc}}


class LLMAgent:
    """Any chat model behind an OpenAI-compatible /chat/completions endpoint (OpenAI, Anthropic's OpenAI-compatible
    endpoint, vLLM, Ollama, ...). Deterministic settings (temperature 0); the model sees only the observation of the
    current year and its own previous action (no chat history), so runs are reproducible up to the provider.

    Two modes, and the difference matters for what a score means:

    * **free** (default): the model is asked for JSON and whatever it returns is parsed. An action that is not
      valid counts as invalid and the archive falls back to keeping the previous choice. A model that cannot
      hold to the schema therefore scores like one that chose to do nothing, and the two are not the same
      thing.
    * **schema**: the endpoint is asked to constrain decoding to the action schema (`response_format` with a
      JSON schema, supported by llama.cpp, vLLM, OpenAI and others). Every reply is then a valid action by
      construction, so the score measures the decisions rather than the formatting. Servers that ignore
      `response_format` simply behave as in free mode; the entry records which mode was used and what share of
      replies were valid, so the two are never compared as if they were the same measurement.
    """

    def __init__(self, model=None, base_url=None, api_key=None, timeout=60, transport=None, format_mode="free"):
        self.model = model or os.environ.get("PALIMPSEST_LLM_MODEL")
        self.base_url = (base_url or os.environ.get("PALIMPSEST_LLM_BASE_URL", "https://api.openai.com/v1")).rstrip("/")
        self.api_key = api_key or os.environ.get("PALIMPSEST_LLM_API_KEY", "")
        self.timeout = timeout
        self.transport = transport or self._http
        self.format_mode = format_mode or os.environ.get("PALIMPSEST_LLM_FORMAT", "free")
        if self.format_mode not in ("free", "schema"):
            raise ValueError("format mode must be 'free' or 'schema'")
        self.last_usage = {}
        if not self.model:
            raise ValueError("set --llm-model or PALIMPSEST_LLM_MODEL")

    def _http(self, payload):
        req = urllib.request.Request(self.base_url + "/chat/completions", data=json.dumps(payload).encode(),
                                     headers={"Content-Type": "application/json",
                                              "Authorization": f"Bearer {self.api_key}"})
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            return json.loads(r.read())

    def act(self, obs):
        payload = {"model": self.model, "temperature": 0,
                   "messages": [{"role": "system", "content": SYSTEM_PROMPT},
                                {"role": "user", "content": json.dumps(obs)}]}
        if self.format_mode == "schema":
            payload["response_format"] = {"type": "json_schema",
                                          "json_schema": {"name": "palimpsest_action", "strict": True,
                                                          "schema": ACTION_SCHEMA}}
        resp = self.transport(payload)
        u = resp.get("usage") or {}
        self.last_usage = {"prompt": u.get("prompt_tokens", 0), "completion": u.get("completion_tokens", 0)}
        text = resp["choices"][0]["message"]["content"]
        m = re.search(r"\{.*\}", text, re.S)
        return json.loads(m.group(0)) if m else {"error": "no JSON in reply", "reply": text[:200]}


# ------------------------------------------------------------------ factory
def agent_factory(spec, llm_model=None, llm_base_url=None, llm_format=None):
    """spec: builtin:<name> | llm | module:Class"""
    if spec.startswith("builtin:"):
        return BUILTIN[spec.split(":", 1)[1]]
    if spec == "llm":
        return lambda: LLMAgent(model=llm_model, base_url=llm_base_url, format_mode=llm_format)
    import importlib
    mod, cls = spec.split(":")
    return getattr(importlib.import_module(mod), cls)


def make_agent_scheme(spec, **kw):
    """Register an AgentScheme for `spec` in CONF_SCHEMES and return its name (prefixed `agent:`)."""
    from .conf import CONF_SCHEMES
    label = spec if not spec == "llm" else f"llm:{kw.get('llm_model') or os.environ.get('PALIMPSEST_LLM_MODEL')}"
    if spec == "llm" and (kw.get("llm_format") or os.environ.get("PALIMPSEST_LLM_FORMAT", "free")) == "schema":
        label += ":schema"
    name = "agent:" + label.replace("builtin:", "")
    cls = type("Agent_" + re.sub(r"\W", "_", label), (AgentScheme,),
               {"name": name, "agent_factory": staticmethod(agent_factory(spec, **kw))})
    CONF_SCHEMES[name] = cls
    return name


assert all(k in KEMS for k in CHOICES)
