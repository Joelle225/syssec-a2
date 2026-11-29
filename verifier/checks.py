class RecordResult:
    def __init__(self, sequence_nr, passed, reasons=None):
        self.sequence_nr = sequence_nr
        self.passed = passed
        self.reasons = reasons if reasons is not None else []  # empty on PASS

class VerifierState:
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
