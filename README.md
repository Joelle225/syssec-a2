Demo Video contained in SSS.tar.gz

## 0. HMAC key
We have just stored the key in the repo directly since this is an experiment.

If the key is modified, regenerate the C header with:

```bash
xxd -r -p hmac_key.hex | xxd -i -n HMAC_KEY > common/key.h
```

---

## 1. Repo layout
- build/ - Pico build files built with cMake
- common/ - Shared files between the different programs
- docs/ - Documentation files
- firmware/ - Firmware files that build the flashable program for the Pico
- memory_energy_figures - scripts and results for testing
- report/ - Report files, mainly the project's proposal
- test_framework/ - The framework used to run the tests for the Erasmus protocol
- tests/ - Collection of tests used to check function implementations
- tools/ - Tools used for various purposes
- verifier/ - The verifier program

## 2. Install the toolchain
Thomas did this on Arch Linux, so ymmv. 
Adapt this to your distro/OS.

### 2.1 Packages
These names are likely different on other distros/OSs.

```bash
sudo pacman -S --needed base-devel cmake git python arm-none-eabi-gcc arm-none-eabi-binutils arm-none-eabi-newlib arm-none-eabi-gdb picocom
```

### 2.2 Pico SDK
- Clone the SDK 
- Check out the latest release, currently 2.3.1
- Include the Wi-Fi driver

Replace <folder of choice> with where you want the SDK.

```bash
git clone https://github.com/raspberrypi/pico-sdk.git <folder of choice>
cd <folder of choice>
git checkout 2.3.1
git submodule update --init
```

### 2.3 Export the SDK to your terminal
```bash
echo 'export PICO_SDK_PATH=<folder of choice>' >> ~/.bashrc
```
- Then open a new terminal.

### 2.4 Install picotool
Just let the first build install this.

## 3. Build the firmware
```bash
cmake -S firmware -B build
cmake --build build -j$(nproc)
```

### 3.1 Making changes to the firmware
- Whenever you create a new file for the firmware, you have to add it in the firmware/CMakeLists.txt as well. Specifically in add_executable().
- If you want access to the Pico libraries for the new files in your IDE, build the firmware (this also removes the errors).

## 3.2 Cleaning the Pico for tests
- Nuke the board with tools/nuke_universal.uf2 or picotool:
```bash
picotool erase
```

## 4. Flash the firmware
- Hold the BOOTSEL button (it's the only one) on the board while plugging in the USB.
- Copy the .uf2 file in build/ to the drive called RP2350.

## 5. Serial output
- Add yourself to the uucp grouped with: sudo usermod -aG uucp $USER
- Log out/restart to efficiate the changes
- Install picocom:
```bash
sudo pacman -S picocom
```

- While the Pico is plugged in, run (echo so you can see input): 
```bash
picocom --echo /dev/ttyACM0
```

This gives you output from the Pico to the terminal.
To exit, use ctrl+a and then ctrl+x

### 5.1. Supported commands
See formats.md

## 6. Make changes to your IDE
This gives you support for the Pico's compile commands in your IDE (VS Code) for the C/C++ extension.
- Import "build/compile_commands.json" which is created by building the firmware. 
- Add this to your configurations list in your .vscode/c_cpp_properties.json file:
```jsonc
{
    "name": "Pico",
    "compileCommands": "${workspaceFolder}/build/compile_commands.json",
    "compilerPath": "/usr/bin/arm-none-eabi-gcc",
    "includePath": ["${workspaceFolder}/common"],
    "cStandard": "c11",
    "intelliSenseMode": "linux-gcc-arm"
}
```

### 6.1 Updating libraries with new headers
If you want your IDE to discover and use the new headers, simply rebuild the firmware using CMAKE.


## 7. Using picocom for logging and check a record
1. Start a log session, collect k records and quit ctrl+a + ctrl+x:
```bash
picocom --echo --logfile session.log /dev/ttyACM0
```
Output to /session.log
2. Decode the record:
```bash
python3 -c "import struct,sys; d=bytes.fromhex(sys.argv[1].split(',')[1]); s,l,t,h,m=struct.unpack('<IIQ32s32s',d); print('seq',s,'len',l,'ts',t); print('hash',h.hex()); print('hmac',m.hex())" "<paste record here>"
```
3. Use the numbers from 2. to calculate the expected values
```bash
python3 tools/reference_measure.py build/erasmus_prover.bin --length <len> --seq <seq> --ts <ts>
```
4. Compare 2. and 3.

## 8. Running the verifier and test framework
The test framework owns the /dev/ttyACM0 port and communicates with the prover over. It logs the output so that the verifer can later access it.

From the repo root, with the firmware flashed (please make sure you have run `pip install -r requirements.txt`), run the following:
```bash
# one run
python3 test_framework/core.py --port /dev/ttyACM0 --image build/erasmus_prover.bin \
    --hashed-len 65536 --tm-ms 1000 --tc-s 10 --repetitions 5 --k 50 --name test
# one run per row of a CSV (columns: name,hashed_len,tm_ms,tc_s,repetitions,k)
python3 test_framework/runexp.py --runexp test_framework/runexp_settings.csv --port /dev/ttyACM0 --image build/erasmus_prover.bin
```
The verifier runs by itself after each run. Results go to `test_framework/results/<name>_<time>/` (`pico_log.txt`, `parameters.txt`, `collections.csv`). Add `--fake` to try it without a Pico.

## 9. Using the Pico's Wi-Fi  
Wi-FI was cut for time.
---
The Pico's SDK uses lwIP, which requires a file called lwipopts.h for configuration. Ours is located in firmware/
It was retrieved from raspberrypi/pico-examples pico_w/wifi/wifi_scan/lwipopts.h and pico_w/wifi/lwipopts_examples_common.h, after which we merged it.

## 50. Debug probe (ask Thomas if you need it)
### 50.1. Install OpenOCD
Essentially acts as a server that the Pico connects to that allows us to use the probe for debugging.

- (this is down atm.) The package (for Arch) is openocd-raspberrypi-git
- Use this package instead: openocd-git
- Varify that its been installed with:
```bash
openocd --version
ls /usr/share/openocd/scripts/target/rp2350.cfg
```

### 50.2. Connect the debug probe
- Connect the debug to debug cable to the probe (D connector) and Pico
- Connect both devices to your computer

### 50.3. Build the firmware with debug info
Build:
```bash
cmake -S firmware -B build-debug -DCMAKE_BUILD_TYPE=Debug
cmake --build build-debug -j$(nproc)
```

And flash (may need sudo):
```bash
openocd -f interface/cmsis-dap.cfg -f target/rp2350.cfg -c "adapter speed 5000" \
        -c "program build-debug/erasmus_prover.elf verify reset exit"
```

### 50.4. Debugging with GDB
- Start OpenOCD with:
```bash
openocd -f interface/cmsis-dap.cfg -f target/rp2350.cfg -c "adapter speed 5000"
```

- Open a new terminal/tab and start GDB
```bash
arm-none-eabi-gdb build-debug/erasmus_prover.elf
```

- Open a local connection:
```bash
target remote localhost:3333
```

- Reset the Pico:
```bash
monitor reset init
break main
continue
```

- Be careful when it comes to sleep, set a breakpoint after the function and use continue. The debugger stops the CPU meaning that the sleep timer never goes down.

### 50.10. Some nice GDB commands
| Command | What it does|
|---------|-------------|
| break file.c:42 | Creates a breakpoint that pauses the program at line 42 |
| continue (c) |  Lets the program run until the next breakpoint |
| next (n) | Runs the next line, steps over function calls |
| step (s) | Runs the next line, including function calls |
| print var | Prints the value of a variable | 

### 50.90 (completed) Initial hw setup
Current fw version is 2.3.1
- Get the firmware from (.uf2 file): https://github.com/raspberrypi/debugprobe.git

## 90. Troubleshooting
Ask Thomas

## 99. Other
### Running the host-side tests (for the erasmus protocol)
- Run this to compile the tests: 
```bash
gcc -std=c11 -Wall -Wextra -I common tests/test_protocol.c common/erasmus_protocol.c -o tests/test_protocol
```

- Then run the compiled programme with:
```bash
./tests/test_protocol
```

- Check with Python:
```bash
python3 tests/test_protocol_py_check.py
```
## Demo can be found in the SSS.tar.gz in the repo root, as well as here: https://we.tl/t-df8AZCviOkFMLswL
