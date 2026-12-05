## Just creating this document so we can write down assumptions that we make while implementing the project.

- The key/shared secret between the prover and verifier is provisioned securely before deployment. We have hard-coded it in our implementation.
- The program only runs on one core. If it used more than 1 this would affect the handling of interrupts in periodic_app_task.c
- (really a limitaion) a missed run for the dummy task is not actually "missed" the execution just gets postponed until the interrupr ends. What this means in practice is that if multiple events were to take place during an interrupt, they'll get executed immediately after the interrupt ends instead of with a wait between.
- The ring buffer lives in RAM only, so all stored records are lost on reboot (the verifier sees sequence_nr restart).
- The ring buffer is not interrupt/thread safe. The firmware must make sure a push (measurement) and a get_latest (collection) never run at the same time, e.g. with a critical section.
Message header is not in use, was built for TCP, and is tested, so future work can use it.