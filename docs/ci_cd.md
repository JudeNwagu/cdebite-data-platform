
# Continuous Integration and Continuous Delivery

## 1. Overview

The CDEBite data engineering platform uses GitHub Actions
to automate source code quality checks and Docker image
publication.

Continuous Integration (CI) validates source code changes.
Continuous Delivery (CD) packages successfully validated
source code into a Docker image and publishes it to a
private Docker Hub repository.

Deployment into the local Airflow environment remains
a controlled manual operation.

## 2. Architecture

The automated delivery sequence is:

1. A developer creates a feature branch.
2. Changes are committed and pushed to GitHub.
3. A pull request targeting main triggers CI.
4. Successfully reviewed changes are merged into main.
5. CI executes again against the merged source revision.
6. Successful push-triggered CI on main triggers CD.
7. CD builds and verifies the custom Airflow image.
8. The verified image is published to Docker Hub.
9. Authorized environments can pull the published image.

CI and CD are implemented as separate GitHub Actions
workflows.

## 3. Continuous Integration

Workflow: `.github/workflows/ci.yml`

Workflow name: CDEBite CI

### Triggers

- Pull requests targeting main.
- Pushes to main.
- Manual workflow dispatch.

### Execution environment

- GitHub-hosted Ubuntu 24.04 runner.
- Python 3.13.
- uv 0.12.18.
- Locked project dependencies.
- Job timeout: 15 minutes.

### Quality checks

The workflow performs:

1. Repository checkout.
2. uv installation.
3. Python installation.
4. Dependency lock validation.
5. Project dependency installation.
6. Ruff linting.
7. Python syntax compilation.
8. Python unit testing.
9. Dependency compatibility validation.

### Ruff configuration

Ruff is installed as a development dependency.

The linting policy is defined in `pyproject.toml`.

Selected rule groups:

- E4, E7 and E9: Python style and syntax checks.
- F: Python error detection.
- I: Import organization.
- UP: Python modernization.
- B: Common programming pitfalls.
- SIM: Code simplification.

The initial configured linting baseline identified
48 violations. These were resolved before merging the
CI implementation.

### Local quality verification

Run the following commands from the repository root:

```bash
uv lock --check
uv sync --locked --dev --no-install-project
uv run --locked ruff check extraction dags tests dbt_project
uv run --locked python -m compileall -q extraction dags tests dbt_project
uv run --locked python -m unittest discover -s tests -v
uv pip check
```

The CI workflow does not require live AWS, PostgreSQL,
Google Sheets or Snowflake credentials.

## 4. Continuous Delivery

Workflow: `.github/workflows/cd.yml`

Workflow name: CDEBite CD

### Publication conditions

The publication job executes only when:

- The CDEBite CI workflow completes successfully.
- The CI workflow was triggered by a push.
- The source branch is main.
- The source repository matches the CDEBite repository.

Successful pull request CI runs do not authorize
image publication.

### Build configuration

The CD workflow reuses the repository Dockerfile.

- Base image: apache/airflow:3.3.2.
- Target platform: linux/amd64.
- Application directory: /opt/cdebite.
- Application dependencies installed from uv.lock.
- Development dependencies excluded.
- Non-root Airflow runtime user.
- Job timeout: 30 minutes.

The image includes:

- Python source extraction and ingestion scripts.
- Snowflake loading utilities.
- Airflow DAGs and notification utilities.
- dbt models and configuration templates.
- Python regression tests.

The exact source commit validated by CI is checked
out and verified before building the image.

An OCI revision label records the source commit.

### Publication sequence

1. Checkout the tested source commit.
2. Verify the source revision.
3. Build the Airflow Docker image.
4. Verify runtime versions.
5. Execute container unit tests.
6. Inspect expected image contents.
7. Authenticate to Docker Hub.
8. Publish the commit-specific image.
9. Publish the latest tag when main has not advanced.
10. Inspect the published registry manifest.
11. Logout from Docker Hub.

Container unit tests execute with network access disabled.

## 5. Container registry

Registry: Docker Hub

Repository: `judoski366/cdebite-airflow`

Visibility: Private

Two image tags are used:

- Full Git commit SHA for source traceability.
- latest for the most recent eligible publication.

Commit-specific tags are not inherently immutable.
A registry digest provides a stronger reference to
a specific published image.

## 6. Authentication and security

Docker Hub authentication uses a dedicated personal
access token with Read and Write permissions.

Delete permissions and Cloud Sandboxes access are excluded.

The token has a 30-day validity period and must be
rotated before expiration if publication is to continue.

GitHub Actions repository secrets:

- DOCKERHUB_USERNAME
- DOCKERHUB_TOKEN

Secret values are not stored in the source repository.

Authentication uses Docker's password-stdin option.

The workflow logs out of Docker Hub after execution.

The Docker build context uses an allowlist and excludes
local credential files, private keys, environment files,
raw Parquet data and generated artifacts.

The image verification step checks the runtime user,
required application files and unexpected sensitive
filename candidates.

These controls do not constitute a comprehensive
vulnerability scan or secret-content audit.

## 7. Implementation and execution evidence

Verification date: 21 December 2026.

### Continuous Integration

- Pull request: #11.
- Implementation commit: 9d26c83.
- Merge commit: 50e5625.
- Configured lint violations resolved: 48.
- Remaining lint violations: 0.
- Python unit tests passed: 11.
- Pull request and main branch CI runs succeeded.

### Continuous Delivery

- Pull request: #12.
- Implementation commit: 95f3da1.
- Merge commit: cd5d32d.
- First automated CD workflow: successful.
- Workflow duration: 2 minutes 56 seconds.
- Build and publication job: 2 minutes 53 seconds.
- Docker Hub authentication: successful.
- Commit-specific and latest tags: published.
- Independent Docker Hub verification: successful.

### Published source revision

cd5d32d97b1c8a05ce2cdcc755fa422758dfc500

### Published image digest

sha256:2dd2efed1cedee790742726c7e67e417ab91b39ac645d8c05f43b70e88fb8ca9

### Image size

- Docker Hub compressed size: approximately 1.1 GB.
- Local reported content size: 1.18 GB.
- Local reported disk usage: 5.37 GB.

## 8. Independent image verification

The published image was independently pulled from
Docker Hub onto the local development environment.

The registry digest and embedded source revision
matched the automated publication evidence.

### Runtime verification results

| Component | Result |
|---|---|
| Apache Airflow | 3.3.2 |
| Python | 3.13.15 |
| dbt-core | 1.12.8 |
| dbt-snowflake | 1.12.6 |
| Ingestion dependency imports | 6/6 passed |
| Python unit tests | 11/11 passed |
| Unit test duration | 3.344 seconds |
| Image digest verification | Passed |
| Source revision verification | Passed |

The tested dependencies included boto3, psycopg,
pandas, PyArrow, Google API client and the Snowflake
Python connector.

### Reproducing the image verification

Authenticate to Docker Hub using an authorized account
before pulling the private image.

The following commands use PowerShell.

```powershell
$image = "judoski366/cdebite-airflow@sha256:2dd2efed1cedee790742726c7e67e417ab91b39ac645d8c05f43b70e88fb8ca9"

docker pull $image

docker run --rm --network none --entrypoint airflow $image version

docker run --rm --network none --entrypoint /opt/cdebite/.venv/bin/python $image --version

docker run --rm --network none --entrypoint /opt/cdebite/.venv/bin/dbt $image --version

docker run --rm --network none --workdir /opt/cdebite --entrypoint /opt/cdebite/.venv/bin/python $image -m unittest discover -s tests -v
```

The temporary verification containers do not require
live source credentials or existing Airflow volumes.

## 9. Operational limitations

- The published image has passed isolated runtime tests
  but has not yet replaced the existing local Airflow
  deployment.
- Live integration testing of the modified Snowflake
  loading paths remains outstanding.
- Python unit tests do not cover every ingestion and
  warehouse loading scenario.
- Comprehensive vulnerability and secret scanning
  remain outstanding.
- GitHub branch protection enforcement has not been
  independently verified.
- The Airflow base image is version-tagged rather
  than digest-pinned.
- Commit-specific image tags are not enforced as
  immutable by the workflow.
- The latest-tag safeguard reduces but does not
  eliminate concurrent publication risks.
- The Docker Hub access token is account-scoped rather
  than restricted to the CDEBite repository.
- Docker Hub authentication temporarily stores
  credentials in the hosted runner's Docker
  configuration before logout.
- Private repository access must be arranged for
  authorized project assessors.

## 10. Reference documentation

- GitHub Actions:
  https://docs.github.com/en/actions

- GitHub Actions workflow events:
  https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows

- Docker CLI authentication:
  https://docs.docker.com/reference/cli/docker/login/

- Docker Personal Access Tokens:
  https://docs.docker.com/security/access-tokens/

- Docker build automation:
  https://docs.docker.com/build/ci/github-actions/

- uv documentation:
  https://docs.astral.sh/uv/

- Ruff documentation:
  https://docs.astral.sh/ruff/
