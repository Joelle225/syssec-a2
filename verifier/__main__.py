# Command-line entry point: python3 -m verifier
# Only really exists because the testing framework that will directly use the Verifier class doesn't exist yet
#
# Command-line arguments (argparse):
#   --host, --port (default 4242)
#   --image            the exact firmware bytes that were flashed (reference for the hash)
#   --hashed-len       sent to the prover in SET_PARAMETERS
#   --interval-ms      measurement interval, sent in SET_PARAMETERS
#   --collect-every    verifier request interval in seconds (verifier-only setting)
#   --k                number of records to request per collection
#
# Main loop:
#   1. Load the key (protocol.load_key) and the reference image.
#   2. client.set_parameters(...) once; stop if the prover replies with ERROR.
#   3. Every --collect-every seconds:
#        records = client.collect(k)
#        findings = checks.check_records(...)  (updates VerifierState)
#        print / report findings
#
# Logging: print findings for now. Add log.py once the log record format is
# decided (docs/formats.md leaves it to the parser issue).

import argparse

parser = argparse.ArgumentParser("simple_example")
parser.add_argument("port", help="The port to start querying on.", type=int)
parser.add_argument("hashed-len", help="sent to the prover in SET_PARAMETERS.", type=int)
parser.add_argument("interval-ms", help="measurement interval, sent in SET_PARAMETERS.", type=int)
parser.add_argument("collect-every", help="verifier request interval in seconds (verifier-only setting).", type=int)
parser.add_argument("k", help="number of records to request per collection.", type=int)
args = parser.parse_args()

import argparse
import sys
import time
from pathlib import Path

from . import checks, protocol
from .client import ProverClient, ProverError


def parse_args(argv=None):
    p = argparse.ArgumentParser(prog="verifier", description="ERASMUS verifier")
    # Connection: no localhost default, so the same command works for the fake prover and the Pico
    p.add_argument("--host", required=True)
    p.add_argument("--port", type=int, default=protocol.PORT)
    p.add_argument("--timeout", type=float, default=5.0, help="socket timeout (s), generous for Wi-Fi")
    # Reference data
    p.add_argument("--image", type=Path, required=True, help="the exact firmware .bin that was flashed")
    p.add_argument("--key", type=Path, default=protocol.KEY_PATH)
    # Prover parameters (T_M)
    p.add_argument("--hashed-len", type=int, default=16 * 1024)
    p.add_argument("--interval-ms", type=int, default=1000, help="T_M")
    p.add_argument("--no-set-parameters", action="store_true",
                   help="don't send SET_PARAMETERS; assume the prover already uses --interval-ms")
    # Collection schedule
    p.add_argument("--k", type=int, default=protocol.MAX_RECORDS)
    p.add_argument("--collect-every", type=float, default=10.0, help="seconds between collections")
    p.add_argument("--collections", type=int, default=0, help="stop after N collections (0 = run forever)")
    p.add_argument("--tolerance", type=float, default=0.10, help="allowed timestamp-spacing deviation, fraction of T_M")
    return p.parse_args(argv)


def main(argv=None):
    args = parse_args(argv) # For calling this entrypoint seperately using cli
    key = protocol.load_key(args.key) # load cryptographic key
    image = args.image.read_bytes() # get .bin image
    client = ProverClient(args.host, args.port, timeout=args.timeout)
    state = checks.VerifierState(interval_ms=args.interval_ms, tolerance=args.tolerance)

    if not args.no_set_parameters:
        try:
            client.set_parameters(args.hashed_len, args.interval_ms)
        except (ProverError, OSError) as e:
            print(f"SET_PARAMETERS failed: {e}", file=sys.stderr)
            return 2

    any_failed = False
    done = 0
    next_run = time.monotonic()

    # Main loop
    while args.collections == 0 or done < args.collections:
        time.sleep(max(0.0, next_run - time.monotonic())) # sleep until the next deadline so schedule doesn't shift
        next_run += args.collect_every
        done += 1

        try:
            records, elapsed_s = client.collect(args.k)
        except (ProverError, OSError) as e:
            # Wi-Fi drops can end a long run: report and try again next time
            print(f"collection {done}: FAILED ({e})")
            any_failed = True
            continue

        print(f"collection {done}: {len(records)} records, {elapsed_s * 1000:.1f} ms request-to-response")

        # Only records not checked before; state skips seqs it has already seen
        for r in checks.check_records(records, key, image, state):
            status = "PASS" if r.passed else "FAIL: " + "; ".join(r.reasons)
            print(f"  seq {r.sequence_nr}: {status}")
            any_failed |= not r.passed

    return 1 if any_failed else 0


if __name__ == "__main__":
    sys.exit(main())