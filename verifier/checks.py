import hashlib
import hmac
from functools import lru_cache

from .protocol import HMAC_INPUT_LENGTH
from tools.reference_measure import flash_contents  # same flash layout as Bernardo's reference tool

SEEN_WINDOW = 500  # the Pico keeps this many records before overwriting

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

# Run SHA-256 algo on the flashed code but only for hashed_len bytes
# image is the raw firmware; past its end the flash reads 0x00 up to the end of the last
# 4 KB sector and 0xFF after that (see flash_contents in tools/reference_measure.py)
@lru_cache(maxsize=8)  # same (image, hashed_len) for every record, so only hash once
def calc_expected_hash(image, hashed_len):
    return hashlib.sha256(flash_contents(image, hashed_len)).digest()

# HMAC-SHA256 with the shared key over seq || hashed_len || timestamp || hash (= the first 48 raw bytes)
def verify_hmac(record, key):
    mac = hmac.new(key, record.raw[:HMAC_INPUT_LENGTH], hashlib.sha256).digest()
    return hmac.compare_digest(mac, record.hmac)  # constant-time compare

# Checks that only need the record itself: is it authentic, and does it attest the right firmware
def check_record(record, key, image):
    if not verify_hmac(record, key):
        return ["bad_hmac"]  # forged/tampered: none of its fields can be trusted, so stop here
    if not hmac.compare_digest(record.hash, calc_expected_hash(image, record.hashed_len)):
        return ["bad_hash"]  # authentic record, but the flash contents differ from our image
    return []

# Checks of a record against the ones before it: missing records, reboots and measurement timing.
# Assumes records arrive sorted by sequence_nr and only authentic (good HMAC) records are passed in.
def check_full_sequence(record, state):
    reasons = []
    seq, ts = record.sequence_nr, record.timestamp_micsec

    if state.last_seq is not None:
        if seq <= state.last_seq:
            # Counter went back (identical copies of checked records are filtered out before this).
            # If the boot clock went back too, the Pico rebooted. If not, seq and time disagree,
            # which an honest prover never produces
            if ts < state.last_timestamp_us:
                reasons.append("reboot")
                state.seen.clear()  # old seq numbers mean nothing anymore
            else:
                reasons.append("seq_conflict")
                return reasons  # don't let this record move our state backwards
        else:
            steps = seq - state.last_seq  # 1 if nothing is missing
            if steps > 1:
                reasons.append("seq_gap")
            # timestamps should be steps * interval apart, within tolerance (a fraction of the interval)
            expected_us = steps * state.interval_ms * 1000
            if abs((ts - state.last_timestamp_us) - expected_us) > state.tolerance * state.interval_ms * 1000:
                reasons.append("timing")

    state.last_seq, state.last_timestamp_us = seq, ts
    state.seen[seq] = record.raw
    for old in [s for s in state.seen if s < seq - 2 * SEEN_WINDOW]:  # keep memory bounded
        del state.seen[old]
    return reasons

def check_all_records(recs, key, image, state):
    results = []
    sorted_recs = sorted(recs, key=lambda r: r.sequence_nr)
    for r in sorted_recs:
        if state.seen.get(r.sequence_nr) == r.raw:
            continue  # byte-identical to a record we already checked in an earlier collection
        reasons = check_record(r, key, image)
        if "bad_hmac" not in reasons:  # never update sequence state from a forged record
            reasons += check_full_sequence(r, state)
        results.append(RecordResult(r.sequence_nr, len(reasons) == 0, reasons))
    return results
