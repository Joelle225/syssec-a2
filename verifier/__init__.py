# ERASMUS verifier package (host side, Python standard library only).
# Use: from verifier import Verifier
# Optional command line: python3 -m verifier --host <prover-ip> --image <flashed firmware .bin>

from .verifier import CollectionResult, Verifier

__all__ = ["Verifier", "CollectionResult"]
