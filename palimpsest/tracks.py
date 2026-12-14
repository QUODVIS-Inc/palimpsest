"""What can be submitted to Palimpsest, and where each kind is ranked.

Adding a track means adding entries here: the registry is what the README table, `CONTRIBUTING.md` and the
report cards are generated from, so a new kind cannot quietly end up on another kind's leaderboard. A submission
is only ever compared with others of its own kind.
"""
from .core import Kind, register_kind

TRACKS = {
    "integrity": "Can a third party still accept genuine records and reject forged or rewritten ones, after the "
                 "signature algorithms break?",
    "confidentiality": "Does ciphertext recorded today stay secret while the content is sensitive, after the key "
                       "encapsulation breaks? (harvest now, decrypt later)",
    "protocol": "Does a post-quantum handshake still complete over a degraded network, and does it stay "
                "post-quantum rather than falling back?",
}

SCHEME_INTEGRITY = register_kind(Kind(
    "scheme", "integrity",
    what="Code that is the archive's behaviour: how records are signed, renewed and verified.",
    interface="palimpsest.api (sign, renew, verify)",
    command="python -m palimpsest.evaluate scheme --track integrity --plugin mod:Class",
    leaderboard="STRESS_INTEGRITY.md"))

SCHEME_CONF = register_kind(Kind(
    "scheme", "confidentiality",
    what="Code that is the archive's behaviour: which KEM wraps new records, when stored records are re-wrapped.",
    interface="palimpsest.conf.ConfScheme",
    command="python -m palimpsest.evaluate scheme --track confidentiality --plugin mod:Class --pack PACK",
    leaderboard="STRESS.md"))

AGENT_CONF = register_kind(Kind(
    "agent", "confidentiality",
    what="A decision maker that operates an archive year by year: an AI model, a rule engine, a runbook as code.",
    interface="act(observation) -> action (palimpsest/agents.py)",
    command="python -m palimpsest.evaluate agent --agent llm --llm-model MODEL --pack PACK",
    leaderboard="LEADERBOARD_AGENTS.md"))

CONFIG_PROTOCOL = register_kind(Kind(
    "config", "protocol",
    what="A handshake configuration: which key exchange and certificate algorithms, and what the peer does when "
         "they are not supported.",
    interface="palimpsest.protocol.HandshakeConfig",
    command="python -m palimpsest.evaluate config --track protocol --plugin mod:Class",
    leaderboard="STRESS_PROTOCOL.md"))


def table():
    """The rows of the 'what to submit' table, in a fixed order."""
    return [(k.name, k.track, k.what, k.interface, k.command, k.leaderboard)
            for k in (SCHEME_INTEGRITY, SCHEME_CONF, AGENT_CONF, CONFIG_PROTOCOL)]
