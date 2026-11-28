#ifndef PERIODIC_APP_TASK.H
#define PERIODIC_APP_TASK.H

#include <stdint.h>

// Start the periodic tasks with the given interval, measurment and tracking lateness
void periodic_app_task_start(uint32_t period_micsec);

// Change the timer period at runtime
void  periodic_app_task_set_period(uint32_t period_micsec);

// Reset the results (record). Clears them between experiment runs
void  periodic_app_task_reset_results(void);

// Prints the results over USB (CSV format with: count, mean, variance, max_lateness, missed_runs)
void  periodic_app_task_print_result(void);

#endif // PERIODIC_APP_TASK.H