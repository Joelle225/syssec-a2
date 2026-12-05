# save experiments results one folder per run hehe

import csv
import os
import subprocess
import time


results_folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")

def make_run_folder(name):
    # make sure no doubles 
    now = time.strftime("%Y-%m-%d_%H-%M-%S")
    folder = os.path.join(results_folder, f"{name}_{now}")
    os.makedirs(folder)
    return folder

def get_firmware_version():
    # ask git commit -> who done it 
    output = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
    version = output.stdout.strip()

    # empty 
    if version == "":
        version = "unknown"
    return version


def save_parameters(folder, settings):
    filename = os.path.join(folder, "parameters.txt")
    file = open(filename, "w")
    file.write(f"name: {settings.name}\n")
    file.write(f"date: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
    # file.write(f"pico address: {settings.host}\n")
    file.write(f"firmware commit: {get_firmware_version()}\n")
    file.write(f"pico port: {settings.port}\n")
    file.write(f"firmware file: {settings.image}\n")
    file.write(f"hashed_len: {settings.hashed_len}\n")
    file.write(f"tm_ms: {settings.tm_ms}\n")
    file.write(f"tc_s: {settings.tc_s}\n")
    file.write(f"repetitions: {settings.repetitions}\n")
    file.close()
    print(f"Saved the settings in {filename}")


def start_collections_file(folder):
    filename = os.path.join(folder, "collections.csv")

    #  empty line = no
    file = open(filename, "w", newline="")
    writer = csv.writer(file)
    writer.writerow(["collection", "started_at", "response_time_ms", "records", "passed", "failed", "error"])
    file.close()
    return filename


def save_collection(filename, result):
    # verifier******************************
    number_of_records = 0
    passed = 0
    failed = 0

    # only count records
    if result.records is not None:
        for record in result.records:
            number_of_records = number_of_records + 1
            if record.passed == True:
                passed = passed + 1
            elif record.passed == False:
                failed = failed + 1

    response_time_ms = ""
    if result.request is not None:
        response_time_ms = round(result.request * 1000, 3)

    error = ""
    if result.error is not None:
        error = result.error

    file = open(filename, "a", newline="")
    writer = csv.writer(file)
    writer.writerow([result.index, round(result.start, 6), response_time_ms, number_of_records, passed, failed, error])
    file.close()


# FAKE TEST

class FakeSettings:
    name = "fake"
    #host = "192.168.1.50"
    port = "COM5"
    image = "erasmus_prover.bin"
    hashed_len = 65536
    tm_ms = 1000
    tc_s = 10
    repetitions = 3


class FakeRecord:
    def __init__(self, passed):
        self.passed = passed


class FakeCollection:
    def __init__(self, index, response_time_s, records, error):
        self.index = index
        self.start = time.time()
        self.request = response_time_s
        self.records = records
        self.error = error


if __name__ == "__main__":
    folder = make_run_folder("fake")
    save_parameters(folder, FakeSettings())
    filename = start_collections_file(folder)

    # goooood
    records = []
    for i in range(10):
        records.append(FakeRecord(True))
    save_collection(filename, FakeCollection(1, 0.0123, records, None))

    # bad
    records = []
    for i in range(9):
        records.append(FakeRecord(True))
    records.append(FakeRecord(False))
    save_collection(filename, FakeCollection(2, 0.0119, records, None))

    # no answer
    save_collection(filename, FakeCollection(3, None, None, "TimeoutError: timed out"))

    print(f"Saved 3 made-up collections in {filename}")