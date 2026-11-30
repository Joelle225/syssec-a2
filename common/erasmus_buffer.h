#ifndef ERASMUS_BUFFER_H
#define ERASMUS_BUFFER_H

#include <assert.h>
#include <stdint.h>

#include "erasmus_protocol.h"

// Number of records the buffer holds. Override at build time with
// -DERASMUS_BUFFER_CAPACITY=<n>. Default 500 records
#ifndef ERASMUS_BUFFER_CAPACITY
#define ERASMUS_BUFFER_CAPACITY 500
#endif

static_assert(ERASMUS_BUFFER_CAPACITY > 0,
              "ERASMUS_BUFFER_CAPACITY must be at least 1");
static_assert(
    sizeof(struct erasmus_record) == ERASMUS_RECORD_SIZE,
    "struct erasmus_record has padding; buffer memory figures would be wrong");

// Ring buffer of measurement records.
// When full, a push overwrites the oldest record.
// Not thread/interrupt safe: the caller must make sure push and get_latest
// don't run at the same time.
struct erasmus_buffer {
    struct erasmus_record records[ERASMUS_BUFFER_CAPACITY];
    uint32_t head;  // index where the next record will be written
    uint32_t count; // number of valid records, 0..ERASMUS_BUFFER_CAPACITY
};

// Empties the buffer. Call once before using it.
void erasmus_buffer_init(struct erasmus_buffer *buf);

// Stores a copy of *record. If the buffer is full, the oldest record is
// overwritten.
void erasmus_buffer_push(struct erasmus_buffer *buf,
                         const struct erasmus_record *record);

// Copies the min(k, count) most recent records into out, ordered oldest to
// newest. out must have room for min(k, ERASMUS_BUFFER_CAPACITY) records.
// Returns the number of records copied (0 if the buffer is empty or k == 0).
uint32_t erasmus_buffer_get_latest(const struct erasmus_buffer *buf, uint32_t k,
                                   struct erasmus_record *out);

// Returns the number of records currently stored.
uint32_t erasmus_buffer_count(const struct erasmus_buffer *buf);

#endif