## Just creating this document so we can write down assumptions that we make while implementing the project.

- The key/shared secret between the prover and verifier is provisioned securely before deployment. We have hard-coded it in our implementation.
- The ring buffer lives in RAM only, so all stored records are lost on reboot (the verifier sees sequence_nr restart).
- The ring buffer is not interrupt/thread safe. The firmware must make sure a push (measurement) and a get_latest (collection) never run at the same time, e.g. with a critical section.