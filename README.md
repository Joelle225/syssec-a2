# Testing the erasmus protocol functions
Run this to compile the tests: 
gcc -std=c11 -Wall -Wextra -I common tests/test_protocol.c common/erasmus_protocol_functions.c -o tests/test_protocol

Then run the compiled programme with:
./tests/test_protocol
---

# HMAC key
We have just stored the key in the repo directly since this is an experiment.

If the key is modified, regenerate the C header with:
xxd -r -p hmac_key.hex | xxd -i -n HMAC_KEY > key.h