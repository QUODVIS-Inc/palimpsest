"""Example protocol-track submission: post-quantum key exchange with a short certificate chain, and no fallback.

    python -m palimpsest.evaluate config --track protocol --plugin examples.protocol_submission:ShortChain
"""
from palimpsest.protocol import HandshakeConfig

ShortChain = HandshakeConfig(
    "example-short-chain", kem="x-wing-combiner", leaf_sig="ml-dsa-65", ca_sig="ml-dsa-65", chain=1,
    description="Full post-quantum with a single certificate (no intermediate): the chain is what makes a "
                "post-quantum handshake large, so sending one certificate instead of two is the cheapest saving.")
