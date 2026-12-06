# Set the minimum CMake version
cmake_minimum_required(VERSION 3.13)

# Export the commands to a file you can import to your IDE
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

# Specify that the board is the Pico 2W
set(PICO_BOARD pico2_w CACHE STRING "Board type")

# Import SDK, must be before project
include(pico_sdk_import.cmake)

# Following raspberrypi/pico-examples, erasmus=project name, languages to compile: C (our program), C++, ASM
project(erasmus C CXX ASM)
# Set the C standard to C11 (2011), broader compatibility
set(CMAKE_C_STANDARD 11)

# Load the Pico SDK library
pico_sdk_init()

# Add executable with the erasmus_prover name. This is used as the output name
# Neme may be changed later, but remember to also update the target_link_libraries
# New files must be added here if they are used by the prover
# Added the header file here for clarity, we can also add lwipopts.h explicitly after starting issue #7 
add_executable(erasmus_prover 
    main.c 
    ../common/key.h
    ../common/erasmus_protocol.c
    ../common/erasmus_protocol.h
    periodic_app_task.c
    periodic_app_task.h
    command_handler.c
    command_handler.h
    stack_check.c
    stack_check.h
    ../common/erasmus_sha256.c     
    ../common/erasmus_hmac.c       
    ../common/erasmus_measure.c
    ../common/erasmus_buffer.c
    measurement_task.c
    measurement_task.h
)

# This is where folders with headers go
# Makes /common files accessible to prover
target_include_directories(erasmus_prover PRIVATE ../common ${CMAKE_CURRENT_LIST_DIR})

# Include libraries, note the erasmus_prover library which we just created above
target_link_libraries( 
    erasmus_prover 
    pico_stdlib 
    pico_cyw43_arch_none # Necessary for the board's LED TODO: Must be replaced with (pico_cyw43_arch_lwip_threadsafe_background) when WiFi is added in issue #7
    pico_mbedtls
)

# Enable USB output, disable UART output
pico_enable_stdio_usb(erasmus_prover 1)
pico_enable_stdio_uart(erasmus_prover 0) # Disable to isolate printf (uart may change timing), can be enabled later

# Add map/bin/hex/uf2 file
pico_add_extra_outputs(erasmus_prover)