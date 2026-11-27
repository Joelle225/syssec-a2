# Main entry point of the verifier. Create one Verifier(...) and call its methods;
# the testing framework (and __main__.py) only talks to this class.
# The other modules abstract the details away and keep no state of their own:
#   protocol.py - wire format (pack/parse)
#   client.py   - TCP connection to the prover
#   checks.py   - checking logic (MAC, hash, sequence, timestamp spacing)
#
# Import it via the package: `from verifier import Verifier` (re-exported in __init__.py).
# Don't run this file directly as a script: its folder would then be on sys.path,
# so `verifier` would point to this file instead of the package.
#
# Verifier(host, image_path, interval_ms, port=4242, key_path=<repo>/hmac_key.hex,
#          k=500, tolerance=0.10, timeout=5.0)
#   Loads the key and reference image once, creates a client.ProverClient and a
#   checks.VerifierState. The framework creates one per configuration it runs.
#
# Methods:
#   set_parameters(hashed_len, interval_ms) -> None
#     Sends SET_PARAMETERS; updates the T_M used for spacing checks.
#     Raises client.ProverError if the prover replies with ERROR.
#   collect() -> CollectionResult
#     One collection: request k records, time request-to-response, check every
#     record not checked before, update state. Network errors are recorded in the
#     result instead of raised, so a dropped Wi-Fi link doesn't end a long run.
#   run(collections, every_s, on_collection=None) -> list[CollectionResult]
#     Calls collect() on a fixed schedule (time.monotonic deadlines, no drift).
#     on_collection(result) is called after each one so the framework can log live.
#   reset_state() -> None
#     Forget seen seqs/timestamps, e.g. after deliberately rebooting the prover.
#
# Results (dataclasses; RecordResult is defined in checks.py, CollectionResult here):
#   RecordResult(sequence_nr, passed, reasons: list[str])
#     One per record, PASS or FAIL with reasons (bad MAC, bad hash, seq gap, timing...).
#   CollectionResult(index, started_at, request_to_response_s, records: list[RecordResult], error: str | None)
#     request_to_response_s is the collection-cost metric: measured from sending
#     the request to the last byte of the response, connect time not included.
#
# No printing or logging here: return data and let the caller decide what to log.

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Callable, Optional
from time import sleep, time
from .client import ProverClient, ProverError
from .checks import VerifierState, check_records
from . import protocol

if TYPE_CHECKING:
    # Type hints only, so this file imports while checks.py is still empty.
    from .checks import RecordResult


@dataclass
class CollectionResult:
    index: int                                   # 1-based collection number within a run
    started_at: float                            # time.time() when the collection started
    request_to_response_s: Optional[float]       # None if the collection failed
    records: list[RecordResult] = field(default_factory=list)   # only records not checked before
    error: Optional[str] = None                  # set instead of raising on network/prover errors

    @property
    def passed(self) -> bool:
        return self.error is None and all(r.passed for r in self.records)


class Verifier:
    def __init__(
        self,
        host: str,                              # IP on the network
        image_path: Path,                       # Path to flashed code binary
        interval_ms: int,                       # Interval between sending requests
        port: int = 4242,
        key_path: Optional[Path] = None,        # None -> protocol.KEY_PATH (<repo>/hmac_key.hex)
        k: int = 500,                           # k records requested per request
        tolerance: float = 0.10,                # tolerance for 
        timeout: float = 5.0,                   # When to kill a request in seconds
    ):
        self.host = host
        self.interval_ms = interval_ms
        self.image_path = image_path
        self.port = port
        self.key = protocol.load_key(
            key_path if key_path is not None else protocol.KEY_PATH
        ) # @TODO
        self.k = k 
        self.tolerance = tolerance
        self.timeout = timeout
        self.image = Path(image_path).read_bytes() # reference firmware, read once
        self.collection_count = 0 # numbers CollectionResult.index

        """Load key and reference image, create the ProverClient and VerifierState."""
        self.prover_client = ProverClient(host, port, timeout)
        self.state = VerifierState(interval_ms, tolerance)

    def set_parameters(self, hashed_len: int, interval_ms: int) -> None:
        """Send SET_PARAMETERS and update the T_M used for spacing checks.

        Raises client.ProverError if the prover replies with ERROR.
        """

        for attempt in range(2):
            try:
                self.prover_client.set_parameters(hashed_len, interval_ms)
                break
            except ProverError:
                raise # prover rejected the parameters: retrying won't help
            except OSError:
                if attempt == 1:
                    raise # network still failing after the retry
                sleep(0.5)
        self.interval_ms = interval_ms # and update the state's interval_ms the same way
            


    def collect(self) -> CollectionResult:
        """Do one collection: request k records, time it, check new records, update state.

        Network/prover errors go into CollectionResult.error instead of being raised.
        """
        self.collection_count += 1
        starttime = time()

        try:
            records, elapsed_s = self.prover_client.collect(self.k)
        except (ProverError, OSError, ValueError) as e:
            # ProverError: ERROR reply; OSError: network (timeouts, resets);
            # ValueError: malformed response (bad magic/version, wrong body length).
            # Record it instead of raising, so a long run keeps going.
            return CollectionResult(
                index=self.collection_count,
                started_at=starttime,
                request_to_response_s=None,
                error=f"{type(e).__name__}: {e}",
            )

        return CollectionResult(
            index=self.collection_count,
            started_at=starttime,
            request_to_response_s=elapsed_s,
            records=check_records(records, self.key, self.image, self.state),
        )

    def run(
        self,
        collections: int,
        every_s: float,
        on_collection: Optional[Callable[[CollectionResult], None]] = None,
    ) -> list[CollectionResult]:
        """Call collect() `collections` times on a fixed schedule; 0 = until interrupted.

        on_collection(result) is called after each collection.
        """
        res = list[CollectionResult]()

        for i in range(collections):
            try:
                col_res = self.collect()
                res.append(col_res)
            except:
                pass # @TODO error handling 

        return res

    def reset_state(self) -> None:
        """Forget seen seqs/timestamps, e.g. after deliberately rebooting the prover."""
        raise NotImplementedError
