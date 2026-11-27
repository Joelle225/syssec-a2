# Checking logic only: no sockets, no clock, no file I/O. Most unit tests target this file.
# Stateless functions; the state they read and update is passed in (owned by Verifier).
#
# STUBS ONLY: every function returns a placeholder so the verifier can run end to end.
# Every record currently comes back as FAIL with reason "checks not implemented".
#
# Still to do (see the plan in git history / docs/formats.md):
#   expected_hash   SHA-256 of image[:hashed_len], padded with 0xFF past the image; cache per hashed_len
#   check_hmac      hmac.compare_digest(HMAC-SHA256(key, record.raw[:48]), record.hmac)
#   check_record    HMAC first; if it fails the other fields can't be trusted
#   check_sequence  seq == last_seq + 1, reboot detection, spacing vs interval_ms +/- tolerance
#   check_records   sort by seq, skip records already seen with identical bytes, update state


class RecordResult:
    def __init__(self, sequence_nr, passed, reasons=None):
        self.sequence_nr = sequence_nr
        self.passed = passed
        self.reasons = reasons if reasons is not None else []  # empty on PASS


class VerifierState:
    """Kept by Verifier across collections."""

    def __init__(self, interval_ms=1000, tolerance=0.10):
        self.interval_ms = interval_ms
        self.tolerance = tolerance
        self.last_seq = None
        self.last_timestamp_us = None
        self.seen = {}  # seq -> raw record bytes for recent records


def expected_hash(image, hashed_len):
    return bytes(32)  # placeholder


def check_hmac(record, key):
    return False  # placeholder


def check_record(record, key, image):
    return ["checks not implemented"]  # placeholder


def check_sequence(record, state):
    return []  # placeholder


def check_records(records, key, image, state):
    results = []
    for record in sorted(records, key=lambda r: r.sequence_nr):
        reasons = check_record(record, key, image) + check_sequence(record, state)
        results.append(RecordResult(record.sequence_nr, len(reasons) == 0, reasons))
    return results
