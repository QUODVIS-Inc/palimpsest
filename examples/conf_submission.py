"""Example confidentiality-track SCHEME submission: ML-KEM for new records from year 0, and re-wrap everything to
the hybrid as soon as any break is announced.

    python -m palimpsest.evaluate scheme --track confidentiality --plugin examples.conf_submission:MlKemThenHybrid
"""
from palimpsest.conf import MLKEM, X25519, XWING, ConfScheme


class MlKemThenHybrid(ConfScheme):
    name = "example_mlkem_then_hybrid"
    kem = MLKEM

    def kem_for_new(self, year):
        warned = self.sc.kem_learned(MLKEM, year) or self.sc.kem_learned(X25519, year)
        return XWING if warned else MLKEM

    def step(self, year):
        if self.sc.kem_learned(MLKEM, year) or self.sc.kem_learned(X25519, year):
            self.rewrap(year, XWING)
