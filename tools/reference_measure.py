#!/usr/bin/env python3

import argparse
import hashlib
import hmac
import struct
import sys
from pathlib import Path

HMAC_INPUT_FORMAT = '<IIQ32s'

ERASED_FLASH_BYTE = b'\xff'
KEY_SIZE = 32
SWEEP_LENGTHS = [16 * 1024 * 2**i for i in range(6)] 

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_KEY_FILE = REPO_ROOT / 'hmac_key.hex'

FLASH_SECTOR_SIZE = 256 # was 4096, seems like uf2 only 0-pads the last 256 bytes of a page
LAST_SECTOR_FILL_BYTE = b'\x00'


def flash_contents(image, length):
    image_end = len(image)
    sector_end = -(-image_end // FLASH_SECTOR_SIZE) * FLASH_SECTOR_SIZE  # round up to 4 KB
    flash = image + LAST_SECTOR_FILL_BYTE * (sector_end - image_end)

    if length <= len(flash):
        return flash[:length]
    
    return flash + ERASED_FLASH_BYTE * (length - len(flash))


def parse_length(text):
    text = text.strip().upper()
    multiplier = 1

    if text.endswith('K'):
        multiplier, text = 1024, text[:-1]
    elif text.endswith('M'):
        multiplier, text = 1024 * 1024, text[:-1]

    try:
        value = int(text, 0) * multiplier
    except ValueError:
        raise argparse.ArgumentTypeError(f"not a valid length: {text!r}")
    
    if not 0 < value <= 0xFFFFFFFF:
        raise argparse.ArgumentTypeError("length must be between 1 and 2^32 - 1 (it is a uint32_t)")
    
    return value


def load_key(path):

    try:
        key = bytes.fromhex(path.read_text())
    except (OSError, UnicodeDecodeError, ValueError) as e:
        sys.exit(f"error: could not read a hex key from {path}: {e}")

    if len(key) != KEY_SIZE:
        sys.exit(f"error: {path} holds {len(key)} bytes, expected {KEY_SIZE}")
    
    return key


def measure(image, length, seq_nr, timestamp, key):
    
    digest = hashlib.sha256(flash_contents(image, length)).digest()
    hmac_input = struct.pack(HMAC_INPUT_FORMAT, seq_nr, length, timestamp, digest)
    mac = hmac.new(key, hmac_input, hashlib.sha256).digest()
    
    return digest, mac


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('image', type=Path, help="firmware .bin produced by the build")
    which = parser.add_mutually_exclusive_group(required=True)
    which.add_argument('--length', type=parse_length, help="one length, e.g. 16K, 16384 or 0x4000")
    which.add_argument('--sweep', action='store_true', help="lengths 16K, 32K, ... 512K")
    parser.add_argument('--seq', type=int, default=0, help="sequence number used on the Pico (default 0)")
    parser.add_argument('--ts', type=int, default=0, help="timestamp in microseconds used on the Pico (default 0)")
    parser.add_argument('--key-file', type=Path, default=DEFAULT_KEY_FILE,
                        help="hex file with the 32-byte HMAC key (default: hmac_key.hex in the repo root)")
    args = parser.parse_args()

    if not 0 <= args.seq <= 0xFFFFFFFF:
        sys.exit("error: --seq must fit in a uint32_t")
    if not 0 <= args.ts <= 0xFFFFFFFFFFFFFFFF:
        sys.exit("error: --ts must fit in a uint64_t")

    image = args.image.read_bytes()
    key = load_key(args.key_file)
    lengths = SWEEP_LENGTHS if args.sweep else [args.length]

    print(f"image: {args.image} ({len(image)} bytes); longer lengths are padded with 0xFF", file=sys.stderr)

    for length in lengths:
        digest, mac = measure(image, length, args.seq, args.ts, key)
        print(f"{length},{digest.hex()},{mac.hex()}")


if __name__ == '__main__':
    main()