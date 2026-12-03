#include "command_handler.h"
#include "periodic_app_task.h"
#include "erasmus_buffer.h"

#include "pico/stdlib.h"
#include "hardware/sync.h" // For save_and_disable_interrupts and restore_interrupts

#include <string.h>
#include <stdio.h>

#define COMMAND_MAX_LENGTH 128
#define COMMAND_MAX_TIME 200000 // Maximum period in microseconds for set_period and block_execution commands

static char command_buffer[COMMAND_MAX_LENGTH];
static size_t command_buffer_index = 0;

static void collect_erasmus_records(uint32_t count) {
    //TODO: Placeholder for the global record buffer, wait for accessor function
    static struct erasmus_buffer main_record_buffer;

    // We avoid storing this on the stack to prevent stack overflow
    static struct erasmus_record out[ERASMUS_BUFFER_CAPACITY]; // Buffer to hold the collected records

    // Stop interrupts while collecting records
    uint32_t save = save_and_disable_interrupts();
    // Collect the specified number of records
    uint32_t records_collected = erasmus_buffer_get_latest(&main_record_buffer, count, out);
    restore_interrupts(save);

    // Tells the verifier how many records were collected
    printf("collect,%lu\n", (unsigned long)records_collected);

    // Print the collected records serialized
    for (uint32_t i = 0; i < records_collected; i++) {
        // Serialize the record
        uint8_t serialized_record[ERASMUS_RECORD_SIZE];
        record_serialize(&out[i], serialized_record);

        // Print the serialized record in hex format
        printf("record,");
        for (size_t j = 0; j < ERASMUS_RECORD_SIZE; j++) {
            printf("%02x", serialized_record[j]);
        }
        printf("\n");
    }
}
    

static void process_command(const char* command) {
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
            printf("error,Period is too long or zero. Maximum is %d microseconds.\n", COMMAND_MAX_TIME);
            return;
        }
        periodic_app_task_set_period((uint32_t)new_value);
        printf("done\n");
    } else if (sscanf(command, "block_execution %lu", &new_value) == 1) {
        // Simulates the time taken to hash an erasmus record, interrupts turned off while busy
        if (new_value > COMMAND_MAX_TIME || new_value == 0) {
            printf("error,Block time is too long or zero. Maximum is %d microseconds.\n", COMMAND_MAX_TIME);
            return;
        }

        // Block execution for the specified time
        uint32_t save = save_and_disable_interrupts();
        busy_wait_us(new_value); // sleep_us would wait for an interrupt, which we just disabled
        restore_interrupts(save);

        printf("done\n");
    } else if (sscanf(command, "collect %lu", &new_value) == 1) {
        // Collects the specified number of erasmus records and prints them serialized
        if (new_value > (unsigned long)ERASMUS_BUFFER_CAPACITY || new_value == 0) {
            printf("error,Collect count is too large or zero. Maximum is %d records.\n", ERASMUS_BUFFER_CAPACITY);
            return;
        }
        collect_erasmus_records((uint32_t)new_value);
    }
    else {
        printf("error,unknown command: %s\n", command);
    }
}

void command_handler_poll(void) {
    int c;
    // Handle each incoming character
    while ((c = getchar_timeout_us(0)) != PICO_ERROR_TIMEOUT) {
        // If we receive an enter, process the command
        if (c == '\n' || c == '\r') {
            // Ignore empty line if a terminal sends both \r and \n, we only want to process once
            if (command_buffer_index > 0) {
                command_buffer[command_buffer_index] = '\0'; // Finish the C string by null-terminating it
                process_command(command_buffer);
                command_buffer_index = 0; // Reset for next command
            }
        }
        else if (command_buffer_index < COMMAND_MAX_LENGTH - 1) {
                // Adds the character to the buffer if there's space, otherwise ignore it
                command_buffer[command_buffer_index++] = (char)c; // Store the character in the buffer if there's space
        } else {
            printf("error,Command buffer overflow. Command too long.\n");
            command_buffer_index = 0; // Reset the buffer index to avoid overflow
        }
    }    
}
