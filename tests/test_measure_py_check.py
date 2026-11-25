import struct
import hashlib
import hmac

RECORD_FORMAT = '<IIQ32s32s'  # Should match formats.md. Little-endian: uint32, uint32, uint64, 32 bytes, 32 bytes
RECORD_SIZE = 80  # Total size of the record in bytes
HMAC_INPUT_LENGTH = 48
TEST_KEY = bytes(range(32))
BUFFER = bytes((i * 31 + 7) & 0xFF for i in range(70000))
EXPECTED_LENGTHS = list(range(1, 131)) + [4096, 65537]

with open('tests/test_measure.bin', 'rb') as f:
    data = f.read()
assert len(data) == RECORD_SIZE * len(EXPECTED_LENGTHS), f"Unexpected file size {len(data)}"


for i, expected_len in enumerate(EXPECTED_LENGTHS):
    raw = data[i * RECORD_SIZE:(i + 1) * RECORD_SIZE]
    seq_nr, hashed_len, timestamp, record_hash, record_hmac = struct.unpack(RECORD_FORMAT, raw)

    assert seq_nr == i, f"record {i}: seq_nr {seq_nr}"
    assert hashed_len == expected_len, f"record {i}: hashed_len {hashed_len}"
    assert timestamp == 1000000 * i + 12345, f"record {i}: timestamp {timestamp}"
    assert record_hash == hashlib.sha256(BUFFER[:hashed_len]).digest(), f"record {i}: wrong hash"

    expected_hmac = hmac.new(TEST_KEY, raw[:HMAC_INPUT_LENGTH], hashlib.sha256).digest()
    assert hmac.compare_digest(record_hmac, expected_hmac), f"record {i}: wrong HMAC"

print(f"All {len(EXPECTED_LENGTHS)} records verified. Python agrees with erasmus_measure().")