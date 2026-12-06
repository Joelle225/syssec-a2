Made some test records with the prover. Tampered with three of them to test the verifier.

| filename | changed record, change |
|----------|--------|
| valid | no changes |
| bad-hmac | record 10, others OK - hmac changed |
| bad-field | record 9, others OK - hash value changed |
| gap | record 8, reports gap on subsequent records - deleted record 8 and changed collect k | 

Also put the latest binary here for the verifier.

Should probably test with different firmware bin and test for a reboot