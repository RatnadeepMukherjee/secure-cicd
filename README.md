# Secure CI/CD Demo

[![security](https://github.com/RatnadeepMukherjee/secure-cicd/actions/workflows/security.yml/badge.svg)](https://github.com/RatnadeepMukherjee/secure-cicd/actions/workflows/security.yml)

A small FastAPI service with a hardened GitHub Actions pipeline. It runs security checks on every pull request and every push to `main`, fails the build on real problems, fixes what it safely can, and ends with an HTML report.

## Pipeline

| Job | Tool | What it finds |
| --- | --- | --- |
| `test` | pytest | Broken behaviour |
| `secrets` | Gitleaks | Leaked credentials in Git history |
| `sast-bandit` | Bandit | Insecure patterns in Python source |
| `sonar` | SonarQube Cloud | Code quality and security issues (quality gate blocks the build) |
| `sca-pip-audit` | pip-audit | Known vulnerabilities in dependencies |
| `container-scan` | Trivy | CVEs in the image and OS packages (fails on fixable HIGH/CRITICAL) |
| `iac-scan` | Trivy config | Misconfigurations in the Dockerfile |
| `fuzz-api` | Schemathesis | Crashes and bad responses from malformed API input |
| `dast-zap` | OWASP ZAP baseline | Common web risks in the running service (fails the build) |
| `sbom` | Trivy (CycloneDX) | Software bill of materials for the image |
| `sign` | cosign (keyless) | Signs the image pushed to ghcr.io (`main` only) |
| `report` | `scripts/report.py` | Builds the HTML dashboard from all results |

## Hardening

- Every action is pinned to a full commit SHA, with the tag in a comment.
- Each job declares least-privilege `permissions` and a `timeout-minutes`.
- Image signing uses OIDC (keyless), so there are no long-lived keys.
- The container runs as a non-root user, and the app sends security headers (CSP, nosniff, X-Frame-Options and others).
- Dependabot opens weekly update PRs for pip, GitHub Actions and Docker.

## Report dashboard

The last job, `report`, always runs, even when other jobs fail. It builds `report.html` and uploads it as the `security-report` artifact.

To open it: go to the workflow run, scroll to **Artifacts**, download `security-report`, and open `report.html`.

It shows:
- Jobs passed, failed and skipped
- Bandit findings
- Vulnerable dependencies and the version that fixes each
- SBOM component count

The same summary appears on the run page.

## Auto-fix

`autofix.yml` fixes the safe things automatically:

| Job | Trigger | Action |
| --- | --- | --- |
| `lint-fix` | Pull request from this repo | Runs ruff and commits the fixes to the PR branch |
| `deps-fix` | Weekly or manual | Runs `pip-audit --fix` and opens a PR with the upgraded versions |
| `automerge` | Dependabot PR | Merges after the required checks pass |

Not auto-fixed: Bandit findings, base-image CVEs, ZAP findings, Sonar issues and leaked secrets. A person reviews these, because a wrong automatic change could break the app or hide a real issue.

Setup: allow Actions to create pull requests, enable auto-merge, and require the checks on `main`. An optional `AUTOFIX_TOKEN` secret (a fine-grained personal access token) lets the auto-fix commits trigger the checks.

## What I found and fixed

**1. Nine HIGH CVEs in the base image (Trivy)**
- Trivy failed the build on 9 fixable HIGH vulnerabilities in the Debian packages of `python:3.12-slim` (libc6, openssl, libzstd1 and related). The Python dependencies had none.
- Fix: `apt-get upgrade` in the Dockerfile, before dropping to the non-root user. Rebuilt and rescanned: green.

**2. Command injection (Bandit B602, CWE-78)**
- On the `demo/vulnerable` branch I added a `/ping` endpoint that built a shell command from user input. Bandit failed the build (High severity, High confidence).
- Example exploit: `/ping?host=8.8.8.8;cat /etc/passwd`.
- Fix: validate the input as an IP address and call `subprocess.run` with an argument list and no shell. Build went green.
- The vulnerable branch is never merged into `main`.

**3. Vulnerable dependency, fixed automatically**
- On `demo/auto-fix` I added `requests==2.19.0`. pip-audit reported 37 vulnerabilities in 3 packages and failed the build.
- `pip-audit --fix` upgraded `requests`, `idna` and `urllib3`. The rescan was clean.

**4. Smaller findings**
- Dockerfile `CMD` changed to exec form (flagged by SonarQube for IDE).
- Sonar project key was wrong (`id=` copied from the URL); corrected.
- Sonar's free plan blocks the quality gate on non-main branches, so the pipeline runs on pull requests and `main` pushes only.
- Actions pinned by SHA (flagged by rule S7637).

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

## Remaining gaps

- Dependencies are unpinned and there is no hashed lockfile, so `pip-audit --fix` has little to change.
- Findings are not ranked by EPSS or KEV yet.
- Branch protection with required checks must be set manually in repo settings.
- Planned: an LLM step that summarises scan output for developers. The scanners still decide pass or fail, and a human reviews the summary.