# Checking logic only: no sockets, no clock, no file I/O. Most unit tests target this file.
#
# Finding(kind, sequence_nr, detail)
#   kind e.g. "bad_hmac", "bad_hash", "seq_gap", "reboot", "timing", "duplicate"
#   Return findings instead of printing/raising, so the testing framework and the
#   analysis code (SQ4 detection rate) can use them directly.
#
# VerifierState (dataclass), kept across collections:
#   last_seq, last_timestamp_us, expected interval_ms, timing tolerance
#   Needed to spot gaps and reboots *between* collections, not just within one.
#
# Functions:
#   expected_hash(image: bytes, hashed_len: int) -> bytes
#     SHA-256 of image[:hashed_len], padded with 0xFF past the end of the image.
#     Cache per hashed_len, since it is the same for every record.
#   check_hmac(record, key) -> bool
#     hmac.compare_digest(HMAC-SHA256(key, record.raw[:48]), record.hmac)
#   check_record(record, key, image) -> list[Finding]
#     HMAC first: if it fails, the other fields can't be trusted.
#   check_sequence(records, state) -> list[Finding]
#     seq should go up by exactly 1; a lower seq plus a lower timestamp suggests a reboot
#     (open TODO in formats.md); spacing between timestamps vs interval_ms +/- tolerance.
#   check_records(records, key, image, state) -> list[Finding]
#     runs all of the above and updates state.
#
# Depends on team decisions: which k records the prover returns and in what order.
