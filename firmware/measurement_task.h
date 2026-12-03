#ifndef MEASUREMENT_TASK_H
#define MEASUREMENT_TASK_H

#include <stdint.h>

// Default time between two self-measurements (T_M), in milliseconds
#define MEASUREMENT_TASK_DEFAULT_INTERVAL_MS 5000

// Starts the hardware timer that marks a measurement as due every interval_ms.
void measurement_task_start(uint32_t interval_ms);

// Called from the main loop. If the timer has marked a measurement as due,
// it runs it (for now: prints a tick with the current time).
void measurement_task_poll(void);

#endif