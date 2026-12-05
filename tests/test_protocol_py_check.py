import struct

RECORD_FORMAT = '<IIQ32s32s'  # Should match formats.md. Little-endian: uint32, uint32, uint64, 32 bytes, 32 bytes
RECORD_SIZE = 80  # Total size of the record in bytes

# Retrieve the test record from the output of the C test program
with open('tests/test_record.bin', 'rb') as f:
    data = f.read()
assert len(data) == RECORD_SIZE, f"Expected {RECORD_SIZE} bytes, got {len(data)} bytes"

sequence_nr, hashed_len, timestamp, record_hash, record_hmac = struct.unpack(RECORD_FORMAT, data)
assert sequence_nr == 0x12345678
assert hashed_len == 0x9abcdef0
assert timestamp == 0x1122334455667788
assert record_hash == bytes(range(32))
assert record_hmac == bytes(range(0xA0, 0xC0))

print("All checks passed successfully. Python is in accord with the C test program's output.")
