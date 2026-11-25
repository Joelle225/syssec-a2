# Command-line entry point: python3 -m verifier
#
# Command-line arguments (argparse):
#   --host, --port (default 4242)
#   --image            the exact firmware bytes that were flashed (reference for the hash)
#   --hashed-len       sent to the prover in SET_PARAMETERS
#   --interval-ms      measurement interval, sent in SET_PARAMETERS
#   --collect-every    verifier request interval in seconds (verifier-only setting)
#   --k                number of records to request per collection
#
# Main loop:
#   1. Load the key (protocol.load_key) and the reference image.
#   2. client.set_parameters(...) once; stop if the prover replies with ERROR.
#   3. Every --collect-every seconds:
#        records = client.collect(k)
#        findings = checks.check_records(...)  (updates VerifierState)
#        print / report findings
#
# Logging: print findings for now. Add log.py once the log record format is
# decided (docs/formats.md leaves it to the parser issue).
