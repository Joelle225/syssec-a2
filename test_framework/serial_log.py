# pico prints and i save in .txt

import sys
import time

import serial


def open_port(port):
    print(f"Waiting for {port}...")

    while True:
        try:
            pico = serial.Serial(port, 115200, timeout=1)
            print(f"Connected to {port}")
            return pico
        except serial.SerialException:
            time.sleep(0.5)


def write_line(log_file, text):
    # time, space, text
    now = time.time()
    log_file.write(f"{now:.6f} {text}\n")

    # save instantly
    log_file.flush()
    print(text)


def read_for(pico, log_file, seconds):
    # keep reading and logging for this many seconds
    start = time.time()
    while time.time() - start < seconds:
        line = pico.readline()

        # no input
        if line == b"":
            continue

        text = line.decode(errors="replace").strip()
        write_line(log_file, text)


def run_script(pico, log_file, script_name):
    script_file = open(script_name)
    commands = script_file.readlines()
    script_file.close()

    for command in commands:
        command = command.strip()

        # skip empty lines and comments
        if command == "" or command.startswith("#"):
            continue

        if command.startswith("wait"):
            seconds = float(command.split()[1])
            read_for(pico, log_file, seconds)
        else:
            pico.write(f"{command}\n".encode())

            # > == sent
            write_line(log_file, f"> {command}")

            read_for(pico, log_file, 1)

    print("Script finished")


def save_log(port, filename, script_name):
    pico = open_port(port)
    log_file = open(filename, "w")

    try:
        # script sent command + stop
        if script_name is not None:
            run_script(pico, log_file, script_name)
            print(f"The log is saved in {filename}")

        # no script
        while script_name is None:
            line = pico.readline()
            # no input
            if line == b"":
                continue

            text = line.decode(errors="replace").strip()
            now = time.time()
            log_file.write(f"{now:.6f} {text}\n")

            # save instantly 
            log_file.flush()
            print(text)

    except KeyboardInterrupt:
        print(f"Stopped. The log is saved in {filename}")
    except serial.SerialException:
        print("Lost the connection to the Pico (unplugged?)")

    log_file.close()
    pico.close()


if __name__ == "__main__":
    if len(sys.argv) != 3 and len(sys.argv) != 4:
        print("Usage: py test_framework/serial_log.py COM5 test_framework/pico_log.txt [test_framework/commands.txt]")
        sys.exit(1)

    port = sys.argv[1]
    filename = sys.argv[2]

    # or no script 
    script_name = None
    if len(sys.argv) == 4:
        script_name = sys.argv[3]

    save_log(port, filename, script_name)