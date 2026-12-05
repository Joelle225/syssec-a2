#include "command_handler.h"
#include "periodic_app_task.h"

#include "hardware/sync.h" // For save_and_disable_interrupts and restore_interrupts
#include "pico/stdlib.h"

#include "measurement_task.h"
#include <stdio.h>
#include <string.h>

#define COMMAND_MAX_LENGTH 128
#define COMMAND_MAX_TIME                                                       \
    200000 // Maximum period in microseconds for set_period and block_execution
           // commands

static char command_buffer[COMMAND_MAX_LENGTH];
static size_t command_buffer_index = 0;

static void process_command(const char *command) {
    unsigned long new_value;

    // If you wish to add more commands, just add another else if block here
    if (strcmp(command, "reset") == 0) {
        periodic_app_task_reset_results();
        printf("done\n");
    } else if (strcmp(command, "stats") == 0) {
        periodic_app_task_print_result();
        // Read unsigned long and set the period
    } else if (sscanf(command, "set_period %lu", &new_value) == 1) {
        if (new_value > COMMAND_MAX_TIME || new_value == 0) {
            printf("error,Period is too long or zero. Maximum is %d "
                   "microseconds.\n",
                   COMMAND_MAX_TIME);
            return;
        }
        periodic_app_task_set_period((uint32_t)new_value);
        printf("done\n");
    } else if (sscanf(command, "block_execution %lu", &new_value) == 1) {
        // Simulates the time taken to hash an erasmus record, interrupts turned
        // off while busy
        if (new_value > COMMAND_MAX_TIME || new_value == 0) {
            printf("error,Block time is too long or zero. Maximum is %d "
                   "microseconds.\n",
                   COMMAND_MAX_TIME);
            return;
        }

        // Block execution for the specified time
        uint32_t save = save_and_disable_interrupts();
        busy_wait_us(new_value); // sleep_us would wait for an interrupt, which
                                 // we just disabled
        restore_interrupts(save);

        printf("done\n");
    }

    else if (sscanf(command, "set_interval %lu", &new_value) == 1) {
        // Changes T_M (milliseconds), takes effect from the next measurement
        if (!measurement_task_set_interval((uint32_t)new_value)) {
            printf("error,Interval must be %d to %d milliseconds.\n",
                   MEASUREMENT_TASK_MIN_INTERVAL_MS,
                   MEASUREMENT_TASK_MAX_INTERVAL_MS);
            return;
        }
        printf("done\n");
    } else if (sscanf(command, "set_hashed_len %lu", &new_value) == 1) {
        // Changes how many bytes of flash are hashed, from the next measurement
        if (!measurement_task_set_hashed_len((uint32_t)new_value)) {
            printf("error,Hashed length must be 1 to %d bytes.\n",
                   PICO_FLASH_SIZE_BYTES);
            return;
        }
        printf("done\n");
    } else if (strcmp(command, "params") == 0) {
        // Prints the current measurement parameters
        printf("params,%lu,%lu\n",
               (unsigned long)measurement_task_get_interval(),
               (unsigned long)measurement_task_get_hashed_len());
    } else {
        printf("error,unknown command: %s\n", command);
    }
}

void command_handler_poll(void) {
    int c;
    // Handle each incoming character
    while ((c = getchar_timeout_us(0)) != PICO_ERROR_TIMEOUT) {
        // If we receive an enter, process the command
        if (c == '\n' || c == '\r') {
            // Ignore empty line if a terminal sends both \r and \n, we only
            // want to process once
            if (command_buffer_index > 0) {
                command_buffer[command_buffer_index] =
                    '\0'; // Finish the C string by null-terminating it
                process_command(command_buffer);
                command_buffer_index = 0; // Reset for next command
            }
        } else if (command_buffer_index < COMMAND_MAX_LENGTH - 1) {
            // Adds the character to the buffer if there's space, otherwise
            // ignore it
            command_buffer[command_buffer_index++] =
                (char)c; // Store the character in the buffer if there's space
        } else {
            printf("error,Command buffer overflow. Command too long.\n");
            command_buffer_index =
                0; // Reset the buffer index to avoid overflow
        }
    }
}
