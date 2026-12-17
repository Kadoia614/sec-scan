# Security policy

SecScan is intended for defensive testing of systems you own or are explicitly authorized to assess.

## Reporting a vulnerability

Do not open a public issue containing credentials, exploit payloads, client data or target details. Contact the
repository owner privately and include the affected version, impact, reproduction prerequisites and a minimal safe
proof of concept.

## Scanner safety defaults

- every scan requires `--authorized`;
- an optional scope file enforces exact host matching;
- non-public addresses require `--allow-private`;
- the default profile excludes content discovery, template scanning and port scanning;
- ZAP runs passive checks by default; active scanning requires a second acknowledgement and exact-host confirmation;
- Nuclei excludes DoS, fuzzing, intrusive and brute-force tags and disables Interactsh;
- DIRB recursion is disabled and requests are delayed;
- commands are executed without a shell and are recorded in the run manifest;
- Gitleaks and Trivy secret values are always redacted and never stored in normalized findings;
- queued credentials are encrypted with `SCAN_CREDENTIAL_KEY` and erased when the job finishes;
- workers are read-only, drop Linux capabilities, and do not receive the Docker socket;
- raw findings require human validation before being reported.

These controls reduce accidental impact; they do not replace written authorization, change windows, backups,
monitoring or target-specific rate limits.
