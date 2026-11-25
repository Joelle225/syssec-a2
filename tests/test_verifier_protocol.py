# Unit tests for verifier/protocol.py (unittest, standard library only).
# Run: python3 -m unittest discover -s tests -p "test_verifier*.py"
#   (keep -p: plain discover would also import test_protocol_py_check.py, which runs on
#    import and fails unless tests/test_record.bin exists)
#
# Tests to write:
#   - Constants match common/erasmus_protocol.h: regex the #define values (magic, version,
#     header size, record offsets, record size) and compare. Guards against Python/C drift.
#   - Header and record pack/parse round-trips.
#   - Byte order: the same known record as tests/test_protocol.c
#     (seq 0x12345678 -> bytes 78 56 34 12, etc.).
#   - parse_header rejects a bad magic or version.
#   - parse_collection_response: count = 0, count = 1, many, and a body length that
#     doesn't match count -> error.
#   - build_set_parameters / build_collection_request produce the expected bytes.
