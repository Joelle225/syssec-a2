#include "erasmus_protocol.h"

#include <stdio.h>

// Like an assert but stays even if compiled with -DNDEBUG 
#define CHECK(condition) \
    do { \
        if (!(condition)) { \
            fprintf(stderr, "Line %d: Check failed: %s\n", __LINE__, #condition); \
            fails++; \
        } \
    } while (0)


int fails = 0;


int main(void)
{
    // Creating a test record and initializing it with some values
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

    // Create a buffer to hold the serialized record and serialize the test record into it
    uint8_t serializedRecord[ERASMUS_RECORD_SIZE];
    record_serialize(&testRecord, serializedRecord);

    // Test 1
    // Now we can check if the serialized data matches the expected values
    CHECK(serializedRecord[ERASMUS_RECORD_OFFSET_SEQUENCE_NUMBER + 0] == 0x78);
    CHECK(serializedRecord[ERASMUS_RECORD_OFFSET_SEQUENCE_NUMBER + 1] == 0x56);
    CHECK(serializedRecord[ERASMUS_RECORD_OFFSET_SEQUENCE_NUMBER + 2] == 0x34);
    CHECK(serializedRecord[ERASMUS_RECORD_OFFSET_SEQUENCE_NUMBER + 3] == 0x12);
    CHECK(serializedRecord[ERASMUS_RECORD_OFFSET_HASHED_LENGTH + 0] == 0xf0);
    CHECK(serializedRecord[ERASMUS_RECORD_OFFSET_HASHED_LENGTH + 1] == 0xde);
    CHECK(serializedRecord[ERASMUS_RECORD_OFFSET_HASHED_LENGTH + 2] == 0xbc);
    CHECK(serializedRecord[ERASMUS_RECORD_OFFSET_HASHED_LENGTH + 3] == 0x9a);
    CHECK(serializedRecord[ERASMUS_RECORD_OFFSET_TIMESTAMP + 0] == 0x88);
    CHECK(serializedRecord[ERASMUS_RECORD_OFFSET_TIMESTAMP + 1] == 0x77);
    CHECK(serializedRecord[ERASMUS_RECORD_OFFSET_TIMESTAMP + 2] == 0x66);
    CHECK(serializedRecord[ERASMUS_RECORD_OFFSET_TIMESTAMP + 3] == 0x55);
    CHECK(serializedRecord[ERASMUS_RECORD_OFFSET_TIMESTAMP + 4] == 0x44);
    CHECK(serializedRecord[ERASMUS_RECORD_OFFSET_TIMESTAMP + 5] == 0x33);
    CHECK(serializedRecord[ERASMUS_RECORD_OFFSET_TIMESTAMP + 6] == 0x22);
    CHECK(serializedRecord[ERASMUS_RECORD_OFFSET_TIMESTAMP + 7] == 0x11);

    CHECK(serializedRecord[ERASMUS_RECORD_OFFSET_HASH + 0] == 0x00);
    CHECK(serializedRecord[ERASMUS_RECORD_OFFSET_HASH + 1] == 0x01);
    CHECK(serializedRecord[ERASMUS_RECORD_OFFSET_HASH + 2] == 0x02);
    CHECK(serializedRecord[ERASMUS_RECORD_OFFSET_HASH + 31] == 0x1f);

    CHECK(serializedRecord[ERASMUS_RECORD_OFFSET_HMAC + 0] == 0xA0);
    CHECK(serializedRecord[ERASMUS_RECORD_OFFSET_HMAC + 1] == 0xA1);
    CHECK(serializedRecord[ERASMUS_RECORD_OFFSET_HMAC + 3] == 0xA3);
    CHECK(serializedRecord[ERASMUS_RECORD_OFFSET_HMAC + 31] == 0xBF);
    
    // Test 2 
    // Parse the serialized data back into a new record and check if it matches the original record
    struct erasmus_record parsedRecord;
    record_parse(serializedRecord, &parsedRecord);

    CHECK(parsedRecord.sequence_nr == testRecord.sequence_nr);
    CHECK(parsedRecord.hashed_len == testRecord.hashed_len);
    CHECK(parsedRecord.timestamp_micsec == testRecord.timestamp_micsec);

    for (int i = 0; i < ERASMUS_HASH_SIZE; i++) {
        CHECK(parsedRecord.hash[i] == testRecord.hash[i]);
    }
    for (int i = 0; i < ERASMUS_HMAC_SIZE; i++) {
        CHECK(parsedRecord.hmac[i] == testRecord.hmac[i]);
    }

    // Test 3
    struct erasmus_message_header testHeader;
    testHeader.magic = ERASMUS_MAGIC;
    testHeader.version = ERASMUS_VERSION;
    testHeader.type = ERASMUS_MESSAGE_TYPE_COLLECTION_REQUEST;
    testHeader.body_len = 0x1234;

    uint8_t serializedHeader[ERASMUS_HEADER_SIZE];
    message_header_serialize(&testHeader, serializedHeader);

    // Check the serialized header values
    CHECK(serializedHeader[ERASMUS_MESSAGE_HEADER_OFFSET_MAGIC + 0] == 0x92);
    CHECK(serializedHeader[ERASMUS_MESSAGE_HEADER_OFFSET_MAGIC + 1] == 0x10);
    CHECK(serializedHeader[ERASMUS_MESSAGE_HEADER_OFFSET_VERSION] ==    ERASMUS_VERSION);
    CHECK(serializedHeader[ERASMUS_MESSAGE_HEADER_OFFSET_TYPE] ==       ERASMUS_MESSAGE_TYPE_COLLECTION_REQUEST);
    CHECK(serializedHeader[ERASMUS_MESSAGE_HEADER_OFFSET_BODY_LENGTH + 0] == 0x34);
    CHECK(serializedHeader[ERASMUS_MESSAGE_HEADER_OFFSET_BODY_LENGTH + 1] == 0x12);

    // Test 4
    struct erasmus_message_header parsedHeader;
    CHECK(message_header_parse(serializedHeader, &parsedHeader) == true); // Expecting successful parsing

    // Check the parsed header values
    CHECK(parsedHeader.magic == testHeader.magic);
    CHECK(parsedHeader.version == testHeader.version);
    CHECK(parsedHeader.type == testHeader.type);
    CHECK(parsedHeader.body_len == testHeader.body_len);

    // Test 5
    // Check that the header parsing correctly identifies invalid values
    serializedHeader[ERASMUS_MESSAGE_HEADER_OFFSET_MAGIC + 0] = 0xFF;
    serializedHeader[ERASMUS_MESSAGE_HEADER_OFFSET_MAGIC + 1] = 0xFF;
    CHECK(message_header_parse(serializedHeader, &parsedHeader) == false); // Expecting an error due to invalid magic number

    // Cleanup
    serializedHeader[ERASMUS_MESSAGE_HEADER_OFFSET_MAGIC + 0] = 0x92;
    serializedHeader[ERASMUS_MESSAGE_HEADER_OFFSET_MAGIC + 1] = 0x10; // Restore the magic number to a valid value

    // Version check
    serializedHeader[ERASMUS_MESSAGE_HEADER_OFFSET_VERSION] = 0xFF; // Change the version to an invalid value
    CHECK(message_header_parse(serializedHeader, &parsedHeader) == false); // Expecting an error due to invalid version

    /* 
    // Print the buffer for Python verification
    for (int i = 0; i < ERASMUS_RECORD_SIZE; i++) {
        printf("%02X ", serializedRecord[i]);
    }
    printf("\n");
     */

    // Write the serialized record to a file for Python verification
    FILE *file = fopen("tests/test_record.bin", "wb");
    if (file != NULL) {
        // Check if the write was successful
        if (fwrite(serializedRecord, 1, ERASMUS_RECORD_SIZE, file) != ERASMUS_RECORD_SIZE) {
            fprintf(stderr, "Failed to write the complete record to file\n");    
            fails++;    
        }

        fclose(file);
    } else {
        // Might be a protected directory or some other issue, so we should report it and exit with an error code
        fprintf(stderr, "Failed to open file for writing\n");
        return 1;
    }

    if (fails == 0) {
        printf("All tests passed!\n");
    } else {
        printf("%d tests failed!\n", fails);
    }

    return fails != 0;
}
