#include "stack_check.h"
#include "erasmus_measure.h"

#include "pico/stdlib.h"
#include "hardware/regs/addressmap.h"
#include "hardware/sync.h"

#include <stdio.h>

// pico starup code 
extern char __StackBottom;
extern char __StackTop;

// replace pattern with hex 
#define PATTERN 0xC5

// leave the last 64 bytes alone (dont ovewrite yourself)
#define SAFETY_GAP 64

// fill stack with pattern
void stack_check_fill(void) {
    // stack location pointer
    char here;
    char *bottom = &__StackBottom;
    char *stop = &here - SAFETY_GAP;

    // bytes after stop are not filled yet
    for (char *p = bottom; p < stop; p++) {
        *p = PATTERN;
    }
}

// return how many bytes were used
uint32_t stack_check_count(void) {
    char *bottom = &__StackBottom;
    char *top = &__StackTop;
    uint32_t stack_size = top - bottom;
    uint32_t untouched = 0;

    // walk up while pattern is here
    char *p = bottom;
    while (p < top && *p == PATTERN) {
        untouched = untouched + 1;
        p = p + 1;
    }

    uint32_t used = stack_size - untouched;
    return used;
}

// measurement and print
void stack_check_meas(void) {
    // sq1 sizes 16->512kb
    uint32_t sizes[6] = {16 * 1024, 32 * 1024, 64 * 1024, 128 * 1024, 256 * 1024, 512 * 1024};
    uint32_t stack_size = &__StackTop - &__StackBottom;

    // a key made up
    /*
    erasmus measuremetns need key to
    1. hash the flash sha-256
    2. sign results hmac (key need)
        3. no key=ERR BAD ARGS
    */
    uint8_t test_key[32];
    for (int i = 0; i < 32; i++) {
        test_key[i] = i;
    }

    struct erasmus_record record;

    for (int i = 0; i < 6; i++) {
        // interrupts off
        uint32_t saved = save_and_disable_interrupts();

        // used stack
        char here;
        uint32_t before = &__StackTop - &here;

        stack_check_fill();

        // added while energy
        // time before measurement - interupts off
        uint64_t time_start = time_us_64();

        // flash start
        int result = erasmus_measure((const uint8_t *)XIP_BASE, sizes[i], i, time_us_64(), test_key, 32, &record);

        // added while energy
        // time after measurement
        uint64_t time_end = time_us_64();

        uint32_t used = stack_check_count();

        // interrupts back on
        restore_interrupts(saved);

        // only the part the measurement used
        uint32_t meas_only = used - before;

        if (result != ERASMUS_MEASURE_OK) {
            printf("stack_used,error,measure failed with %d\n", result);
        } else {
            printf("stack_used,%lu,%lu,%lu,%lu\n", (unsigned long)sizes[i], (unsigned long)meas_only, (unsigned long)used, (unsigned long)stack_size);
            // added while energy
            // microseconds how long measurement took
            printf("measure_time,%lu,%llu\n", (unsigned long)sizes[i], (unsigned long long)(time_end - time_start));
        }
    }
}