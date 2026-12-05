# Substitutes for the client.py ProverClient by reading from the log file, simulating the log fetches over the network
from .client import ProverError
from .protocol import Record

class ReaderClient():
    def __init__(self, log_location) -> None:
        try: 
            self.logfile = open(log_location)
        except:
            print(f"File not at location {log_location}")
            return None     

    def collect(self):
        """Fetches the records as they were fetched by the framework -> replays what happened."""
        self.logfile ... # Is every log entry a record? If they are timestamped, should we be keeping time?

    def collect_simulate(self, k, current_time):
        """Takes the last `k` records saved in the ring at timestamp `current_time`, can simulate custom T_C"""
        pass


    def close_connection(self):
        return

    # Only throw a ProverError when the logs says there was an error or the log format was incorrectly generated