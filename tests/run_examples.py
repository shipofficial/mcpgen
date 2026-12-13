#!/usr/bin/env python3
"""Regenerate every example server with mcpgen and run the mock-API harness on it. Exit 1 on any failure."""
import json, subprocess, sys, tempfile
from pathlib import Path
import yaml
ROOT = Path(__file__).resolve().parent.parent
total = passed = 0; failed = []
for ex in sorted((ROOT / "examples").iterdir()):
    if not ex.is_dir(): continue
    cur = ex / "curation.yaml"; spec = sorted((ex / "spec").iterdir())[0]
    name = yaml.safe_load(cur.read_text())["name"]
    out = Path(tempfile.mkdtemp()) / name
    subprocess.run(["mcpgen", "generate", "--spec", str(spec), "--curation", str(cur), "--out", str(out)], check=True, cwd=ROOT)
    sj = json.loads((out / "server.json").read_text())
    assert sj["name"] == "dev.shipofficial/" + name.removesuffix("-mcp"), sj["name"]
    rep = out.parent / "reports"
    rc = subprocess.run([sys.executable, str(ROOT / "harness/run.py"), "--server-dir", str(out), "--spec", str(spec), "--out", str(rep)]).returncode
    c = json.loads((rep / "scorecard.json").read_text())
    total += c["tests"]["total"]; passed += c["tests"]["passed"]
    if rc != 0: failed.append(name)
    print(f"== {name}: {c['tests']['passed']}/{c['tests']['total']} readiness {c.get('readiness')}", flush=True)
print(f"TOTAL {passed}/{total}; failed servers: {failed or 'none'}")
sys.exit(1 if failed else 0)
