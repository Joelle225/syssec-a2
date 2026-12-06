# Unit tests for verifier/protocol.py (unittest).
# Run: python3 -m unittest discover -s tests -p "test_verifier*.py"
#   (keep -p: plain discover would also import test_protocol_py_check.py, which runs on
#    import and fails unless tests/test_record.bin exists)
#
# Tests to write:
#   - Constants match common/erasmus_protocol.h: regex the #define values (magic, version,
#     header size, record offsets, record size) and compare. Guards against Python/C drift.
#   - Record.sizeof() == RECORD_SIZE; Message build/parse round-trips per message type.
#   - Byte order: the same known record as tests/test_protocol.c
#     (seq 0x12345678 -> bytes 78 56 34 12, etc.); record.raw is the 80 input bytes.
#   - Message.parse rejects a bad magic or version (construct ConstError).
#   - COLLECTION_RESPONSE: count = 0, count = 1, many, and a body_len that doesn't
#     match count -> ConstructError.
#   - Message.build of SET_PARAMETERS / COLLECTION_REQUEST produces the expected bytes.
