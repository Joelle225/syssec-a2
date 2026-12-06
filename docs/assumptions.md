## Just creating this document so we can write down assumptions that we make while implementing the project.

- The key/shared secret between the prover and verifier is provisioned securely before deployment. We have hard-coded it in our implementation.
- The program only runs on one core. If it used more than 1 this would affect the handling of interrupts in periodic_app_task.c
- (really a limitaion) a missed run for the dummy task is not actually "missed" the execution just gets postponed until the interrupr ends. What this means in practice is that if multiple events were to take place during an interrupt, they'll get executed immediately after the interrupt ends instead of with a wait between.
- The ring buffer lives in RAM only, so all stored records are lost on reboot (the verifier sees sequence_nr restart).
- The ring buffer is not interrupt/thread safe. The firmware must make sure a push (measurement) and a get_latest (collection) never run at the same time, e.g. with a critical section.
- The timer interrupt only sets a flag, the measurement itself runs from the main loop with interrupts disabled. Measuring (push) and collecting (get_latest) both run from the main loop, so they can never overlap and the ring buffer needs no lock.
- The record timestamp is microseconds since boot (time_us_64), not wall-clock time.
- If a measurement takes longer than T_M, timer ticks merge and a measurement is skipped. sequence_nr only counts measurements that happened, so this shows up as a gap in the timestamps, not in sequence_nr. Keep T_M well above the measured duration.
- Changing T_M restarts the timer: the next measurement happens T_M after the command, without skipping a sequence number. Changing hashed_len applies to the next measurement. Records already stored keep their old hashed_len.
- A hashed_len longer than the firmware image also hashes leftover flash contents, which the verifier can only reproduce if that flash was erased first.
- Message header is not in use, was built for TCP, and is tested, so future work can use it.
