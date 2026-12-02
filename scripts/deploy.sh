#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p evidence
revision="${GITHUB_SHA:-$(git rev-parse HEAD 2>/dev/null || printf local)}"
export TF_VAR_image_name="cis4930-pipeline:${revision}"
export EXPECTED_VERSION="${revision}"
export TF_IN_AUTOMATION=1
docker info > evidence/docker-info.txt
python3 -m py_compile app/server.py scripts/verify.py
terraform -chdir=terraform fmt -check
terraform -chdir=terraform init -input=false
terraform -chdir=terraform validate
docker build --build-arg "APP_VERSION=${revision}" --tag "$TF_VAR_image_name" . 2>&1 | tee evidence/docker-build.log
terraform -chdir=terraform plan -input=false -out=deployment.tfplan 2>&1 | tee evidence/terraform-plan.log
terraform -chdir=terraform apply -input=false -auto-approve deployment.tfplan 2>&1 | tee evidence/terraform-apply.log
terraform -chdir=terraform output -json > evidence/terraform-outputs.json
docker ps --filter name=cis4930-pipeline --format 'table {{.ID}}\t{{.Names}}\t{{.Status}}\t{{.Ports}}' | tee evidence/docker-ps.txt
export APP_URL="$(terraform -chdir=terraform output -raw application_url)"
python3 scripts/verify.py 2>&1 | tee evidence/verification.log
curl --fail --silent --show-error "$APP_URL/health" > evidence/frontend-health.json
curl --fail --silent --show-error "$APP_URL/api/health" > evidence/backend-health.json
curl --fail --silent --show-error "$APP_URL/api/counter" > evidence/counter.json
curl --fail --silent --show-error "$APP_URL/" > evidence/homepage.html
terraform -chdir=terraform plan -input=false -detailed-exitcode 2>&1 | tee evidence/idempotence.log
printf '\nPASS: Terraform reports no changes after deployment.\n'
