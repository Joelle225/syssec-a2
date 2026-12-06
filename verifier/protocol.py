#####################
##
## Largely depricated since switching from wifi to usb, only `Record`` is in use now!
##
#####################


# ERASMUS message formats as taken from docs/formats.md, declared using construct lib.
# https://pypi.org/project/construct/

from enum import IntEnum
from pathlib import Path

from construct import (
    Bytes, Const, GreedyBytes, Int8ul, Int16ul, Int32ul, Int64ul,
    Peek, Prefixed, PrefixedArray, Struct, Switch, Terminated, this,
)

MAGIC = 0x1092
VERSION = 1

HEADER_SIZE = 6
RECORD_SIZE = 80
HMAC_INPUT_LENGTH = 48  # HMAC covers the first 48 bytes of a record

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

# One measurement record. "raw" is the 80 bytes as received (Peek reads them without consuming),
# kept because the HMAC is checked over raw[:48].
Record = Struct(
    "raw" / Peek(Bytes(RECORD_SIZE)),
    "sequence_nr" / Int32ul,
    "hashed_len" / Int32ul,
    "timestamp_micsec" / Int64ul,
    "hash" / Bytes(32),
    "hmac" / Bytes(32),
)
assert Record.sizeof() == RECORD_SIZE

# Message bodies by type. Terminated rejects bodies that are longer than their type allows.
Body = Switch(this.type, {
    MessageType.COLLECTION_REQUEST: Struct("k" / Int16ul, Terminated),
    MessageType.COLLECTION_RESPONSE: Struct("records" / PrefixedArray(Int16ul, Record), Terminated),
    MessageType.SET_PARAMETERS: Struct("hashed_len" / Int32ul, "interval_ms" / Int32ul, Terminated),
    MessageType.ACKNOWLEDGMENT: Struct(Terminated),
    MessageType.ERROR: Struct("code" / Int8ul, Terminated),
}, default=GreedyBytes)  # ONDEMAND_* and unknown types: raw bytes

# Header alone, to learn body_len before reading the body from the serial port.
Header = Struct(
    "magic" / Const(MAGIC, Int16ul),
    "version" / Const(VERSION, Int8ul),
    "type" / Int8ul,
    "body_len" / Int16ul,
)
assert Header.sizeof() == HEADER_SIZE

# Header + body. Const rejects a bad magic/version; Prefixed fills in and enforces body_len.
Message = Struct(
    "magic" / Const(MAGIC, Int16ul),
    "version" / Const(VERSION, Int8ul),
    "type" / Int8ul,
    "body" / Prefixed(Int16ul, Body),
)

# Loads the HMAC key; accepts plain hex as well as "0x.., 0x.." style.
def load_key(path=KEY_PATH):
    text = Path(path).read_text()
    text = text.replace("0x", "").replace(",", "")
    return bytes.fromhex(text)
