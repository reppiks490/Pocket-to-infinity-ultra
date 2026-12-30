#!/bin/bash
# Encrypt secrets.env -> secrets.env.gpg with Dà's passphrase (prompted, never stored).
set -euo pipefail; cd "$(dirname "$0")"
gpg --symmetric --cipher-algo AES256 --s2k-mode 3 --s2k-count 65011712 -o secrets.env.gpg secrets.env
rm -P secrets.env 2>/dev/null || rm secrets.env
echo "Encrypted. Commit secrets.env.gpg only. Plaintext deleted."
