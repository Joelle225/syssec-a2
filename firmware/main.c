// Include Pico libraries
#include "command_handler.h"
#include "erasmus_buffer.h"
#include "erasmus_protocol.h"
#include "measurement_task.h"
#include "periodic_app_task.h"
#include "stack_check.h"
#include "pico/cyw43_arch.h"
#include "pico/stdlib.h"

#include <stdio.h>

static struct erasmus_buffer record_buffer;

int main(void) {
    // Initialise USB output
    stdio_init_all();

    // Small pause before continuing
    sleep_ms(2000);

    // Start the Wi-Fi chip driver
    if (cyw43_arch_init()) {
        printf("Couldn't start the Wi-Fi chip driver\n");
        return 1;
    }

    /*
    // Add a check for the /common code, serialises a record
    // Copied this from test_protocol.c
    struct erasmus_record testRecord;
    testRecord.sequence_nr = 0x12345678;
    testRecord.hashed_len = 0x9abcdef0;
    testRecord.timestamp_micsec = 0x1122334455667788;

    for (int i = 0; i < ERASMUS_HASH_SIZE; i++) {
        testRecord.hash[i] = (uint8_t)i;
    }
    for (int i = 0; i < ERASMUS_HMAC_SIZE; i++) {
        testRecord.hmac[i] = (uint8_t)(i + 0xA0);
    }

    // Create a buffer to hold the serialized record and serialize the test
    // record into it
    uint8_t serializedRecord[ERASMUS_RECORD_SIZE];
    record_serialize(&testRecord, serializedRecord);
    printf("The record starts with: %02x %02x %02x\n", serializedRecord[0],
           serializedRecord[1], serializedRecord[2]);

    // Check for the ring buffer: store the test record and read it back
    erasmus_buffer_init(&record_buffer);
    erasmus_buffer_push(&record_buffer, &testRecord);
    struct erasmus_record latest;
    uint32_t n = erasmus_buffer_get_latest(&record_buffer, 1, &latest);
    printf("Ring buffer: %u bytes, %lu record(s) stored, got %lu back with seq "
           "%08lx\n",
           (unsigned)sizeof(record_buffer),
           (unsigned long)erasmus_buffer_count(&record_buffer),
           (unsigned long)n, (unsigned long)latest.sequence_nr);

    */
    // measurements stack
    stack_check_meas();
  
    // Start the periodic app task
    periodic_app_task_start(PERIODIC_APP_TASK_DEFAULT_PERIOD_MICSEC);

    // Start the self-measurement task
    measurement_task_start(MEASUREMENT_TASK_DEFAULT_INTERVAL_MS);

    int counter = 0;
    // TODO: We may want it idling instead of always running
    while (true) {
        // Polls for commands from the terminal, and executes them when received
        command_handler_poll();

        // Runs a self-measurement when due
        measurement_task_poll();

        // TODO: remove this when testing since sleep messes things up
        //  Some LED testing
        //  Turn on LED
        cyw43_arch_gpio_put(CYW43_WL_GPIO_LED_PIN, true);

        // Wait
        /* sleep_ms(500);

        // Turn off LED
        cyw43_arch_gpio_put(CYW43_WL_GPIO_LED_PIN, false);

        // Wait
        sleep_ms(500);

        // Print the counter
        counter++;
        printf("Blink %d\n", counter); */
    }
}
