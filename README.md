# Secure CI/CD Demo

This project demonstrates a small FastAPI service with automated security checks in GitHub Actions.

| Check | Tool | What it finds |
| --- | --- | --- |
| Secrets | Gitleaks | Leaked credentials and sensitive values in Git history |
| SAST | Bandit | Security weaknesses in Python source code |
| SCA | pip-audit | Known vulnerabilities in Python dependencies |
| Container | Trivy | Vulnerabilities in the Docker image and operating system packages |
| DAST | OWASP ZAP Baseline | Common web application risks in the running service |

## Run locally

Create a virtual environment and install dependencies:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Run the tests:

```bash
python -m pytest -q
```

Run individual security checks:

```bash
bandit -r app -ll
pip-audit -r requirements.txt
```

Build and run the container:

```bash
docker build -t secure-cicd:local .
docker run --rm -p 8000:8000 secure-cicd:local
```

The API will be available at `http://localhost:8000/health` and `http://localhost:8000/add?a=2&b=3`.

## Limitations

- No fuzzing
- No IaC scan
- No SBOM
- GitHub Actions are not yet pinned by SHA
