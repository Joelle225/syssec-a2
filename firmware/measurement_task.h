#ifndef MEASUREMENT_TASK_H
#define MEASUREMENT_TASK_H

#include "erasmus_buffer.h"
#include <stdbool.h>
#include <stdint.h>

// Default time between two self-measurements (T_M), in milliseconds
#define MEASUREMENT_TASK_DEFAULT_INTERVAL_MS 5000

// Limits for the runtime parameters
#define MEASUREMENT_TASK_MIN_INTERVAL_MS 100
#define MEASUREMENT_TASK_MAX_INTERVAL_MS 4000000

// Sets up the ring buffer and the measurement parameters, then starts the
// hardware timer due every interval_ms.
void measurement_task_start(uint32_t interval_ms);

// Called from the main loop. If the timer has marked a measurement as due,
// it runs it takes one measurement and pushed the record into the buffer.
void measurement_task_poll(void);

const struct erasmus_buffer *measurement_task_get_buffer(void);

// Changes how many bytes of flash, from XIP_BASE, the next measurements hash.
// Returns false if the value is 0 or larger than flash.
bool measurement_task_set_hashed_len(uint32_t hashed_len);

// Changes T_M.Restarts the timer, so the next measurement is interval_ms after
// this call. Returns false (and changes nothing) if the value is out of
// range.
bool measurement_task_set_interval(uint32_t interval_ms);

// Current parameters
uint32_t measurement_task_get_interval(void);
uint32_t measurement_task_get_hashed_len(void);
bool measurement_task_is_enabled(void);

// Turns self-measurement on or off.
// buffer and sequence numbers are kept. When turned on, the next measurement
// is interval_ms later.
void measurement_task_set_enabled(bool enabled);

#endif