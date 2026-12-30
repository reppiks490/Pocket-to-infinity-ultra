#!/bin/bash
# Decrypt bundle into current shell env without writing plaintext to disk:
#   source <(./decrypt.sh)   # passphrase prompted by gpg
set -euo pipefail; cd "$(dirname "$0")"
gpg --decrypt secrets.env.gpg 2>/dev/null | sed 's/^/export /'
