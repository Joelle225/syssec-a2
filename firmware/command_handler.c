#include "command_handler.h"
#include "erasmus_buffer.h"
#include "periodic_app_task.h"

// For testing
#include "erasmus_measure.h"
#include "hardware/regs/addressmap.h"

extern unsigned char HMAC_KEY[];
extern unsigned int HMAC_KEY_len;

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

// TODO: Temporary global test record buffer, comment out when we have the
// actual buffer
static struct erasmus_buffer main_record_buffer;
static uint32_t test_sequence_number =
    0; // Global sequence number for test records

static void collect_erasmus_records(uint32_t count) {
    // TODO: Get the real global record buffer, wait for accessor function

    // We avoid storing this on the stack to prevent stack overflow
    static struct erasmus_record
        out[ERASMUS_BUFFER_CAPACITY]; // Buffer to hold the collected records

    // Stop interrupts while collecting records
    uint32_t save = save_and_disable_interrupts();
    // Collect the specified number of records
    uint32_t records_collected =
        erasmus_buffer_get_latest(&main_record_buffer, count, out);
    restore_interrupts(save);

    // Tells the verifier how many records were collected
    printf("collect,%lu\n", (unsigned long)records_collected);

    // Print the collected records serialized
    for (uint32_t i = 0; i < records_collected; i++) {
        // Serialize the record
        uint8_t serialized_record[ERASMUS_RECORD_SIZE];
        record_serialize(&out[i], serialized_record);

        // Print the serialized record in hex format
        char line[2 * ERASMUS_RECORD_SIZE +
                  1]; // Buffer to hold the hex representation of a serialized
                      // record

        for (size_t j = 0; j < ERASMUS_RECORD_SIZE; j++) {
            // Convert each byte to hex and append to the line
            // &line[2*j] is the address in the line buffer where the next two
            // hex characters will be written 3 is the maximum number of
            // characters to write (2 for the hex representation and 1 for the
            // null terminator) %02x formats the byte as a two-digit hexadecimal
            // number, with leading zeros if necessary serialized_record[j] is
            // the byte to be converted to hex
            snprintf(&line[2 * j], 3, "%02x", serialized_record[j]);
        }
        printf("record,%s\n", line); // Add a newline after each record
    }
}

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
    } else if (sscanf(command, "set_interval %lu", &new_value) == 1) {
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
        printf("params,%lu,%lu,%d\n",
               (unsigned long)measurement_task_get_interval(),
               (unsigned long)measurement_task_get_hashed_len(),
               measurement_task_is_enabled() ? 1 : 0);
    } else if (strcmp(command, "measuring off") == 0) {
        measurement_task_set_enabled(false);
        printf("Stopped measurment\n");
    } else if (strcmp(command, "measuring on") == 0) {
        measurement_task_set_enabled(true);
        printf("Started measurment\n");
    } else if (sscanf(command, "collect %lu", &new_value) == 1) {
        // Collects the specified number of erasmus records and prints them
        // serialized
        if (new_value > (unsigned long)ERASMUS_BUFFER_CAPACITY ||
            new_value == 0) {
            printf("error,Collect count is too large or zero. Maximum is %d "
                   "records.\n",
                   ERASMUS_BUFFER_CAPACITY);
            return;
        }
        collect_erasmus_records((uint32_t)new_value);
    } else if (sscanf(command, "test_push %lu", &new_value) == 1) {
        // TODO: Just for tests - Pushes some test records into the test
        // buffer

        // Doubled capacity to test the ring buffer
        if (new_value > (unsigned long)ERASMUS_BUFFER_CAPACITY * 2UL ||
            new_value == 0) {
            printf("error,test_push record count must be 1 to %d records.\n",
                   ERASMUS_BUFFER_CAPACITY * 2);
            return;
        }

        erasmus_buffer_init(&main_record_buffer); // Initialize the test buffer

        // Push the number of test records into the buffer
        for (uint32_t i = 0; i < new_value; i++) {
            struct erasmus_record temp_record;
            uint64_t timestamp =
                time_us_64(); // Get the current timestamp in microseconds
            int result = erasmus_measure((const uint8_t *)XIP_BASE, 16 * 1024,
                                         test_sequence_number, timestamp,
                                         HMAC_KEY, HMAC_KEY_len, &temp_record);
            if (result != ERASMUS_MEASURE_OK) {
                printf("error,Failed to create test record (%d).\n", result);
                return;
            }
            // Push the record into the buffer
            erasmus_buffer_push(&main_record_buffer, &temp_record);
            test_sequence_number++; // Increment the sequence number for the
                                    // next record
        }
        printf("done\n");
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
