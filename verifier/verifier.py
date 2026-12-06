from construct import ConstructError

from .log_reader import ReaderClient
from .log_reader import ProverError
from .checks import VerifierState, RecordResult, check_all_records
from . import protocol
from pathlib import Path
from typing import Callable
from time import sleep, time

# Result object that will hold one single call from collect, but can hold multiple actual records depending
# on how many k objects were returned
class CollectionRes:
    def __init__(self, i, req2res, records, started, err):
        self.index = i # collection index starts at 1
        self.request_to_response_s = req2res # This object should be None only if the collection failed
        self.records = records # only records not checked before
        self.started_at = started # float measured verifier time when collection started
        self.error = err # set here to keep track of errors without crashing program

    # Helper method to check if all records in this ColRes conform
    def all_passed(self):
        # What do do if any have errors? @TODO two options: 
        # Either we say false, or we skip the errored ones since they're not worth checking
        # prob need some check is any are missing too
        if self.error is not None:
            return False

        # No error logic
        have_passed = all(r.passed for r in self.records)
        return self.error is None and have_passed # Nothing failed and all pass the check

# Main entrypoint to the verifier's functionality to be used in the testing Framework
class Verifier:
    def __init__(self, image_path, interval_ms, log_location, key_path: Path | None = None, k = 500, tolerance = 0.10):
        self.interval_ms = interval_ms # Interval between fetches/queries
        self.image_path = image_path # String path to the code flashed onto the Pico PI
        self.image = Path(image_path).read_bytes() # Actual compiled firmware (optional tbh)
        self.key = protocol.load_key( # Handle loading the keyfile
            key_path if key_path is not None else protocol.KEY_PATH # Either use provided or default location, might error? 
        )
        self.k = k # Size of chunk to fetch each request, k records
        self.tolerance = tolerance # degree to which pico timing is allowed to be wrong in ms
        self.collection_count = 0 # numbers CollectionRes.index starting at 1

        # load the key and reference image, create the ProverClient and VerifierState
        self.prover_client = ReaderClient(log_location) # Old: ProverClient(serial_port, timeout), we now use a log.txt based method
        self.state = VerifierState(interval_ms, tolerance)

    # Send SET_PARAMETERS to the Pico and update the timing used between checks
    # This can raise a client.ProverError if the prover replies with any ERROR (see protocol for possible headers)
    def set_parameters(self, hashed_len: int, interval_ms: int) -> None:
        """For the reader model, now only sets self state, does not send over wire to Pico"""
        for attempt in range(2):
            try:
                # self.prover_client.set_parameters(hashed_len, interval_ms)
                break
            except ProverError:
                raise # prover rejected the parameters: retrying won't help
            except (OSError, ConstructError):
                if attempt == 1:
                    raise # link still failing after the retry
                sleep(0.5)
        self.interval_ms = interval_ms # and update the state's interval_ms the same way
        self.state.interval_ms = interval_ms # don't forget to update the state object too

    # Do one collection -- request k records, time & check the new records, update internal state
    # Network/prover errors go into CollectionRes.error and are not raised so we can continue
    # def collect(self) -> CollectionRes:
    #     starttime = time() # Set time at function call
    #     self.collection_count += 1 # Increment counter so starts at 1        

    #     try:
    #         colres = self.prover_client.collect() # sends the network req
    #     except (ProverError, OSError, ValueError, ConstructError) as e:

    #         # Pico or something else errored, save result with empty records (shouldn't have returned any) and move on
    #         return CollectionRes(
    #             self.collection_count,
    #             None,
    #             None,
    #             starttime,
    #             f"{type(e).__name__}: {e}",
    #         )

    #     # Verify the records' validity
    #     checked_records = check_all_records(recs, self.key, self.image, self.state)

    #     # Save results
    #     return CollectionRes(
    #         self.collection_count,
    #         elapsed_s,
    #         checked_records,
    #         starttime,
    #         None
    #     )

    # Returned the replayed collection or none if the log ran out
    def collect(self) -> CollectionRes | None:
        logged_col = self.prover_client.collect()
        if logged_col is None:
            return None
        self.collection_count += 1  # starts at 1

        # Check the records which parsed correctly, even if one inside the block had an error
        # then: the error stays on the CollectionRes so all_passed() is False
        checked_records = check_all_records(logged_col.records, self.key, self.image, self.state)

        return CollectionRes(
            self.collection_count,
            logged_col.response_s,
            checked_records,
            logged_col.sent_at, # log time when the framework code sent the "collect k" query
            logged_col.error,
        )

    # !! Use the callback in the test framework to handle calling the collection_results.check_all() !!
    def run_replay(self, on_collection: Callable[[CollectionRes], None] | None = None) -> list[CollectionRes]:
        """Replays all collections in the log in the order they arrived
        `on_collection(result)` is called after each one (use it please)"""
        res = []
        while (col_res := self.collect()) is not None:
            res.append(col_res)
            if on_collection is not None:
                on_collection(col_res)
        return res

    def run_simulate(self):
        """This simulates """
        pass

    def close(self) -> None:
        self.prover_client.close_connection()

    def reset_state(self) -> None:
        # Forget seen seqs/timestamps, e.g. after deliberately rebooting the prover

        pass
