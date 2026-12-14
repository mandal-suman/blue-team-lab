# ADR-0001: Use Wazuh 4.14 Native `pf` and `sshd` Decoders Over Custom `local_decoder.xml`

## Status
Accepted (2026-12-14)

## Context
OPNsense 26.7 `filterlog` includes a 32-character hex tracker ID, and Ubuntu 24.04 (`OpenSSH 9.6p1`) emits pre-auth failures under `program_name: sshd-session`. Custom child decoders in `local_decoder.xml` were bypassed because Wazuh's built-in `pf` and `sshd` rulesets evaluate first, and `<decoder>` tags do not support `overwrite="yes"`.

## Decision
Deprecate `detections/wazuh/local_decoder.xml` and chain custom detections directly onto Wazuh's built-in parent rules (`<if_sid>87701</if_sid>` for OPNsense `filterlog` drops and `<if_sid>5710</if_sid>` for `sshd-session` invalid-user events).

## Consequences
- Zero decoder maintenance overhead across Wazuh ruleset updates.
- Full field extraction (`srcip`, `dstip`, `dstport`, `protocol`, `srcuser`) preserved natively.
