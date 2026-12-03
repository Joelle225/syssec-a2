# Optional command line: python3 -m verifier --image <flashed firmware .bin>
# For running the verifier by hand (fake prover, Pico bring-up, debugging one setting).
# The testing framework imports verifier.verifier.Verifier directly and doesn't use this file.
#
# Keep this a thin wrapper (~20 lines), with no logic of its own:
#   1. argparse: --serial-port (default: auto-detect the Pico), --image (required), --key, --hashed-len,
#      --interval-ms, --no-set-parameters, --k, --tolerance, --timeout,
#      --collect-every, --collections (0 = run until Ctrl+C)
#   2. v = Verifier(...) from the arguments
#   3. v.set_parameters(...) unless --no-set-parameters; exit code 2 on ProverError/OSError/ConstructError
#   4. v.run(collections, every_s, on_collection=print_result)
#      print_result prints one line per collection (record count, request-to-response ms,
#      or the error) and one line per record: "seq N: PASS" / "seq N: FAIL: reasons"
#   5. Exit code: 0 all passed, 1 any record or collection failed, 2 setup failed.
#      Catch KeyboardInterrupt so Ctrl+C stops cleanly.
