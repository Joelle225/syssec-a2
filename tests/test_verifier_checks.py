# Unit tests for verifier/checks.py (unittest).
# Run: python3 -m unittest discover -s tests -p "test_verifier*.py"
#
# Helper: make_records(n, image, key, hashed_len, interval_ms, start_seq=0)
#   builds valid signed records in the test itself (hashlib/hmac) so tests can
#   then break one field at a time.
#
# Tests to write:
#   - expected_hash: hashed_len < len(image), == len(image), inside the last 4 KB sector (0x00 fill),
#     past that sector (0xFF); compare against tools/reference_measure.measure().
#   - All-valid batch -> no findings.
#   - Flip one HMAC byte -> bad_hmac for that seq only.
#   - Valid HMAC but wrong hash (a "malware" image) -> bad_hash.
#   - Missing seq inside one batch -> seq_gap.
#   - Gap between two collections (uses VerifierState) -> seq_gap.
#   - seq and timestamp reset to low values -> reboot.
#   - Timestamp spacing outside tolerance -> timing; jitter inside tolerance -> nothing.
#   - Empty batch -> no findings, state unchanged.
