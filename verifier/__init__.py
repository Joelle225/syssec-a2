# ERASMUS verifier package (host side, Python).
# Verifier runs through the test_framework/core.py.
# Use: from verifier import Verifier
# Optional command line: python3 -m verifier --image <flashed firmware .bin>

from .verifier import CollectionRes, Verifier

__all__ = ["Verifier", "CollectionRes"]
