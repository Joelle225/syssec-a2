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


def save_log(port, filename):
    pico = open_port(port)
    log_file = open(filename, "a")

    try:
        while True:
            # read one line - wait 1sec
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
    if len(sys.argv) != 3:
        print("Usage: py test_framework/serial_log.py COM4 test_framework/pico_log.txt")
        sys.exit(1)

    port = sys.argv[1]
    filename = sys.argv[2]
    save_log(port, filename)