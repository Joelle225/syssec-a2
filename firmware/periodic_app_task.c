#include "periodic_app_task.h"

// Include Pico libraries
#include "pico/stdlib.h"
#include "hardware/sync.h"

#include <stdio.h>
#include <inttypes.h>

// Change this if you want to alter the intervals 
#define PERIODIC_APP_TASK_DEFAULT_PERIOD_MICSEC 10000 //10 ms

// Timer measurement record, just stores the totals of a run
struct periodic_app_task_measurement
{
    uint32_t count; // number of runs so far
    uint64_t sum;   // total lateness in micro seconds
    uint64_t sum_squared; // total lateness squared, for checking variance
    uint64_t max_lateness; // longest recorded lateness
    uint32_t missed_runs; // number of runs that were minimum one period late
};

// Tells the compiler that the values can change because of the interrupt
static volatile struct periodic_app_task_measurement measurement;

// Need to store these outside the stack
static repeating_timer_t task_timer;
static uint32_t period_micsec = PERIODIC_APP_TASK_DEFAULT_PERIOD_MICSEC;
static uint64_t sched_micsec; 


// This is called by the SDK's timer interrupt once per period (10ms etc.)
static bool periodic_task_run(void *rt) { // required by add_repeating_timer_us, not in use
    // Measure current time
    uint64_t curr_time = time_us_64();

    // Set scheduled time, when this run is supposed to start
    sched_micsec += period_micsec;

    // Calculate lateness
    int64_t lateness = (int64_t)(curr_time - sched_micsec);

    // Preempt lateness errors, treat it as on time. Should not really be possible
    if (lateness < 0) {
        lateness = 0;
    }

    uint64_t late = (uint64_t) lateness;

    // Writes the current measurement to the record
    measurement.count ++;
    measurement.sum += late;
    measurement.sum_squared += (late * late); 
    if (measurement.max_lateness < late) {
        measurement.max_lateness = late;
    }
    if (late >= period_micsec) {
        measurement.missed_runs ++;
    }

    // keep function repeating
    return true;
}

// Using the repeating timer interrupt from the SDK, starts measuring 
void periodic_app_task_start(uint32_t new_period_micsec) {
    // Update measurement period
    period_micsec = new_period_micsec;

    // Set the start time
    // The period's time is added in the measurement function
    sched_micsec = time_us_64();

    // Add a repeating timer that calls the measurement function
    // Is negative since we want fixed times between calls, SDK specifies that positive values may cause drift
    if (!add_repeating_timer_us(-(int64_t)period_micsec, periodic_task_run, NULL, &task_timer)) {
        printf("Failed to start the periodic task timer\n");
    }
}

void  periodic_app_task_set_period(uint32_t new_period_micsec) {
    // Cancel the old timer
    cancel_repeating_timer(&task_timer);

    // Create a new one
    periodic_app_task_measurement(new_period_micsec);
}

void  periodic_app_task_reset_results(void) {
    // Pause interrupts momentarily, while cleaning the results
    uint32_t saved_interrupts = save_and_disable_interrupts();

    // Reset the record
    measurement.count = 0;
    measurement.sum = 0;
    measurement.sum_squared = 0;
    measurement.max_lateness = 0;
    measurement.missed_runs = 0;

    // Reenable interrups
    restore_interrupts(saved_interrupts);
}

void  periodic_app_task_print_result(void) {
    // Pause interrupts momentarily, so timings don't change
    uint32_t saved_interrupts = save_and_disable_interrupts();
    struct periodic_app_task_measurement s = measurement;

    // Reenable interrups
    restore_interrupts(saved_interrupts);

    // Calculate measurements
    if (s.count == 0) {
        printf("stats, 0\n");
        return;
    }
    double mean = (double)s.sum / s.count;
    double mean_squared = mean * mean;
    double variance = ((double)s.sum_squared / s.count) - mean_squared; // jitter
    if (variance < 0) {
        variance = 0; // Accounts for rounding errors
    }
    
    // Prints the record
    printf("stats,%", PRIu32, ",%.2f,%.2f,%", PRIu64, ",%", PRIu32, "\n",
        s.count, mean, variance, s.max_lateness, s.missed_runs);

    // TODO maybe: buffer (array) samples (last 100 or so) for historical data
}