# run the experiments

import argparse
import os
import sys
import time

import serial

import save_results

# the verifier package lives in the repo root so this is required to be able to import it
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from verifier import Verifier

MAX_VALUE = 4000000

# usb speed
BAUD_RATE = 115200

ANSWER_TIMEOUT_S = 5


# one record line from  pico
class Record:
    def __init__(self, line):
        self.line = line
        self.passed = None


# collection results
class Result:
    def __init__(self, index, start, request, records, error):
        self.index = index
        self.start = start
        self.request = request
        self.records = records
        self.error = error


def read_settings():
    parser = argparse.ArgumentParser(description="Run one ERASMUS experiment")
    parser.add_argument("--port", help="COM port of the pico, for example COM5")
    parser.add_argument("--image", help="the firmware .bin that is on the pico (the verifier needs it)")
    parser.add_argument("--hashed-len", type=int, required=True, help="how many bytes of flash the pico hashes")
    parser.add_argument("--tm-ms", type=int, required=True, help="T_M, time between two measurements in ms")
    parser.add_argument("--tc-s", type=float, required=True, help="T_C, time between two collections in seconds")
    parser.add_argument("--repetitions", type=int, default=30, help="how many collections to do")
    parser.add_argument("--k", type=int, default=16, help="how many records to ask for in one collection")
    parser.add_argument("--name", default="test", help="name of this run, used for the results folder")
    parser.add_argument("--fake", action="store_true", help="use the fake pico, no board needed")
    settings = parser.parse_args()
    return settings


def check_settings(settings):
    ok = True

    if settings.hashed_len <= 0 or settings.hashed_len >= MAX_VALUE:
        print(f"hashed-len must be between 1 and {MAX_VALUE - 1}")
        ok = False

    if settings.tm_ms <= 0 or settings.tm_ms >= MAX_VALUE:
        print(f"tm-ms must be between 1 and {MAX_VALUE - 1}")
        ok = False

    if settings.tc_s <= 0:
        print("tc-s must be more than 0")
        ok = False

    if settings.repetitions <= 0:
        print("repetitions must be at least 1")
        ok = False

    if settings.k <= 0:
        print("k must be at least 1")
        ok = False

    # fake test pico
    if not settings.fake:
        if settings.port is None:
            print("give the COM port with --port, for example --port COM5")
            ok = False
        if settings.image is None or not os.path.exists(settings.image):
            print(f"cannot find the firmware file {settings.image}")
            ok = False

    return ok


def open_pico(settings):
    if settings.fake:
        print("using the fake pico")
        pico = FakePico()
        return pico

    print(f"connecting to {settings.port}...")
    pico = serial.Serial(settings.port, BAUD_RATE, timeout=1)
    print(f"connected to {settings.port}")
    return pico


def write_log(file, text):
    now = time.time()
    file.write(f"{now:.6f} {text}\n")
    file.flush()


def send_command(pico, file, command):
    pico.write(f"{command}\n".encode())

    # > == sent 
    write_log(file, f"> {command}")


def read_answer(pico, file):
    lines = []
    start_time = time.time()
    records_left = None  # set by "collect,n": the answer ends after n record lines

    while time.time() - start_time < ANSWER_TIMEOUT_S:
        line = pico.readline()

        if line == b"":
            continue

        line = line.decode(errors="replace").strip()
        write_log(file, line)

        # lines with 'measured' can show up in the middle of an answer since the Pico doesn't stop making new records
        if line.startswith("measured"):
            continue
        lines.append(line)

        if line == "done" or line.startswith("error"):
            break

        # collect has no "done": "collect,n" then n record lines
        if line.startswith("collect,"):
            records_left = int(line.split(",")[1])
        elif line.startswith("record") and records_left is not None:
            records_left = records_left - 1
        if records_left == 0:
            break

    return lines


def send_and_check(pico, file, command):
    send_command(pico, file, command)
    lines = read_answer(pico, file)
    return len(lines) > 0 and lines[-1] == "done"


def set_parameters(pico, file, settings):
    # the pico takes the two settings as separate commands
    ok = send_and_check(pico, file, f"set_interval {settings.tm_ms}")
    if ok:
        ok = send_and_check(pico, file, f"set_hashed_len {settings.hashed_len}")
    return ok


def collect(pico, file, settings, number):
    start = time.time()
    error = None
    records = []

    # @todo
    send_command(pico, file, f"collect {settings.k}")
    lines = read_answer(pico, file)
    response = time.time() - start

    # keep only record things
    for line in lines:
        if line.startswith("record"):
            records.append(Record(line))

    if len(lines) == 0:
        error = "no answer from the pico"
        response = None
    elif lines[-1].startswith("error"):
        error = lines[-1]
    elif not lines[0].startswith("collect,") or len(records) != int(lines[0].split(",")[1]):
        error = "answer did not have the promised number of records"

    result = Result(number, start, response, records, error)
    return result


def print_checked(checked):
    # called by the verifier after each replayed collection
    failed = [r for r in checked.records if not r.passed]
    line = f"verified collection {checked.index}: {len(checked.records)} new records, {len(failed)} failed"
    if checked.error is not None:
        line += f", error: {checked.error}"
    print(line)
    for r in failed:
        print(f"  seq {r.sequence_nr}: {', '.join(r.reasons)}")


def check_ver(path, settings, all_results):
    if settings.fake:
        # fake verifier
        for result in all_results:
            for record in result.records:
                record.passed = True
        print("fake verifier: all records marked as passed")
        return all_results

    # replay every collection in the log through the verifier
    verifier = Verifier(settings.image, settings.tm_ms, path, k=settings.k)
    checked_results = verifier.run_replay(on_collection=print_checked)
    verifier.close()

    # same shape as Result so save_results can write it
    # records only holds records the verifier had not seen in an earlier collection
    results = []
    for checked in checked_results:
        results.append(Result(checked.index, checked.started_at, checked.request_to_response_s, checked.records, checked.error))
    return results


def core(settings):
    folder = save_results.make_run_folder(settings.name)
    save_results.save_parameters(folder, settings)

    path = os.path.join(folder, "pico_log.txt")
    file = open(path, "w")
    pico = open_pico(settings)
    all_results = []

    if not set_parameters(pico, file, settings):
        print("the pico did not accept the settings, stopping")
        pico.close()
        file.close()
        return folder
    print("the pico accepted the settings")

    for number in range(1, settings.repetitions + 1):
        result = collect(pico, file, settings, number)
        all_results.append(result)

        if result.error is None:
            print(f"collection {number}: {len(result.records)} records")
        else:
            print(f"collection {number}: failed, {result.error}")

        # wait T_C before next collection
        if number < settings.repetitions:
            time.sleep(settings.tc_s)

    pico.close()
    file.close()

    checked_results = check_ver(path, settings, all_results)

    csv_path = save_results.start_collections_file(folder)
    for result in checked_results:
        save_results.save_collection(csv_path, result)

    print(f"done, results are in {folder}")
    return folder


# FAKE PICO
class FakePico:
    def __init__(self):
        self.last_command = ""
        self.answers = []

    def write(self, data):
        self.last_command = data.decode().strip()
        parts = self.last_command.split()

        if parts[0] == "set_interval" or parts[0] == "set_hashed_len":
            self.answers = ["done"]
        elif parts[0] == "collect":
            k = int(parts[1])
            self.answers = [f"collect,{k}"]
            for i in range(k):
                # made up record -> 80 bytes hex
                self.answers.append("record," + "ab" * 80)
        else:
            self.answers = [f"error,unknown command: {self.last_command}"]

    def readline(self):
        # timeout fake
        if len(self.answers) == 0:
            time.sleep(0.1)
            return b""

        line = self.answers.pop(0)
        return f"{line}\n".encode()

    def close(self):
        pass


if __name__ == "__main__":
    settings = read_settings()

    if not check_settings(settings):
        sys.exit(1)

    core(settings)