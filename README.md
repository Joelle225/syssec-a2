## 0. HMAC key
We have just stored the key in the repo directly since this is an experiment.

If the key is modified, regenerate the C header with:

```bash
xxd -r -p hmac_key.hex | xxd -i -n HMAC_KEY > key.h
```

---

## 1. Repo layout
- build/ - Pico build files built with cMake
- common/ - Shared files between the different programs
- docs/ - Documentation files
- firmware/ - Firmware files that build the flashable program for the Pico
- prover/ - The prover program
- report/ - Report files, mainly the project's proposal
- test_framework/ - The framework used to run the tests for the Erasmus protocol
- tests/ - Collection of tests used to check function implementations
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

## 4. Flash the firmware
- Hold the BOOTSEL button on the board while plugging in the USB.
- Copy the .uf2 file in build/ to the drive called RP2350.

## 5. Serial output
- Add yourself to the uucp grouped with: sudo usermod -aG uucp $USER
- Log out/restart to efficiate the changes
- While the Pico is plugged in, run: 

```bash
picocom /dev/ttyACM0
```

This gives you output from the Pico to the terminal.
To exit, use ctrl+a and then ctrl+x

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

## 7. Running the host-side tests (for the erasmus protocol)
- Run this to compile the tests: 

```bash
gcc -std=c11 -Wall -Wextra -I common tests/test_protocol.c common/erasmus_protocol.c -o tests/test_protocol
```

- Then run the compiled programme with:

```bash
./tests/test_protocol
```

- Check with Python 

```bash
python3 tests/test_protocol_py_check.py
```

## 8. Debug probe


## 10. Troubleshooting
Ask Thomas