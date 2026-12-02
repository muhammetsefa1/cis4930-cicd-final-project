# Cloud Pipeline Lab

CIS4930 final project by **Muhammet Hundur**. A small Python web application demonstrates a complete GitHub Actions → Docker build → Terraform deployment → HTTP verification workflow. The frontend calls a private backend; the backend stores a visit counter in a Docker volume.

## Run locally

Requires Git, Docker with a running daemon, Terraform 1.14+, Python 3, and curl. No Python packages, AWS credentials, or GitHub secrets are required.

```bash
git clone https://github.com/muhammetsefa1/cis4930-cicd-final-project.git
cd cis4930-cicd-final-project
bash scripts/deploy.sh
```

Open **http://127.0.0.1:8080**. Click **Add a visit** to update the counter. Terraform uses the active Docker daemon; on Docker Desktop for macOS, set its socket explicitly if the provider cannot find it:

```bash
export DOCKER_HOST="unix://$HOME/.docker/run/docker.sock"
bash scripts/deploy.sh
```

## Test and remove

```bash
python3 scripts/verify.py
export TF_VAR_image_name="cis4930-pipeline:$(git rev-parse HEAD)"
terraform -chdir=terraform plan
bash scripts/destroy.sh
```

The verification script checks frontend/backend health, the deployed revision, HTTP 404 behavior, counter updates, and counter persistence after restarting the backend. **Destroy removes the counter volume and its data.**

## GitHub Actions deployment setup

Pushes and pull requests to `main` automatically run `.github/workflows/deploy.yml`; manual dispatch is also available. The GitHub-hosted Ubuntu runner is the deployment machine. Its Docker daemon is local to that runner, and Terraform's `kreuzwerker/docker` provider connects to it through the local Unix socket. The workflow does **not** connect to the author's laptop and needs no inbound access, SSH key, AWS account, or repository secrets.

Every run builds a revision-tagged image, runs `terraform apply`, verifies the deployed application, and checks that a second Terraform plan has no changes. It then destroys the temporary infrastructure and uploads real logs and JSON results as the **deployment-evidence** artifact. This is an ephemeral deployment demonstration, not a permanently hosted public website. A local run stays available until explicitly destroyed.

Terraform manages the application image resource, two containers, a dedicated network, and persistent storage. Only the frontend is published, bound to the deployment machine's loopback address. Both containers run as a non-root user. Runtime state and generated evidence are excluded from Git; the Terraform provider lock file is committed.

## Requirement mapping

1. Repository includes application source, Dockerfile, `.tf` configuration, and workflow.
2. A push to `main` automatically triggers the workflow.
3. Workflow checks out code, builds the image, and runs `terraform apply`.
4. Terraform provisions and manages the Docker infrastructure.
5. Automated HTTP and persistence checks demonstrate application functionality.

Open the repository's **Actions** tab for successful runs and download the evidence artifact for the complete output.
