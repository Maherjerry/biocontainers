"""Run inside the clean B0 worktree. Simulate only the local, reviewed matrix shell step."""
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import yaml

def check(ok, detail):
    if not ok:
        raise SystemExit("FAIL: " + detail)

def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()

workflow = ".github/workflows/build-images.yml"
files = git("ls-files", "--", "tools").splitlines()
tools = sorted(p.split("/")[1] for p in files if p.count("/") == 2 and p.endswith("/Dockerfile"))
check(sorted(p.parent.name for p in Path("tools").glob("*/Dockerfile")) == tools,
      "working Dockerfiles differ from HEAD. Check that you are in the B0 worktree.")
jobs = yaml.safe_load(Path(workflow).read_text())["jobs"]
detect = jobs["detect"]
steps = {s.get("id"): s for s in detect["steps"]}
body = steps["set-matrix"]["run"]
filters = yaml.safe_load(steps["filter"]["with"]["filters"])
subprocess.run(["/bin/bash", "-n", "-c", body], check=True)
check(detect.get("permissions") == {"contents":"read", "pull-requests":"read"}, "detect permissions")
check(all(filters.get(t) == [f"tools/{t}/**"] for t in tools), "missing routing rule for a real tool")
print("PASS  Bash syntax, declared read permissions and filter paths")

# Substitute simulated GitHub event values. Run the actual Bash from the edited file.
with tempfile.TemporaryDirectory() as temp:
    out = Path(temp) / "output"
    def matrix(event, changed=(), tag=None, cwd="."):
        ref = "refs/tags/"+tag if tag else ("refs/pull/1/merge" if event == "pull_request" else "refs/heads/main")
        values = {"github.event_name":event, "github.ref":ref, "github.ref_name":ref.split("/",2)[2]}
        values.update({"steps.filter.outputs."+t: str(t in changed).lower() for t in filters})
        script = re.sub(r"\$\{\{\s*([^}]+?)\s*\}\}",lambda m: values[m[1].strip()],body)
        out.write_text("")
        subprocess.run(["/bin/bash", "-e", "-c", script], cwd=cwd, check=True,
                       stdout=subprocess.DEVNULL, env={"PATH":os.environ["PATH"],"GITHUB_OUTPUT":str(out)})
        lines = [line[7:] for line in out.read_text().splitlines() if line.startswith("matrix=")]
        check(len(lines)==1, "expected one matrix output")
        return json.loads(lines[0])

    manual = matrix("workflow_dispatch")
    names = [row["tool"] for row in manual]
    check(sorted(names)==tools, f"manual list: {len(names)} entries vs {len(tools)} Dockerfiles. "
          f"Extra {sorted(set(names)-set(tools))}, omitted {sorted(set(tools)-set(names))}, "
          f"duplicates {len(names)-len(set(names))}")
    print(f"PASS  Manual fallback matches all {len(tools)} indexed Dockerfiles exactly once")
    for event in ("pull_request", "push"):
        for t in tools:
            check(matrix(event, [t])==[{"tool":t}], f"{event} for {t}")
        check(matrix(event)==[], f"empty {event}")
    print(f"PASS  {2*len(tools)} single-tool push/PR simulations and both empty cases")
    check(matrix("workflow_dispatch", ["rose"])==[{"tool":"rose"}], "manual with one changed tool")
    check(matrix("push", tag="rose/v1.2.0")==[{"tool":"rose","version":"v1.2.0"}], "tag")
    check(matrix("workflow_dispatch", cwd=temp)==[], "empty tools directory")
    demo = Path(temp) / "tools" / "example"
    demo.mkdir(parents=True)
    (demo / "Dockerfile").touch()
    (demo.parent / "missing").mkdir()
    check(matrix("workflow_dispatch", cwd=temp)==[{"tool":"example"}], "dynamic Dockerfile discovery")
    print("PASS  Manual selection, tag parsing and empty/new directories")
print("NOTE  The PASS lines above test the matrix shell step with substituted inputs. "
      "They do not exercise GitHub events, paths-filter, permissions or Docker builds; "
      "the workflow's other jobs do that for the one push that triggered this run.")
