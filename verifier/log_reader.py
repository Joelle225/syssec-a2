# Substitutes for the client.py ProverClient by reading from the log file, simulating the log fetches over the network
from .client import ProverError
from .protocol import Record

class ReaderClient():
    def __init__(self, log_location) -> None:
        with open(log_location) as logfile:  
            self.collections = parse_log(logfile) # turn the log into a set of (unchecked) collections called `LoggedCollection`
        self.current = 0 # counter for replaying collections, start at 0 for array indexing

    def collect(self):
        """Fetches the records as they were fetched by the framework -> replays what happened."""
        # self.logfile ... # Is every log entry a record? If they are timestamped, should we be keeping time?
        try:
            res = self.collections[self.current] # fetch the next CollectionRes object
            self.current += 1
            return res
        except IndexError:
            return None

    def collect_simulate(self, k, current_time):
        """Takes the last `k` records saved in the ring at timestamp `current_time`, can simulate custom T_C"""
        pass # might implement later if time permits


    def close_connection(self):
        return

    # Only throw a ProverError when the logs says there was an error or the log format was incorrectly generated

def parse_log_replay(file):
    """Returns a list of CollectionRes objects from the log file"""
    # Pseudocode @TODO for later
    # records = []
    # collections = []
    # for line in file:
    #     if line starts with "measured", make new record and add it to records[]
    #     else if line starts with "collect,{n}" make a new CollectionRes using the tail min(n, max_k, size(records)) items in records[] , add it to collections 
    #     else error

    return []

class ProverError(Exception):
    def __init__(self, e_code):
        super().__init__(f"prover sent the following error code: {e_code}")
        self.code = e_code


###############################
##
## Parser logic for the custom files, not specific to erasmus or the tests,
## Everything below turns log files into representations we can test on.
##
###############################

# Collection as present in the log file, no checking yet.
# Verifier.collect() turns these into a CollectionRes by running check_all_records func on .records
class LoggedCollection:
    def __init__(self, sent_at, expected_n):
        self.sent_at = sent_at  # log time of the "> collect k" command, None if the log has no command line
        self.expected_n = expected_n  # n from the Pico's "collect,n" line
        self.records = []  # parsed Record objects, in the order the Pico sent them
        self.lines_seen = 0  # record lines seen, including ones that failed to parse
        self.response_s = None  # sent_at -> last record line; None if unknown or incomplete
        self.error = None  # set when the block is incomplete or malformed

# Splits something like: "<unix time> <text>" into (float time, text) and lines without a valid timestamp return (None, line)
def split_timestamp(line):
    line = line.rstrip("\r\n")
    stamp, sep, text = line.partition(" ")
    try:
        return float(stamp), text if sep else ""
    except ValueError:
        return None, line


def parse_log(file):
    """Replays the log: returns one LoggedCollection per "collect,n" block, in log order.

    A block is "collect,n" followed by n "record,<hex>" lines. Other lines (measured, done, params,
    commands other than collect, debug prints) may appear between them and are skipped.
    """
    collections = []
    block = None  # the collection currently being filled
    last_collect_cmd = None  # time of the latest "> collect k" not yet matched to a "collect,n"

    def close(error=None, end_time=None):
        nonlocal block
        if error is not None and block.error is None:
            block.error = error
        if block.error is None and end_time is not None and block.sent_at is not None:
            block.response_s = end_time - block.sent_at
        collections.append(block)
        block = None

    # A "> collect k" that got neither "collect,n" nor "error,..." back still counts as a (failed) collection
    def unanswered(error):
        nonlocal block
        block = LoggedCollection(last_collect_cmd, 0)
        close(error)

    for line_nr, line in enumerate(file, start=1):
        t, text = split_timestamp(line)

        if text.startswith("> collect"):
            if block is not None:
                close(f"interrupted by a new collect command at line {line_nr}")
            elif last_collect_cmd is not None:
                unanswered(f"no answer to the collect command before line {line_nr}")
            last_collect_cmd = t

        elif text.startswith("collect,"):
            if block is not None:
                close(f"interrupted by a new collect block at line {line_nr}")
            try:
                n = int(text.split(",", 1)[1])
            except ValueError:
                last_collect_cmd = None
                continue  # garbled count: we can't tell which records belong to it
            block = LoggedCollection(last_collect_cmd, n)
            last_collect_cmd = None
            if n == 0:
                close(end_time=t)

        elif text.startswith("record,") and block is not None:
            block.lines_seen += 1
            try:
                block.records.append(Record.parse(bytes.fromhex(text.split(",", 1)[1])))
            except Exception as e:  # bad hex (ValueError) or wrong length (construct error)
                block.error = block.error or f"bad record at line {line_nr}: {type(e).__name__}: {e}"
            if block.lines_seen >= block.expected_n:  # count bad lines too, so later lines aren't mistaken for this block
                close(end_time=t)

        elif text.startswith("error,"):
            if block is not None:
                # The Pico prints all records of a collection in one go, so this is most likely unrelated
                # (e.g. a failed measurement); note it but keep reading the block
                block.error = block.error or f"prover error during collection: {text}"
            elif last_collect_cmd is not None:
                # The Pico rejected the collect command (e.g. k too large) instead of printing "collect,n"
                unanswered(text)
                last_collect_cmd = None

        # in case anything else: measured, done, params, other commands, debug output -> skip

    if block is not None:
        close(f"log ended after {block.lines_seen} of {block.expected_n} records")
    elif last_collect_cmd is not None:
        unanswered("log ended before the collect command was answered")

    return collections
