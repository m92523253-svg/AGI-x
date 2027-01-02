"""Fetch and index reproducible open formal-math benchmarks; upstream code is data only."""
from __future__ import annotations
import hashlib, json, re, subprocess, sys
from pathlib import Path

SOURCES = [
    ("putnambench", "https://github.com/trishullab/PutnamBench.git", "main", "Putnam competition formalizations"),
    ("minif2f", "https://github.com/facebookresearch/miniF2F.git", "main", "Olympiad and undergraduate statements"),
    ("formal_problem_solving", "https://github.com/Purewhite2019/formal_problem_solving_main.git", "main", "FormalMath500, MiniF2F-Solving, PutnamBench-Solving"),
    ("proofnet", "https://github.com/zhangir-azerbayev/ProofNet.git", "main", "371 undergraduate formal mathematics examples; Lean 3 legacy"),
    ("formal_conjectures", "https://github.com/google-deepmind/formal-conjectures.git", "main", "research conjectures and solved statements; never assume conjectures are solved"),
    ("mathlib4", "https://github.com/leanprover-community/mathlib4.git", "master", "large machine-checked Lean mathematics library"),
    ("metamath_setmm", "https://github.com/metamath/set.mm.git", "develop", "large database of machine-verifiable proven theorems"),
]
DECL = re.compile(r"^\s*(?:theorem|lemma|example)\s+([A-Za-z0-9_'.-]+)", re.M)
METAMATH = re.compile(r"^\s*([A-Za-z0-9_.-]+)\s+\$p\s+(.{1,12000}?)\$=", re.M | re.S)

def git(*args, cwd=None):
    p=subprocess.run(["git",*args],cwd=cwd,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    if p.returncode: raise RuntimeError(p.stderr[-2000:])
    return p.stdout.strip()

def main():
    root=Path(sys.argv[1] if len(sys.argv)>1 else "/tmp/prometheus-math-corpus").resolve()
    root.mkdir(parents=True,exist_ok=True)
    index={"schema":"prometheus.math-corpus.v2","sources":[],"problems":[],"totals":{}}
    for name,url,ref,description in SOURCES:
        dest=root/name
        if not (dest/".git").exists():
            if name in {"mathlib4","metamath_setmm","formal_conjectures"}:
                subprocess.run(["git","clone","--depth","1","--filter=blob:none","--no-checkout","--branch",ref,url,str(dest)],check=True)
                if name == "metamath_setmm":
                    git("sparse-checkout","init","--no-cone",cwd=dest)
                    git("sparse-checkout","set","set.mm",cwd=dest)
                else:
                    git("sparse-checkout","init","--cone",cwd=dest)
                    sparse={"mathlib4":["Mathlib"],"formal_conjectures":["FormalConjectures"]}[name]
                    git("sparse-checkout","set",*sparse,cwd=dest)
                git("checkout",ref,cwd=dest)
            else:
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
            matches=list(DECL.finditer(content))
            if not matches: continue
            source["lean_files"]+=1
            source["declarations"]+=len(matches)
            rel=p.relative_to(dest).as_posix()
            for pos,match in enumerate(matches):
                theorem=match.group(1)
                key=(name,rel,theorem)
                if key in seen: continue
                seen.add(key)
                end=matches[pos+1].start() if pos+1<len(matches) else min(len(content),match.start()+2400)
                snippet=content[match.start():min(end,match.start()+1800)].strip()
                label="research_statement_unclassified" if name=="formal_conjectures" else "reference_statement"
                index["problems"].append({"source":name,"path":rel,"name":theorem,"label":label,
                    "snippet":snippet[:1800],
                    "sha256":hashlib.sha256((rel+"\0"+theorem+"\0"+content).encode()).hexdigest()})
        if name == "metamath_setmm":
            for p in dest.rglob("*.mm"):
                if any(x in p.parts for x in (".git","build")): continue
                try: content=p.read_text(encoding="utf-8",errors="replace")
                except OSError: continue
                rel=p.relative_to(dest).as_posix()
                for match in METAMATH.finditer(content):
                    label,statement=match.group(1),match.group(2).strip()
                    index["problems"].append({"source":name,"path":rel,"name":label,
                        "label":"formally_proved_metamath","snippet":statement[:1000],
                        "sha256":hashlib.sha256((rel+"\\0"+label+"\\0"+statement).encode()).hexdigest()})
                    source["declarations"]+=1
        for p in dest.rglob("*.jsonl"):
            if any(x in p.parts for x in (".git",".lake","build")): continue
            try:
                with p.open(encoding="utf-8",errors="replace") as fh:
                    for line_no,line in enumerate(fh,1):
                        if not line.strip(): continue
                        try: row=json.loads(line)
                        except json.JSONDecodeError: continue
                        source["jsonl_records"]+=1
                        title=str(row.get("name") or row.get("id") or row.get("informal_problem") or row.get("problem") or f"{p.name}:{line_no}")
                        statement={k:row[k] for k in ("informal_problem","informal_statement","formal_statement","statement","informal_answer","formal_answer","formal_answer_type","header","hypotheses","conclusions","informal_proof","solution","proof") if isinstance(row.get(k),(str,list,dict))}
                        index["problems"].append({"source":name,"path":p.relative_to(dest).as_posix(),
                            "name":title[:180],"record":line_no,"snippet":json.dumps(statement,ensure_ascii=False)[:1800],
                            "label":"solved_answer_reference" if isinstance(row.get("formal_answer"),str) else "reference_statement","sha256":hashlib.sha256(line.encode()).hexdigest()})
            except OSError: pass
    index["totals"]={"sources":len(index["sources"]),"lean_files":sum(x["lean_files"] for x in index["sources"]),
        "formal_declarations":sum(x["declarations"] for x in index["sources"]),
        "metamath_proven_theorems":sum(1 for x in index["problems"] if x.get("label")=="formally_proved_metamath"),
        "jsonl_records":sum(x["jsonl_records"] for x in index["sources"]),
        "indexed_items":len(index["problems"])}
    out=root/"index.json"
    out.write_text(json.dumps(index,indent=2,ensure_ascii=False),encoding="utf-8")
    print(json.dumps({"index":str(out),"totals":index["totals"],"sources":index["sources"]},ensure_ascii=False))
if __name__=="__main__": main()
