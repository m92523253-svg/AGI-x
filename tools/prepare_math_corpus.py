"""Fetch and index reproducible, permissively licensed formal-math benchmarks.

The scanner treats upstream repositories as data only: it never imports or
executes their code. Each checkout is pinned by the resolved commit SHA and
its license text is copied into the run artifact directory.
"""
from __future__ import annotations
import hashlib, json, re, subprocess, sys
from pathlib import Path

SOURCES = [
    ("putnambench", "https://github.com/trishullab/PutnamBench.git", "main",
     "multi-language undergraduate Putnam problems; verify per-file license"),
    ("minif2f", "https://github.com/facebookresearch/miniF2F.git", "v2",
     "Olympiad and undergraduate formal statements; Apache/MIT subtrees"),
    ("formal_problem_solving", "https://github.com/Purewhite2019/formal_problem_solving_main.git", "main",
     "FormalMath500, MiniF2F-Solving and PutnamBench-Solving JSONL datasets"),
    ("proofnet", "https://github.com/zhangir-azerbayev/ProofNet.git", "master",
     "371 undergraduate formal mathematics examples; Lean 3 legacy dataset"),
]
DECL = re.compile(r"^\s*(?:theorem|lemma|def|example)\s+([A-Za-z0-9_'.-]+)", re.M)

def git(*args, cwd=None):
    p=subprocess.run(["git",*args],cwd=cwd,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    if p.returncode: raise RuntimeError(p.stderr[-2000:])
    return p.stdout.strip()

def main():
    root=Path(sys.argv[1] if len(sys.argv)>1 else "/tmp/prometheus-math-corpus").resolve()
    root.mkdir(parents=True,exist_ok=True)
    index={"schema":"prometheus.math-corpus.v1","sources":[],"problems":[],"totals":{}}
    for name,url,ref,description in SOURCES:
        dest=root/name
        if not (dest/".git").exists():
            subprocess.run(["git","clone","--depth","1","--filter=blob:none","--branch",ref,url,str(dest)],check=True)
        sha=git("rev-parse","HEAD",cwd=dest)
        license_files=[]
        for candidate in ("LICENSE","LICENSE.md","LICENSE.txt","COPYING"):
            p=dest/candidate
            if p.is_file():
                raw=p.read_bytes()
                target=root/"licenses"/f"{name}-{candidate.replace('/','_')}"
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(raw)
                license_files.append({"file":candidate,"sha256":hashlib.sha256(raw).hexdigest()})
        source={"name":name,"url":url,"ref":ref,"commit":sha,"description":description,
                "license_files":license_files,"lean_files":0,"declarations":0,"jsonl_records":0}
        index["sources"].append(source)
        seen=set()
        for p in dest.rglob("*.lean"):
            if any(x in p.parts for x in (".git",".lake","build")): continue
            try: content=p.read_text(encoding="utf-8",errors="replace")
            except OSError: continue
            names=DECL.findall(content)
            if not names: continue
            source["lean_files"]+=1
            source["declarations"]+=len(names)
            rel=p.relative_to(dest).as_posix()
            for theorem in names:
                key=(name,rel,theorem)
                if key in seen: continue
                seen.add(key)
                index["problems"].append({"source":name,"path":rel,"name":theorem,
                    "sha256":hashlib.sha256((rel+"\0"+theorem+"\0"+content).encode()).hexdigest()})
        for p in dest.rglob("*.jsonl"):
            if any(x in p.parts for x in (".git",".lake","build")): continue
            try:
                with p.open(encoding="utf-8",errors="replace") as fh:
                    for line_no,line in enumerate(fh,1):
                        if not line.strip(): continue
                        try: row=json.loads(line)
                        except json.JSONDecodeError: continue
                        source["jsonl_records"]+=1
                        title=str(row.get("name") or row.get("id") or row.get("problem") or f"{p.name}:{line_no}")
                        index["problems"].append({"source":name,"path":p.relative_to(dest).as_posix(),
                            "name":title[:180],"record":line_no,
                            "sha256":hashlib.sha256(line.encode()).hexdigest()})
            except OSError: pass
    index["totals"]={"sources":len(index["sources"]),"lean_files":sum(x["lean_files"] for x in index["sources"]),
        "formal_declarations":sum(x["declarations"] for x in index["sources"]),
        "jsonl_records":sum(x["jsonl_records"] for x in index["sources"]),
        "indexed_items":len(index["problems"])}
    out=root/"index.json"
    out.write_text(json.dumps(index,indent=2,ensure_ascii=False),encoding="utf-8")
    print(json.dumps({"index":str(out),"totals":index["totals"],"sources":index["sources"]},ensure_ascii=False))
if __name__=="__main__": main()
