# shows how much flash and RAM pico code use
# reads .map file -> list of everything 

import os
import sys

# memory pico
FLASH_START = 0x10000000
FLASH_SIZE = 4 * 1024 * 1024
RAM_START = 0x20000000
RAM_SIZE = 520 * 1024

# one record - 80 bytes, ring buffer holds 500
RECORD_SIZE = 80
BUFFER_RECORDS = 500

# from stack_check 
STACK_USED = 1508
STACK_SIZE = 2048

# the part only erasmus_measure uses
MEASURE_STACK = 810


def find_group(section, filename):
    # what part of code did that
    if "stack" in section or "heap" in section:
        return "Stack and heap"

    # windows paths can have \ instead of / dont confuse
    filename = filename.replace("\\", "/")

    if "mbedtls" in filename:
        return "Crypto library (mbedtls)"
    if "/common/erasmus_" in filename:
        return "Our code (common)"
    if "cyw43" in filename:
        return "Wi-Fi chip driver"
    # c libs files
    if ".a(" in filename:
        return "C library (printf, memcpy...)"

    # firnmaware files are just inside erasmus erasmus prover dir 
    after = filename.split("erasmus_prover.dir/")[-1]
    if "/" not in after:
        return "Our code (firmware)"

    return "Pico SDK (USB, timers, start-up)"


def read_map(map_path):
    flash = {}
    ram = {}

    map_file = open(map_path)
    lines = map_file.readlines()
    map_file.close()

    started = False
    section = ""

    for line in lines:
        if line.startswith("Linker script and memory map"):
            started = True
            continue
        if not started:
            continue

        parts = line.split()
        if len(parts) == 0:
            continue

        # .text.main
        if parts[0].startswith("."):
            section = parts[0]

        # lines to keep
        if len(parts) < 3:
            continue
        if not parts[-3].startswith("0x") or not parts[-2].startswith("0x"):
            continue

        address = int(parts[-3], 16)
        size = int(parts[-2], 16)
        filename = parts[-1]

        if size == 0:
            continue

        group = find_group(section, filename)

        #  piece in flash or in ram?
        if address >= FLASH_START and address < FLASH_START + FLASH_SIZE:
            if group not in flash:
                flash[group] = 0
            flash[group] = flash[group] + size
        elif address >= RAM_START and address < RAM_START + RAM_SIZE:
            if group not in ram:
                ram[group] = 0
            ram[group] = ram[group] + size

    return flash, ram


def printing(title, groups, memory_size):
    total = 0
    for group in groups:
        total = total + groups[group]

    print(f"{title}")
    for group in sorted(groups):
        print(f"  {group:35} {groups[group]:8} bytes")
    percent = total * 100 / memory_size
    print(f"  {'Total':35} {total:8} bytes  ({percent:.1f}% of {memory_size // 1024} KB)")
    print()


def print_records(k):
    buffer_bytes = RECORD_SIZE * BUFFER_RECORDS
    # @todo add the bytes of the collection answer header
    collection_bytes = RECORD_SIZE * k

    print("RECORDS")
    print(f"  one record                          {RECORD_SIZE:8} bytes")
    print(f"  ring buffer ({BUFFER_RECORDS} records)           {buffer_bytes:8} bytes")
    print(f"  one collection ({k} records)         {collection_bytes:8} bytes")
    print()


def print_stack():
    free_bytes = STACK_SIZE - STACK_USED
    percent = STACK_USED * 100 / STACK_SIZE

    print("STACK (core 0)")
    print(f"  used                                {STACK_USED:8} bytes  ({percent:.1f}% of {STACK_SIZE} bytes)")
    print(f"  free                                {free_bytes:8} bytes")
    print(f"  measurement only                    {MEASURE_STACK:8} bytes")
    print()


def save_csv(flash, ram, csv_path):
    # one line per group member
    all_groups = []
    for group in flash:
        all_groups.append(group)
    for group in ram:
        if group not in all_groups:
            all_groups.append(group)

    csv_file = open(csv_path, "w")
    csv_file.write("part,flash_bytes,ram_bytes\n")
    for group in sorted(all_groups):
        flash_bytes = flash.get(group, 0)
        ram_bytes = ram.get(group, 0)
        csv_file.write(f"{group},{flash_bytes},{ram_bytes}\n")
    csv_file.close()
    print(f"Saved the table in {csv_path}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: py memory_energy_figures/memory_report.py firmware/build/erasmus_prover.elf.map")
        sys.exit(1)

    map_path = sys.argv[1]
    if not os.path.exists(map_path):
        print(f"Cannot find {map_path}. Did you click Compile Project first?")
        sys.exit(1)

    flash, ram = read_map(map_path)
    printing("FLASH (the program, stays when the power is off)", flash, FLASH_SIZE)
    printing("RAM (working memory)", ram, RAM_SIZE)

    # k = how many records in one collection
    k = 16
    print_records(k)
    print_stack()

    # save the CSV next to this script
    csv_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "memory.csv")
    save_csv(flash, ram, csv_path)