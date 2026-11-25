# Tools we are using for the project

## Hardware
- Raspberry Pi Pico 2
- Raspberry Pi Debug Probe 

## Prover
- Pico SDK - libraries and build settings
- picotool - to build programs for the Pico
- arm-none-eabi-gcc - compiler for the Pico's ARM processor
- arm-none-eabi-newlib - C library for the Pico
- Cmake - generates the build files
- picocom - for reading output from /dev/ttyACM0

### Debug probe
- OpenOCD - translates GDB requests, runs on server port 3333
- arm-none-eabi-gdb - debugger