# AQ20 revision 3 independent physical restore proof

Verified exact source capsule from PR #135, commit `1081b5453379ba2c7213b613e1c5e81f661deb53`.

- Original, second and third layers preserved byte-for-byte; 54 source ZIPs and all 496 source members physically restored (550 files, 1,924,144 bytes).
- Independent filesystem enumeration and SHA-256 of every restored file matched. Nine existing fixed custody-checker CLI tests replayed: 9/9 pass on Python 3.12.16. No other archived code executed; this does not verify each module's runtime.
- AQ07/AQ14/AQ19 remain explicitly pending.
- Proof ZIP 38,877 bytes, SHA-256 `ad620dba16be6a6b0f8876559bf3165d7b435025c8f5ced336c9a265a9f0cc17`. Contains independent replay source, all file hashes, fixed-checker output and test results.

No integration, registry changes or deploy. Prior evidence and source bundles unchanged. Shared integration lead retains review ownership.
