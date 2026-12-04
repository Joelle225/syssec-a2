/*
METHODOLOGY
1. stack space that a function uses temp 2kb in pico
2. map file cannot tell how much space a measurement needs
3. i need to measure measurement space somehow
    4. fill the stack with a pattern
    5. measure
    6. see how much stack got overwritten 
    7. tada
*/

#ifndef STACK_CHECK_H
#define STACK_CHECK_H

#include <stdint.h>

// fill stack with pattern
void stack_check_fill(void);

// return how many bytes were used
uint32_t stack_check_count(void);

// measurement and print
void stack_check_meas(void);

#endif