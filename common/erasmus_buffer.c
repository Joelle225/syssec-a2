#include "erasmus_buffer.h"

#include <assert.h>
#include <stddef.h>

void erasmus_buffer_init(struct erasmus_buffer *buf) {
    assert(buf != NULL);
    buf->head = 0;
    buf->count = 0;
}

void erasmus_buffer_push(struct erasmus_buffer *buf,
                         const struct erasmus_record *record) {
    assert(buf != NULL);
    assert(record != NULL);

    buf->records[buf->head] = *record;
    buf->head = (buf->head + 1) % ERASMUS_BUFFER_CAPACITY;
    if (buf->count < ERASMUS_BUFFER_CAPACITY) {
        buf->count++;
    }
}

uint32_t erasmus_buffer_get_latest(const struct erasmus_buffer *buf, uint32_t k,
                                   struct erasmus_record *out) {
    assert(buf != NULL);
    assert(out != NULL || k == 0);

    // How many we can actually return
    uint32_t n = (k < buf->count) ? k : buf->count;

    // Index of the oldest of the n newest records: step back n slots from head
    uint32_t start =
        (buf->head + ERASMUS_BUFFER_CAPACITY - n) % ERASMUS_BUFFER_CAPACITY;

    // Copy forward from there, wrapping around the end of the array
    for (uint32_t i = 0; i < n; i++) {
        out[i] = buf->records[(start + i) % ERASMUS_BUFFER_CAPACITY];
    }
    return n;
}

uint32_t erasmus_buffer_count(const struct erasmus_buffer *buf) {
    assert(buf != NULL);
    return buf->count;
}