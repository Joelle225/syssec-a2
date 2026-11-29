# Enums and helper methods for the ERASMUS network protocol, mostly copied from common/erasmus_protocol.* 

import struct
from enum import IntEnum
from pathlib import Path

MAGIC = 0x1092
VERSION = 1
PORT = 4242

HEADER_FORMAT = "<HBBH" # magic, version, type, body_len
HEADER_SIZE = 6
RECORD_FORMAT = "<IIQ32s32s" # seq, hashed_len, timestamp_us, hash, hmac
RECORD_SIZE = 80
HMAC_INPUT_LENGTH = 48

KEY_PATH = Path(__file__).resolve().parent.parent / "hmac_key.hex"

class MessageType(IntEnum):
    COLLECTION_REQUEST = 1
    COLLECTION_RESPONSE = 2
    SET_PARAMETERS = 3
    ACKNOWLEDGMENT = 4
    ERROR = 5
    ONDEMAND_REQUEST = 6
    ONDEMAND_RESPONSE = 7

class ErrorCode(IntEnum):
    INVALID_MESSAGE = 1
    INVALID_PARAMETERS = 2
    UNKNOWN_MESSAGE_TYPE = 3
    MESSAGE_BODY_MISMATCH = 4

# Represents the TCP header
class Header:
    def __init__(self, magic, version, type, body_len):
        self.magic = magic
        self.version = version
        self.type = type
        self.body_len = body_len

# Represents a single record from the Pico
class Record:
    def __init__(self, sequence_nr, hashed_len, timestamp_micsec, hash, hmac, raw):
        self.sequence_nr = sequence_nr
        self.hashed_len = hashed_len
        self.timestamp_micsec = timestamp_micsec
        self.hash = hash
        self.hmac = hmac
        self.raw = raw  # the 80 bytes as received, the HMAC is over raw[:48]

# Loads keyfile from a String keypath
def load_key(path=KEY_PATH):
    # Accepts both plain hex ("no 0x...") as well as "0x..." style.
    text = Path(path).read_text()
    text = text.replace("0x", "").replace(",", "")
    return bytes.fromhex(text)

# Parses a header 
def parse_header(data):
    magic, version, msg_type, body_len = struct.unpack(HEADER_FORMAT, data)

    # Check if non-misformed magic and version, if correct, return new header object
    if magic != MAGIC:
        raise ValueError(f"bad magic {magic:#x}")
    if version != VERSION:
        raise ValueError(f"bad version {version}")
    return Header(magic, version, msg_type, body_len)

# Builds a message from type and body content
def build_message(msg_type, body=b""):
    header = struct.pack(HEADER_FORMAT, MAGIC, VERSION, msg_type, len(body))
    return header + body

# Builds collection req querying for k records
def build_collection_request(k):
    return build_message(MessageType.COLLECTION_REQUEST, struct.pack("<H", k))

# Build a parameter set request
def build_set_parameters(hashed_len, interval_ms):
    body = struct.pack("<II", hashed_len, interval_ms)
    return build_message(MessageType.SET_PARAMETERS, body)

# Parses single record
def parse_record(data):
    seq, hashed_len, timestamp, hash, hmac = struct.unpack(RECORD_FORMAT, data)
    data_b = bytes(data) # cast data aas the raw bytes
    return Record(seq, hashed_len, timestamp, hash, hmac, data_b) # Build the record object

# Parses a full collection response into 
def parse_collection_response(body):
    (count,) = struct.unpack("<H", body[:2]) # can return an n-sized tuple, body[:2] is slice of only the records

    if len(body) != 2 + RECORD_SIZE * count: # if malformed query response, raise error
        raise ValueError(f"body is {len(body)} bytes, but expected {2 + RECORD_SIZE * count} for {count} records")

    recs = []
    
    # parse each record individually, return the result
    for i in range(count):
        start = 2 + (i * RECORD_SIZE)
        
        # Slice body fom the start of this record to end
        record_parsed = parse_record(body[start:(start + RECORD_SIZE)])
        recs.append(record_parsed)
    return recs

# Use this to parse error messages transmitted by the Pico
def parse_error(body):
    (code,) = struct.unpack("<B", body) # Can be tuple of size n
    return code
