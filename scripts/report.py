"""Build report.html and a Markdown run summary from the pipeline's results."""
import datetime, html, json, os

e = html.escape
needs = json.loads(os.environ.get("NEEDS_JSON", "{}"))


def load(path):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


bandit = load("reports/bandit/bandit.json")
audit = load("reports/pip-audit/audit.json")
sbom = load("reports/sbom/sbom.cdx.json")

issues = (bandit or {}).get("results", [])
vulns = [(d["name"], d["version"], v["id"], ",".join(v.get("fix_versions", [])) or "none")
         for d in (audit or {}).get("dependencies", []) for v in d.get("vulns", [])]
components = len((sbom or {}).get("components", [])) if sbom else None

res = {k: v.get("result", "unknown") for k, v in needs.items()}
ok = sum(r == "success" for r in res.values())
bad = sum(r in ("failure", "cancelled") for r in res.values())
skipped = sum(r == "skipped" for r in res.values())
na = lambda v: "n/a" if v is None else str(v)

repo = os.environ.get("GITHUB_REPOSITORY", "repo")
branch = os.environ.get("GITHUB_REF_NAME", "")
sha = os.environ.get("GITHUB_SHA", "")[:7]
run = f'{os.environ.get("GITHUB_SERVER_URL", "https://github.com")}/{repo}/actions/runs/{os.environ.get("GITHUB_RUN_ID", "")}'
now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

pill = lambda r: f'<span class="p {e(r)}">{e(r)}</span>'
jobs = "".join(f"<tr><td><code>{e(k)}</code></td><td>{pill(v)}</td></tr>" for k, v in res.items())
bandit_rows = "".join(
    f"<tr><td><code>{e(i['test_id'])}</code></td><td>{e(i['issue_severity'])}</td>"
    f"<td><code>{e(i['filename'])}:{i['line_number']}</code></td><td>{e(i['issue_text'])}</td></tr>"
    for i in issues[:30]) or '<tr><td colspan="4">None found, or no report available.</td></tr>'
vuln_rows = "".join(
    f"<tr><td>{e(n)} {e(v)}</td><td><code>{e(i)}</code></td><td>{e(f)}</td></tr>"
    for n, v, i, f in vulns[:50]) or '<tr><td colspan="3">None found, or no report available.</td></tr>'

page = f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Security report</title>
<style>
:root{{--bg:#f6f7f9;--s:#fff;--fg:#14202e;--m:#5b6878;--l:#dde2e9;--g:#16794c;--gb:#e3f4ec;--r:#b3261e;--rb:#fbe5e3;--k:#5b6878;--kb:#eceff3}}
@media(prefers-color-scheme:dark){{:root{{--bg:#0f1620;--s:#17212d;--fg:#e6ebf2;--m:#9aa7b8;--l:#2a3646;--g:#5fd49b;--gb:#12382a;--r:#ff8c84;--rb:#40191a;--k:#9aa7b8;--kb:#243040}}}}
body{{background:var(--bg);color:var(--fg);font:14px/1.5 system-ui,sans-serif;margin:0;padding:24px max(16px,env(safe-area-inset-left))}}
main{{max-width:960px;margin:auto;display:grid;gap:22px}}h1{{margin:0;font-size:1.5rem}}h2{{font-size:.8rem;letter-spacing:.08em;text-transform:uppercase;color:var(--m);margin:0 0 8px}}
.t{{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}}.t div{{background:var(--s);border:1px solid var(--l);border-radius:8px;padding:12px}}
.t b{{display:block;font:500 1.7rem ui-monospace,monospace}}.t span,.m{{color:var(--m);font-size:.85rem}}
.w{{background:var(--s);border:1px solid var(--l);border-radius:8px;overflow-x:auto}}table{{border-collapse:collapse;width:100%;min-width:480px}}
th,td{{text-align:left;padding:8px 12px;border-bottom:1px solid var(--l)}}th{{font-size:.75rem;color:var(--m)}}tr:last-child td{{border:0}}
.p{{padding:2px 9px;border-radius:99px;font-size:.78rem;font-weight:600}}.success{{background:var(--gb);color:var(--g)}}.failure,.cancelled{{background:var(--rb);color:var(--r)}}.skipped,.unknown{{background:var(--kb);color:var(--k)}}
</style><main>
<header><h1>Security report</h1><p class="m">{e(repo)} &middot; {e(branch)} @ {e(sha)} &middot; {now} &middot; <a href="{e(run)}">workflow run</a></p></header>
<section class="t"><div><b>{ok}</b><span>jobs passed</span></div><div><b>{bad}</b><span>jobs failed</span></div><div><b>{skipped}</b><span>skipped</span></div>
<div><b>{na(len(issues) if bandit else None)}</b><span>Bandit findings</span></div><div><b>{na(len(vulns) if audit else None)}</b><span>vulnerable dependencies</span></div><div><b>{na(components)}</b><span>SBOM components</span></div></section>
<section><h2>Jobs</h2><div class="w"><table><tr><th>Job</th><th>Result</th></tr>{jobs}</table></div></section>
<section><h2>Bandit findings</h2><div class="w"><table><tr><th>Rule</th><th>Severity</th><th>Location</th><th>Issue</th></tr>{bandit_rows}</table></div></section>
<section><h2>Vulnerable dependencies</h2><div class="w"><table><tr><th>Package</th><th>Advisory</th><th>Fixed in</th></tr>{vuln_rows}</table></div></section>
</main>"""
open("report.html", "w").write(page)

md = [f"## Security report: {ok} passed, {bad} failed, {skipped} skipped", "", "| Job | Result |", "|---|---|"]
md += [f"| {k} | {v} |" for k, v in res.items()]
md += ["", f"Bandit findings: {na(len(issues) if bandit else None)} · vulnerable dependencies: {na(len(vulns) if audit else None)} · SBOM components: {na(components)}"]
summary = os.environ.get("GITHUB_STEP_SUMMARY")
if summary:
    with open(summary, "a") as f:
        f.write("\n".join(md) + "\n")
print("report.html written")
