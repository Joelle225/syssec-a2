# Wire format from docs/formats.md. No sockets, no checking logic.
# Write this separately from prover/fake_prover.py (don't copy it), so each can catch the other's mistakes.
#
# Constants (must match common/erasmus_protocol.h; tests/test_verifier_protocol.py checks this):
#   MAGIC = 0x1092, VERSION = 1, PORT = 4242
#   HEADER_FORMAT = "<HBBH"        magic, version, type, body_len   (6 bytes)
#   RECORD_FORMAT = "<IIQ32s32s"   seq, hashed_len, timestamp_us, hash, hmac   (80 bytes)
#   HMAC_INPUT_LENGTH = 48
#   Message types 1-7 and error codes 1-4 (IntEnum works well)
#
# Data classes:
#   Header(magic, version, type, body_len)
#   Record(sequence_nr, hashed_len, timestamp_micsec, hash, hmac, raw)
#     keep `raw` (the 80 bytes): the HMAC is computed over raw[:48]
#
# Functions:
#   load_key(path=<repo>/hmac_key.hex) -> bytes
#   parse_header(data: bytes) -> Header        (raise on bad magic/version)
#   build_message(msg_type, body=b"") -> bytes
#   build_collection_request(k) -> bytes       body "<H"
#   build_set_parameters(hashed_len, interval_ms) -> bytes   body "<II"
#   parse_record(data: bytes) -> Record
#   parse_collection_response(body: bytes) -> list[Record]
#     body "<H" count + count * 80 bytes; raise if len(body) != 2 + 80 * count
#   parse_error(body: bytes) -> error code     body "<B"
