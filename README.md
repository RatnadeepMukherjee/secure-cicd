# Secure CI/CD Demo

[![security](https://github.com/RatnadeepMukherjee/secure-cicd/actions/workflows/security.yml/badge.svg)](https://github.com/RatnadeepMukherjee/secure-cicd/actions/workflows/security.yml)

A small FastAPI service with a GitHub Actions pipeline that runs security checks on every push and pull request, and fails the build when a check finds a real problem.

## Pipeline

| Check | Tool | What it finds |
| --- | --- | --- |
| Tests | pytest | Broken behaviour |
| Secrets | Gitleaks | Leaked credentials in Git history |
| SAST | Bandit, SonarQube Cloud | Insecure patterns in Python source |
| SCA | pip-audit | Known vulnerabilities in dependencies |
| Container | Trivy | CVEs in the image and OS packages (fails on fixable HIGH/CRITICAL) |
| DAST | OWASP ZAP baseline | Common web risks in the running service (report only) |

Dependabot opens weekly update PRs for pip, GitHub Actions and Docker. The pipeline runs against each one.

## What I found and fixed

**1. Nine HIGH CVEs in the base image (Trivy)**
- Trivy failed the build on 9 fixable HIGH vulnerabilities in Debian packages of `python:3.12-slim` (libc6, openssl, libzstd1 and related). The Python dependencies had none.
- Fix: `apt-get upgrade` in the Dockerfile, before dropping to the non-root user. Rebuilt and rescanned: green.

**2. Command injection (Bandit B602, CWE-78)**
- On the `demo/vulnerable` branch I added a `/ping` endpoint that built a shell command from user input. Bandit failed the build (High severity, High confidence).
- Example exploit: `/ping?host=8.8.8.8;cat /etc/passwd`.
- Fix: validate the input as an IP address and call `subprocess.run` with an argument list and no shell. Build went green.
- The vulnerable branch is never merged into `main`.

**3. Smaller findings**
- Dockerfile `CMD` changed to exec form (flagged by SonarQube for IDE).
- Sonar project key was wrong (`id=` copied from the URL); corrected.
- `sonarqube-scan-action` bumped after the log warned the old version was unsupported.

## Run locally

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q
bandit -r app -ll
pip-audit -r requirements.txt
docker build -t secure-cicd:local .
docker run --rm -p 8000:8000 secure-cicd:local
```

Then open `http://localhost:8000/health` or `http://localhost:8000/add?a=2&b=3`.

## Limitations and next steps

- The Sonar quality gate reports but does not block the build yet (`sonar.qualitygate.wait=true` would enforce it).
- ZAP runs in report-only mode (`fail_action: false`).
- Actions are pinned by version tag, not commit SHA.
- No branch protection or required status checks yet.
- No SBOM or image signing (Syft and Cosign are the next additions).
- No IaC scan and no fuzzing.
- Planned: an LLM step that summarises scan output for developers. The scanners would still decide pass or fail, and a human would review the summary.