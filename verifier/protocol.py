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
    Bytes, Int32ul, Int64ul,
    Peek, Struct
)

RECORD_SIZE = 80
HMAC_INPUT_LENGTH = 48  # HMAC covers the first 48 bytes of a record

KEY_PATH = Path(__file__).resolve().parent.parent / "hmac_key.hex"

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

# Loads the HMAC key; accepts plain hex as well as "0x.., 0x.." style.
def load_key(path=KEY_PATH):
    text = Path(path).read_text()
    text = text.replace("0x", "").replace(",", "")
    return bytes.fromhex(text)
