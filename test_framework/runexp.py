# serial experiment run xoxoxoxoxo

# what is happening here
# we run many experiments in a row using csv -> donmt need to spam core
# runexp_settings holds the real experiment 3 sizes 
# runexp_test is just a test 


import argparse
import csv
import sys

import core


# empty box
class Settings:
    pass


def read_runexp_args():
    parser = argparse.ArgumentParser(description="Run many ERASMUS experiments from a csv file")
    parser.add_argument("--runexp", required=True, help="the csv file with one experiment per line")
    parser.add_argument("--port", help="COM port of the pico, for example COM5")
    parser.add_argument("--image", help="the firmware .bin that is on the pico")
    parser.add_argument("--fake", action="store_true", help="use the fake pico, no board needed")
    args = parser.parse_args()
    return args


def read_runexp_file(path):
    rows = []
    runexp_file = open(path, newline="")
    reader = csv.DictReader(runexp_file)
    for row in reader:
        rows.append(row)
    runexp_file.close()
    return rows


def make_settings(row, args):
    settings = Settings()

    # csv line
    settings.name = row["name"]
    settings.hashed_len = int(row["hashed_len"])
    settings.tm_ms = int(row["tm_ms"])
    settings.tc_s = float(row["tc_s"])
    settings.repetitions = int(row["repetitions"])
    settings.k = int(row["k"])

    # command line
    settings.port = args.port
    settings.image = args.image
    settings.fake = args.fake

    return settings


def runexp(args):
    rows = read_runexp_file(args.runexp)
    print(f"found {len(rows)} experiments in {args.runexp}")

    folders = []
    skipped = []
    number = 0

    for row in rows:
        number = number + 1
        print(f"--- experiment {number} of {len(rows)}: {row['name']} ---")

        settings = make_settings(row, args)

        # bad settings skip
        if not core.check_settings(settings):
            print(f"skipping {settings.name}, the settings are wrong")
            skipped.append(settings.name)
            continue

        folder = core.core(settings)
        folders.append(folder)

    return folders, skipped


def printing(folders, skipped):
    print("")
    print(f"finished {len(folders)} experiments")
    for folder in folders:
        print(f"  {folder}")

    if len(skipped) > 0:
        print(f"skipped {len(skipped)} experiments")
        for name in skipped:
            print(f"  {name}")


if __name__ == "__main__":
    args = read_runexp_args()

    # fake pico no port
    if not args.fake and args.port is None:
        print("give the COM port with --port, for example --port COM5")
        sys.exit(1)

    folders, skipped = runexp(args)
    printing(folders, skipped)