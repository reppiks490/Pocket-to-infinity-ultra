#!/usr/bin/env bash
set -euo pipefail
project_root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
node "$project_root/scripts/embed-registry.mjs"
rm -rf "$project_root/dist"
mkdir -p "$project_root/dist/server" "$project_root/dist/.openai"
cp "$project_root/worker/index.js" "$project_root/dist/server/index.js"
if [[ -n "${POCKET_HOSTING_CONFIG:-}" ]]; then
  hosting_config=$POCKET_HOSTING_CONFIG
elif [[ -f "$project_root/.openai/hosting.json" ]]; then
  hosting_config="$project_root/.openai/hosting.json"
else
  hosting_config="$project_root/.openai/hosting.example.json"
fi
if [[ ! -f "$hosting_config" ]]; then
  echo "Hosting config not found: set POCKET_HOSTING_CONFIG or provide .openai/hosting.example.json" >&2
  exit 1
fi
cp "$hosting_config" "$project_root/dist/.openai/hosting.json"
node "$project_root/scripts/validate-artifact.mjs"
echo "Built $project_root/dist"
