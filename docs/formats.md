# 1. Measurement record
<!-- TODO: Verifier needs a way to check whether the Pico's been rebooted. If both the sequence_nr is lower than the what is last observed by the verifier, the device has likely been rebooted.-->
| Field | Data type | Nr. bytes | Reason |
|-------|-----------|-----------|--------|
| sequence_nr | uint32_t | 4 | A counter that increments by one each time the device measures itself, tells the verifier whether a record is missing. Resets on reboot. |
| hashed_len |  uint32_t | 4 | Counts how many bytes were hashed, tells verifier how many bytes to hash |
| timestamp_micsec | uint64_t | 8 | When the measurement was taken in microseconds since boot. Allows verifier to check timing |
| hash | uint8_t[32] | 32 | Array of 32 bytes. SHA-256 of hashed_len byes of flash. Starts at 0x10000000. Bytes after end of image are read as 0xFF. |
| hmac | uint8_t[32] | 32 | Array of 32 bytes. HMAC (SHA-256) of the four above fields (sequence nr || hashed_len || timsetamp_micsec || hash) using the hard-coded shared secret. Used by the verifier to check if the record has been tampered with. 

Total of 80 bytes.
Stored until overwritten or Pico is rebooted.

# 2. USB serial communication
Verifier and experiments can talk to the prover by using the "/dev/ttyACM0" serial.
List of commands are in the readme.
For pure outut check section 4.4. or the code

# 2.1 Error codes
"error,Period is too long or zero. Maximum is %d microseconds.\n", COMMAND_MAX_TIME
"error,Block time is too long or zero. Maximum is %d microseconds.\n", COMMAND_MAX_TIME
"error,Collect count is too large or zero. Maximum is %d records.\n", ERASMUS_BUFFER_CAPACITY
"error,test_push record count must be 1 to %d records.\n", ERASMUS_BUFFER_CAPACITY*2
"error,Failed to create test record (%d).\n", result
"error,unknown command: %s\n", command
"error,Command buffer overflow. Command too long.\n"

# 3. ERASMUS record collection
collect k command results in the following output:
"collect,k\n"
Then:
"record,<160 hex characters>\n"
This is the 80-byte serialised record (little-endian).

# 4 Miscellaneous 
## 4.1. Byte order
Both the Pico and our laptops are little-endian (least significant byte is store and sent first), so let's just go with that for simplicity's sake.

E.g. 0x1092 will appear as 92 10 

## 4.2. Settings
### Buffer size
Pico keeps **500** records before overwriting. This is 40 KB of the Pico's RAM.

### Shared secret (HMAC key)
32-byte test value hard-coded on both the prover and verifier.
**HMAC Key:**
0xbd, 0xda, 0x1d, 0x79, 0x71, 0x11, 0x87, 0x3a, 0xb8, 0x37, 0x94, 0x54,0xb4, 0x0b, 0x41, 0x32, 0x13, 0xb3, 0xed, 0x35, 0xcf, 0xd8, 0x13, 0x88, 0x02, 0x32, 0x54, 0xda, 0x38, 0x92, 0x9c, 0x55


## 4.3. Configurable options
### Hashed size (hashed_len):
Number of bytes of the firmware that should be hashed.

### Measurement interval (interval_milsec): 
How often the prover saves a record (in milliseconds)

### Verifier request interval
How often the verifier asks for records from the prover.
This is just implemented on the verifier.

## 4.4. Log record format
- The Pico will print after a measurement has been performed.
- Parsers should skip lines they don't expect
- Every message is one line ending with \n
- Keep in mind that an erasmus measurement line can appear between the command handler's output. The test framework script and verifer should therefore match resonses by their prefix and not just read the next line. 
- It is recommended that the test framework script reads continuously.

Suggested format: laptop timestamp | a space | the original line from the prover

### Prover output
| Command | Output | What it does |
|---------|--------|--------------|
| reset | done\n | Resets the results for the dummy task |
| stats | CSV format: "stats,count,mean,variance,max_lateness,missed_runs | Prints the stats for the dummy task (lateness) in microseconds |
| set_period k | done\n | Change the period used (k) in microseconds to self measure the dummy task |
| block_execution k | done\n | Block interrupts for k microseconds |
| collect k | "collect,k\n" then "record,<hex>\n" | Collects and prints k up to max number of serialized erasmus records |
| test_push k | done\n | Creates k number of erasmus test records |
| NA, unpromted | "measured,<seq,hashed_len,timestamp,duration,hash,hmac\n>"|
| NA, unprompted | Errors are printed like this: "error,<cause>\n" |
| set_interval k | done\n (T_M in milliseconds, 100 to 4 000 000) |
| set_hashed_len k | done\n (bytes, 1 to 4 194 304) |
| params | "params,<interval_ms>,<hashed_len>\n" |
| (every T_M, unprompted) | "measured,<seq>,<hashed_len>,<timestamp_us>,<duration_us>,<hash hex>,<hmac hex>\n" |

------
------

# Cut
# 2. TCP as the communication protocol
Obviously need a header in front of each message, but I think this will save us some time since it'll just send all the packets and ensure that everything arrives.

Prover listens on port 4242. Verifier connects to it.

# 3. Message format
Verifier sends 1 request and prover sends 1 reply.
The magic value was chosen at random for this project, but can't be changed after the decision.

## Header
| Field | Nr. bytes | Type | Reason |
|-------|-----------|------|--------|
| magic | 2 | uint16_t | Should always be 0x1092 (dec = 4242). Ensures that the message is as expected. Not a wrong connection or something else. |
| version | 1 | uint8_t | Identifies the current version of the format. Verifier/prover drops the message if it's on a different version. |
| type | 1 | uint8_t | Identifies the message's type. Codes are in the table below. |
| body_len | 2 | uint16_t | Length of the body's content. I think 65 000 bytes is sufficient, roughly 819 records. |

Header is 6 bytes in total.

## Message types
| Code | Name | Sender | Body |
|------|------|--------|------|
| 1 | COLLECTION_REQUEST | verifier | uint16_t k. Number of records wanted. If existing records are less than k, send the existing ones.|
| 2 | COLLECTION_RESPONSE | prover | uint16_t count, then count of actual records being sent over (80 bytes per record). Number of records being sent over.
| 3 | SET_PARAMETERS | verifier | uint32_t hashed_len, in bytes; uint32_t interval_milsec |
| 4 | ACKNOWLEDGMENT | prover | Empty, just the header. Acknowledgement of verifier parameters, must check that they are reasonable (higher than 0 and lower than 4 000 000). |
| 5 | ERROR | prover | uint8_t error code |
| 6 | ONDEMAND_REQUEST | verifier | Reserved for potential implementation of On-demand attestation. |
| 7 | ONDEMAND_RESPONSE | prover | Reserved for potential implementation of On-demand attestation. |

It is possible to change the parameters while keeping the old records because of the hashed_len field. 

## Error codes
| Code | What it means |
|------|------|
| 1 | Bad version or magic.
| 2 | Problem with parameters.
| 3 | Unknown message type.
| 4 | Mismatch between expected and actual body length.
