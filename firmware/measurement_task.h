#ifndef MEASUREMENT_TASK_H
#define MEASUREMENT_TASK_H

#include "erasmus_buffer.h"
#include <stdint.h>

// Default time between two self-measurements (T_M), in milliseconds
#define MEASUREMENT_TASK_DEFAULT_INTERVAL_MS 5000

// Sets up the ring buffer and the measurement parameters, then starts the
// hardware timer due every interval_ms.
void measurement_task_start(uint32_t interval_ms);

// Called from the main loop. If the timer has marked a measurement as due,
// it runs it takes one measurement and pushed the record into the buffer.
void measurement_task_poll(void);

const struct erasmus_buffer *measurement_task_get_buffer(void);

#endif