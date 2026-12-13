"""Example AGENT submission: a program (no AI) that decides each year from the observation alone.

    python -m palimpsest.evaluate agent --agent examples.agent_submission:Cautious

An AI model is submitted the same way: either through the built-in OpenAI-compatible adapter (`--agent llm`) or as
a class whose `act` calls the model. The observation and action formats are in palimpsest/agents.py.
"""


class Cautious:
    def act(self, obs):
        # ML-KEM from the start; once anything is announced, move new and stored data to the hybrid
        if obs["advisories"]:
            return {"new_records_kem": "x-wing-combiner", "rewrap_to": "x-wing-combiner",
                    "rewrap_count": obs["capacity_per_year"], "rationale": "a break is announced"}
        return {"new_records_kem": "ml-kem-768", "rewrap_to": None, "rewrap_count": 0}
