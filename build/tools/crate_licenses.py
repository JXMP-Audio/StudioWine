#!/usr/bin/env python3
"""crate_licenses.py OUTDIR — copy the licence files of every crate linked into the
launcher (normal dependencies of the release build) to OUTDIR/<crate>-<version>/."""
import json, os, shutil, subprocess, sys

out = sys.argv[1]
meta = json.loads(subprocess.run(
    ["cargo", "metadata", "--format-version", "1", "--locked", "--filter-platform", "x86_64-unknown-linux-gnu"],
    check=True, capture_output=True, text=True).stdout)
pkgs = {p["id"]: p for p in meta["packages"]}
nodes = {n["id"]: n for n in meta["resolve"]["nodes"]}

# Walk normal (non-dev, non-build) dependencies from the root crate.
todo, seen = [meta["resolve"]["root"]], set()
while todo:
    pid = todo.pop()
    if pid in seen:
        continue
    seen.add(pid)
    for dep in nodes[pid]["deps"]:
        if any(k["kind"] is None for k in dep["dep_kinds"]):
            todo.append(dep["pkg"])

MIT = """Permission is hereby granted, free of charge, to any person obtaining a copy of this
software and associated documentation files (the "Software"), to deal in the Software without
restriction, including without limitation the rights to use, copy, modify, merge, publish,
distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the
Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or
substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING
BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND
NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM,
DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""

os.makedirs(out, exist_ok=True)
apache = None  # the Apache-2.0 text, taken from a crate that ships it
for p in pkgs.values():
    d = os.path.dirname(p["manifest_path"])
    for f in ("LICENSE-APACHE", "LICENSE-APACHE.md", "LICENSE-APACHE-2.0"):
        if os.path.isfile(os.path.join(d, f)):
            apache = os.path.join(d, f)
            break
    if apache:
        break
if apache:
    shutil.copy(apache, os.path.join(out, "Apache-2.0.txt"))
index = []
for pid in sorted(seen, key=lambda i: pkgs[i]["name"]):
    p = pkgs[pid]
    if pid == meta["resolve"]["root"]:
        continue
    src = os.path.dirname(p["manifest_path"])
    files = [f for f in os.listdir(src) if f.upper().startswith(("LICENSE", "LICENCE", "COPYING", "NOTICE", "UNLICENSE"))]
    dst = os.path.join(out, f'{p["name"]}-{p["version"]}')
    os.makedirs(dst, exist_ok=True)
    for f in files:
        shutil.copy(os.path.join(src, f), dst)
    lic = p.get("license") or ""
    if not files and "MIT" in lic:
        # The crate's licence file lives at its repository root only: write the MIT
        # terms with the authors the crate names.
        authors = ", ".join(p.get("authors") or [p["name"] + " contributors"])
        with open(os.path.join(dst, "LICENSE-MIT"), "w") as fh:
            fh.write(f"Copyright (c) {authors}\n\n{MIT}")
        files = ["LICENSE-MIT (generated)"]
    index.append(f'{p["name"]} {p["version"]}: {p.get("license") or "see files"}' + ("" if files else " (no licence file in the crate)") + (" — Apache-2.0 text: ../Apache-2.0.txt" if "Apache" in (p.get("license") or "") else ""))
with open(os.path.join(out, "INDEX.txt"), "w") as f:
    f.write("Crates compiled into the StudioWine launcher and their licences. Their source is on\n"
            "crates.io under the name and version listed (e.g. option-ext, MPL-2.0, unmodified).\n\n"
            + "\n".join(index) + "\n")
print(f"{len(index)} crate licences in {out}")
