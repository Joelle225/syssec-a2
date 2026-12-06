# energy info:
# energy = power*time
# power -> pico datasheet 
# time -> measure time pico prints

import csv
import os
import sys

# usb power
VOLTAGE = 5.0

# time between two measurements
TM_MS = 1000

# folder of this script, csv files are next to it
here = os.path.dirname(os.path.abspath(__file__))


def read_power(path):
    power = {}

    power_file = open(path, newline="")
    reader = csv.DictReader(power_file)
    for row in reader:
        current_ma = float(row["current_ma"])
        # mA x V = mW
        power[row["state"]] = current_ma * VOLTAGE
    power_file.close()

    return power


def read_log(log_path):
    times = []

    log_file = open(log_path)
    lines = log_file.readlines()
    log_file.close()

    for line in lines:
        # a log line looks like: 1765000000.123456 measure_time,16384,7369
        parts = line.split()
        if len(parts) == 0:
            continue
        text = parts[-1]

        if text.startswith("measure_time,"):
            values = text.split(",")
            size = int(values[1])
            # the pico prints microseconds, we want ms
            measure_ms = int(values[2]) / 1000
            times.append((size, measure_ms))

    return times


def read_collection_ms(path):
    total = 0
    count = 0

    collections_file = open(path, newline="")
    reader = csv.DictReader(collections_file)
    for row in reader:
        # empty = that collection got no answer, skip it
        if row["response_time_ms"] == "":
            continue
        total = total + float(row["response_time_ms"])
        count = count + 1
    collections_file.close()

    if count == 0:
        return None

    average = total / count
    return average


def energy_mj(power_mw, time_ms):
    # mW x ms = microjoule, / 1000 = millijoule
    return power_mw * time_ms / 1000


def energy_period(power, measure_ms):
    # the rest of T_M the pico just waits
    idle_ms = TM_MS - measure_ms
    if idle_ms < 0:
        idle_ms = 0

    measure_energy = energy_mj(power["active"], measure_ms)
    idle_energy = energy_mj(power["idle"], idle_ms)
    total_energy = measure_energy + idle_energy

    return measure_energy, idle_energy, total_energy


def printing(rows, collection_ms, collection_energy):
    print(f"ENERGY PER T_M ({TM_MS} ms), at {VOLTAGE} V")
    print(f"  {'size':>8} {'measure ms':>11} {'measure mJ':>11} {'idle mJ':>9} {'total mJ':>9} {'measure %':>10}")
    for row in rows:
        size = row[0]
        measure_ms = row[1]
        measure_energy = row[2]
        idle_energy = row[3]
        total_energy = row[4]
        percent = measure_energy * 100 / total_energy
        print(f"  {size:8} {measure_ms:11.3f} {measure_energy:11.3f} {idle_energy:9.3f} {total_energy:9.3f} {percent:9.1f}%")
    print()

    if collection_ms is None:
        print("COLLECTION: no collections.csv given, skipped")
    else:
        print(f"COLLECTION: {collection_ms:.3f} ms on average, {collection_energy:.3f} mJ each")
    print()


def save_csv(rows, csv_path):
    csv_file = open(csv_path, "w", newline="")
    writer = csv.writer(csv_file)
    writer.writerow(["size", "measure_ms", "measure_mj", "idle_mj", "total_mj"])
    for row in rows:
        writer.writerow([row[0], round(row[1], 3), round(row[2], 3), round(row[3], 3), round(row[4], 3)])
    csv_file.close()
    print(f"Saved the table in {csv_path}")


# FAKE TEST: made-up log lines, so it works without the pico
fake_log = [
    "1765000000.000000 measure_time,16384,7000",
    "1765000000.100000 measure_time,65536,28000",
    "1765000000.200000 measure_time,262144,112000",
]


if __name__ == "__main__":
    if len(sys.argv) < 2 or len(sys.argv) > 3:
        print("Usage: py memory_energy_figures/energy.py test_framework/pico_log.txt [collections.csv]")
        print("   or: py memory_energy_figures/energy.py --fake")
        sys.exit(1)

    power = read_power(os.path.join(here, "power_numbers.csv"))

    if sys.argv[1] == "--fake":
        log_path = os.path.join(here, "fake_log.txt")
        fake_file = open(log_path, "w")
        for line in fake_log:
            fake_file.write(f"{line}\n")
        fake_file.close()
    else:
        log_path = sys.argv[1]

    times = read_log(log_path)
    if len(times) == 0:
        print(f"no measure_time lines in {log_path}")
        sys.exit(1)

    rows = []
    for size, measure_ms in times:
        measure_energy, idle_energy, total_energy = energy_period(power, measure_ms)
        rows.append([size, measure_ms, measure_energy, idle_energy, total_energy])

    collection_ms = None
    collection_energy = None
    if len(sys.argv) == 3:
        collection_ms = read_collection_ms(sys.argv[2])
        if collection_ms is not None:
            collection_energy = energy_mj(power["usb_send"], collection_ms)

    printing(rows, collection_ms, collection_energy)
    save_csv(rows, os.path.join(here, "energy.csv"))