#include "measurement_task.h"
#include "erasmus_buffer.h"
#include "erasmus_measure.h"
#include "erasmus_protocol.h"
#include "hardware/regs/addressmap.h"
#include "hardware/sync.h"
#include "key.h"
#include "pico/stdlib.h"
#include <inttypes.h>
#include <stdbool.h>
#include <stdio.h>

static struct erasmus_buffer record_buffer;
static repeating_timer_t measure_timer;
static uint32_t interval_ms = MEASUREMENT_TASK_DEFAULT_INTERVAL_MS;
static uint32_t hashed_len;
static uint32_t next_seq = 0; // seq number of next record
static bool enabled = false;

// Provided by the SDK's linker script: the first address after our program in
// flash
extern char __flash_binary_end;

// Set by the timer interrupt, read and cleared by the main loop.
static volatile bool measure_due = false;

const struct erasmus_buffer *measurement_task_get_buffer(void) {
    return &record_buffer;
}

// Called by the SDK's timer interrupt once every interval_ms, only marks that a
// measurement is due
static bool measure_timer_callback(repeating_timer_t *rt) {
    (void)rt; // required by add_repeating_timer_ms
    measure_due = true;
    return true;
}

// Prints bytes as lowercase hex, two characters per byte
static void print_hex(const uint8_t *data, size_t len) {
    for (size_t i = 0; i < len; i++) {
        printf("%02x", data[i]);
    }
}

static void run_measurement(void) {

    struct erasmus_record record;

    uint32_t saved_interrupts = save_and_disable_interrupts();
    uint64_t start_micsec = time_us_64();

    int result =
        erasmus_measure((const uint8_t *)XIP_BASE, hashed_len, next_seq,
                        start_micsec, HMAC_KEY, HMAC_KEY_len, &record);

    if (result == ERASMUS_MEASURE_OK) {
        erasmus_buffer_push(&record_buffer, &record);
        next_seq++;
    }

    uint64_t end_micsec = time_us_64();
    restore_interrupts(saved_interrupts);

    if (result != ERASMUS_MEASURE_OK) {
        perror("error,Measurement failed with code");
        return;
    }

    // measured,seq,hashed_len,timestamp,duration,hash,hmac
    printf("measured,%" PRIu32 ",%" PRIu32 ",%" PRIu64 ",%" PRIu64 ",",
           record.sequence_nr, record.hashed_len, record.timestamp_micsec,
           end_micsec - start_micsec);
    print_hex(record.hash, ERASMUS_HASH_SIZE);
    printf(",");
    print_hex(record.hmac, ERASMUS_HMAC_SIZE);
    printf("\n");
}

void measurement_task_start(uint32_t new_interval_ms) {

    erasmus_buffer_init(&record_buffer);
    next_seq = 0;

    hashed_len = (uint32_t)((uintptr_t)&__flash_binary_end - XIP_BASE);

    interval_ms = new_interval_ms;
    enabled = true;

    if (!add_repeating_timer_ms(-(int32_t)interval_ms, measure_timer_callback,
                                NULL, &measure_timer)) {
        printf("error,Failed to start the measurement timer\n");
    }
}

void measurement_task_poll(void) {
    if (!measure_due) {
        return;
    }
    measure_due = false;

    run_measurement();
}

uint32_t measurement_task_get_interval(void) { return interval_ms; }

uint32_t measurement_task_get_hashed_len(void) { return hashed_len; }

bool measurement_task_set_interval(uint32_t new_interval_ms) {
    if (new_interval_ms < MEASUREMENT_TASK_MIN_INTERVAL_MS ||
        new_interval_ms > MEASUREMENT_TASK_MAX_INTERVAL_MS) {
        return false;
    }

    interval_ms = new_interval_ms;
    if (enabled) {
        cancel_repeating_timer(&measure_timer);
        measure_due = false;
        if (!add_repeating_timer_ms(-(int32_t)interval_ms,
                                    measure_timer_callback, NULL,
                                    &measure_timer)) {
            printf("error,Failed to start the measurement timer\n");
        }
    }

    return true;
}

bool measurement_task_set_hashed_len(uint32_t new_hashed_len) {
    if (new_hashed_len == 0 || new_hashed_len > PICO_FLASH_SIZE_BYTES) {
        return false;
    }

    // Read by the next measurement, records already stored keep their value
    hashed_len = new_hashed_len;
    return true;
}

bool measurement_task_is_enabled(void) { return enabled; }

void measurement_task_set_enabled(bool new_enabled) {

    if (new_enabled == enabled) {
        return;
    }

    enabled = new_enabled;
    if (enabled) {
        if (!add_repeating_timer_ms(-(int32_t)interval_ms,
                                    measure_timer_callback, NULL,
                                    &measure_timer)) {
            printf("error,Failed to start the measurement timer\n");
        }
    } else {
        cancel_repeating_timer(&measure_timer);
        measure_due = false;
    }
}