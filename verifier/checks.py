# Checking logic only: no sockets, no clock, no file I/O. Most unit tests target this file.
# Stateless functions; the state they read and update is passed in (owned by Verifier).
#
# RecordResult(sequence_nr, passed, reasons: list[str])   (dataclass)
#   One per checked record, passing records included. reasons is empty on PASS, otherwise
#   e.g. "bad MAC", "bad hash", "seq gap before this record (expected 41)",
#   "spacing 1340 ms, expected 1000 +/- 100 ms", "possible reboot".
#   Problems between records (gaps, spacing) are reported on the record *after* them.
#
# VerifierState (dataclass), kept by Verifier across collections:
#   interval_ms, tolerance, last_seq, last_timestamp_us,
#   seen: seq -> raw record bytes for recent records (bound it to ~500 entries)
#   Needed to spot gaps/reboots between collections and to skip records already checked.
#
# Already-checked records: the prover keeps its records after a collection, so
# collections overlap. A record whose seq is in `seen` with identical raw bytes is
# skipped (no RecordResult). A seq at or below last_seq that is *not* identical to what
# was seen means something else (reboot, tampering) and gets checked and reported.
# Exact rules depend on the team decision: which k records the prover returns, in what order.
#
# Functions:
#   expected_hash(image: bytes, hashed_len: int) -> bytes
#     SHA-256 of image[:hashed_len], padded with 0xFF past the end of the image.
#     Use the record's own hashed_len (older records may predate a parameter change).
#     Cache per hashed_len, since it is the same for every record.
#   check_hmac(record, key) -> bool
#     hmac.compare_digest(HMAC-SHA256(key, record.raw[:48]), record.hmac)
#   check_record(record, key, image) -> list[str]          reasons, empty if OK
#     HMAC first: if it fails, the other fields can't be trusted.
#   check_sequence(record, state) -> list[str]             reasons, empty if OK
#     seq should be last_seq + 1; lower seq and timestamp suggest a reboot (open TODO in
#     formats.md: decide fail vs warning); spacing vs interval_ms +/- tolerance.
#   check_records(records, key, image, state) -> list[RecordResult]
#     Sorts by seq, skips already-checked records, runs the checks above on the rest,
#     updates state. Called by Verifier.collect().
