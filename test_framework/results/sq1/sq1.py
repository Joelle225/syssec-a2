# Script that analyses the log after exp_sq1 is performed SQ1 and gets the results in a CSV file
# SQ1: how do measurement time and energy scale with the size of the attested code?

import sys, statistics as stats
import matplotlib.pyplot as plt

# Settings
CPU_FREQ = 150_000_000 # Hz, Pico
POWER_MW = 12.740 * 5.0 # From memory_energy_figures/power_numbers.csv, 63.7 mW

CYCLES_PER_MICROSECONDS = CPU_FREQ // 1_000_000 # 150

# Reading the logs
# hashed length: Durations of records
durations = {}
for path in sys.argv[1:]:
    for line in open(path):
        # Drop the timestamp added while logging
        text = line.split()[-1] if line.split() else ""
        if text.startswith("measured,"):
            # Split text into each record field: measured,seq_nr,hashed length,timestamp,duration,hash, hmac
            contents = text.split(",")

            # Set the duration to the bytes that were hashed for this collect's size
            # Get the duration for the current record and append it to the list of durations for this size
            durations.setdefault(int(contents[2]), []).append(int(contents[4]))

hashed_length = sorted(durations)
# n = number of measurement, median, min/max = the range, stdev = how much durations vary
print("hashed_len,n,median_us,min_us,max_us,stdev_us,cycles_per_byte,energy_uJ")
# Stats for each hashed length
for l in hashed_length:
    d = durations[l]
    median = stats.median(d)
    # median duation in us * cycles per us / bytes
    cycles_per_byte = median * CYCLES_PER_MICROSECONDS / l
    # power * median duation in us / 1000 = microjoules
    uj = POWER_MW * median / 1000

    print(f"{l},{len(d)},{median},{min(d)},{max(d)},{stats.pstdev(d):.1f}," 
         f"{cycles_per_byte:.2f},{uj:.1f}")

# Convert the results to straight lines
# (length, duration) pairs
xs = [l for l in hashed_length for _ in durations[l]]
ys = [v for l in hashed_length for v in durations[l]]
# b (slope) = cost per byte of hashing, a = fixed cost of measurement (hmac over 48 bytes and storing the record)
b, a = stats.linear_regression(xs, ys)
print(f"fit: {a:.0f} microseconds overhead + {b * 1024:.0f} microseconds per KB", file=sys.stderr)

# Convert to KB and MS
figure, ax = plt.subplots(1, 2, figsize=(10,4))
# Scatter to make the linear increase readable
ax[0].scatter([x / 1024 for x in xs], [y / 1000 for y in ys], s=12, label="measurements")
line_x = [0, max(hashed_length)]
ax[0].plot([x / 1024 for x in line_x], [(a + b * x) / 1000 for x in line_x], "--", label=f"fit: {b * 1024:.0f} microseconds per KB")
ax[0].set(xlabel="Hashed length (KB)", ylabel="duration (ms)", title="Measurement time")
ax[0].legend()

# Line plot with markers
ax[1].plot([l // 1024 for l in hashed_length], [stats.median(durations[l]) * CYCLES_PER_MICROSECONDS / l for l in hashed_length], "o-")
ax[1].set(xlabel="Hashed length (KB)", ylabel="cycles per byte", title="Cost per byte")
# Makes the samll difference obvious
ax[1].set_ylim(0, 75)

figure.tight_layout()
figure.savefig("sq1_measurement_cost.png", dpi=150)
