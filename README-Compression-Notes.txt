AGI-X archive compression notes
================================

These optimized packages retain the project files while excluding the embedded
historical ZIP release bundles under archive/releases/. Those nested ZIP files
were the dominant size component (~32.96 MiB per uploaded source archive).
They are archived release artifacts, not the active source tree.

The two uploaded files named AGI-X-Stage8.14.4.1-Independent-Two-Node-Security-Pilot-Kit.zip
and AGI-X-Stage8.14.4.1-Independent-Two-Node-Security-Pilot-Kit-1.zip were byte-for-byte
identical (same SHA-256), so one optimized copy is included.

All included optimized ZIPs were integrity-tested after creation.
