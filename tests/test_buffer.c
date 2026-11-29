#include "erasmus_buffer.h"

#include <stdio.h>
#include <string.h>

// Like an assert but stays even if compiled with -DNDEBUG
#define CHECK(condition)                                                       \
    do {                                                                       \
        if (!(condition)) {                                                    \
            fprintf(stderr, "Line %d: Check failed: %s\n", __LINE__,           \
                    #condition);                                               \
            fails++;                                                           \
        }                                                                      \
    } while (0)

#define CAP ERASMUS_BUFFER_CAPACITY

static int fails = 0;

// Large structs are static so they don't overflow the stack
static struct erasmus_buffer buf;
static struct erasmus_record out[CAP + 10];

// Pushes one record whose only distinguishing field is its sequence number
static void push_seq(uint32_t seq) {
    struct erasmus_record record;
    memset(&record, 0, sizeof(record));
    record.sequence_nr = seq;
    record.timestamp_micsec = (uint64_t)seq * 1000;
    erasmus_buffer_push(&buf, &record);
}

// Calls get_latest(k) and checks that it returns `expected_n` records
// with sequence numbers first_seq, first_seq + 1, ... (oldest to newest)
static void check_latest(int line, uint32_t k, uint32_t expected_n,
                         uint32_t first_seq) {
    uint32_t n = erasmus_buffer_get_latest(&buf, k, out);
    if (n != expected_n) {
        fprintf(stderr, "Line %d: get_latest(%u) returned %u, expected %u\n",
                line, k, n, expected_n);
        fails++;
        return;
    }
    for (uint32_t i = 0; i < n; i++) {
        if (out[i].sequence_nr != first_seq + i) {
            fprintf(
                stderr,
                "Line %d: get_latest(%u): out[%u] has seq %u, expected %u\n",
                line, k, i, out[i].sequence_nr, first_seq + i);
            fails++;
        }
    }
}

int main(void) {
    printf("Testing with ERASMUS_BUFFER_CAPACITY = %d\n", CAP);

    // Test 1: empty buffer
    erasmus_buffer_init(&buf);
    CHECK(erasmus_buffer_count(&buf) == 0);
    out[0].sequence_nr = 0xDEADBEEF; // sentinel: must not be overwritten
    check_latest(__LINE__, 5, 0, 0);
    CHECK(out[0].sequence_nr == 0xDEADBEEF);
    CHECK(erasmus_buffer_get_latest(&buf, 0, NULL) == 0);

    // Test 2: partly full (only meaningful if there is room for 3 without
    // wrapping)
    if (CAP >= 4) {
        erasmus_buffer_init(&buf);
        push_seq(1);
        push_seq(2);
        push_seq(3);
        CHECK(erasmus_buffer_count(&buf) == 3);
        check_latest(__LINE__, 2, 2, 2); // newest two: 2, 3
        check_latest(__LINE__, 3, 3, 1); // all: 1, 2, 3
        check_latest(__LINE__, 10, 3,
                     1); // asking for more than stored gives what exists
        check_latest(__LINE__, 0, 0, 0); // k = 0 gives nothing
    }

    // Test 3: exactly full
    erasmus_buffer_init(&buf);
    for (uint32_t s = 1; s <= CAP; s++) {
        push_seq(s);
    }
    CHECK(erasmus_buffer_count(&buf) == CAP);
    check_latest(__LINE__, CAP, CAP, 1);

    // Test 4: wrap-around. Push 6 more than fit; the oldest 6 must be gone.
    // With capacity 4: push 1..10, keep 7, 8, 9, 10.
    erasmus_buffer_init(&buf);
    for (uint32_t s = 1; s <= CAP + 6; s++) {
        push_seq(s);
    }
    CHECK(erasmus_buffer_count(&buf) == CAP);
    check_latest(__LINE__, CAP, CAP, 7); // everything, oldest first
    check_latest(__LINE__, CAP + 5, CAP,
                 7);                       // k larger than capacity is clamped
    check_latest(__LINE__, 1, 1, CAP + 6); // only the newest

    // Test 5: partial read across the wrap point
    // With capacity 4: head = 2, so the newest 3 are at indices 3, 0, 1
    if (CAP >= 3) {
        check_latest(__LINE__, 3, 3, CAP + 4);
    }

    // Test 6: many wraps, head must stay in range
    erasmus_buffer_init(&buf);
    for (uint32_t s = 1; s <= 10 * CAP + 3; s++) {
        push_seq(s);
    }
    CHECK(erasmus_buffer_count(&buf) == CAP);
    CHECK(buf.head < CAP);
    check_latest(__LINE__, CAP, CAP, 9 * CAP + 4);

    // Test 7: init empties a used buffer
    erasmus_buffer_init(&buf);
    CHECK(erasmus_buffer_count(&buf) == 0);
    check_latest(__LINE__, CAP, 0, 0);

    // Test 8: the whole record is stored, not just the sequence number
    erasmus_buffer_init(&buf);
    struct erasmus_record full;
    full.sequence_nr = 42;
    full.hashed_len = 16 * 1024;
    full.timestamp_micsec = 0x1122334455667788;
    for (int i = 0; i < ERASMUS_HASH_SIZE; i++) {
        full.hash[i] = (uint8_t)i;
    }
    for (int i = 0; i < ERASMUS_HMAC_SIZE; i++) {
        full.hmac[i] = (uint8_t)(0xA0 + i);
    }
    erasmus_buffer_push(&buf, &full);
    CHECK(erasmus_buffer_get_latest(&buf, 1, out) == 1);
    CHECK(memcmp(&out[0], &full, sizeof(full)) == 0);

    if (fails == 0) {
        printf("All tests passed!\n");
    } else {
        printf("%d tests failed!\n", fails);
    }
    return fails != 0;
}