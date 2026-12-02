#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
# This removes the project containers, network, and counter volume.
terraform -chdir=terraform destroy -input=false -auto-approve
