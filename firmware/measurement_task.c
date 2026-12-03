#include "measurement_task.h"
#include "pico/stdlib.h"
#include <inttypes.h>
#include <stdbool.h>
#include <stdio.h>

static repeating_timer_t measure_timer;
static uint32_t interval_ms = MEASUREMENT_TASK_DEFAULT_INTERVAL_MS;

// Set by the timer interrupt, read and cleared by the main loop.
static volatile bool measure_due = false;

// Called by the SDK's timer interrupt once every interval_ms, only marks that a
// measurement is due
static bool measure_timer_callback(repeating_timer_t *rt) {
    (void)rt; // required by add_repeating_timer_ms
    measure_due = true;
    return true;
}

void measurement_task_start(uint32_t new_interval_ms) {
    interval_ms = new_interval_ms;

    // Negative delay (same as periodic_app_task.c)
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

    // Phase 1: no measurement yet, just show timestamp
    uint64_t now = time_us_64();
    printf("tick,%" PRIu64 "\n", now);
}