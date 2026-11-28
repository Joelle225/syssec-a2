## Just creating this document so we can write down assumptions that we make while implementing the project.

- The key/shared secret between the prover and verifier is provisioned securely before deployment. We have hard-coded it in our implementation.
- The program only runs on one core. If it used more than 1 this would affect the handling of interrupts in periodic_app_task.c