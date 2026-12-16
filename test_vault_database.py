#!/usr/bin/env python3
"""Exercise the SQLite schema and import semantics used by XAT's Android client."""
import json, sqlite3, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
seed=json.loads((ROOT/'app/src/main/assets/agi_xat_vault.json').read_text())
with tempfile.NamedTemporaryFile(suffix='.db') as tmp:
    db=sqlite3.connect(tmp.name)
    db.executescript('''
    CREATE TABLE entries(id TEXT PRIMARY KEY,kind TEXT,title TEXT,body TEXT,tags TEXT,created_at TEXT,source TEXT,verified INTEGER,raw_json TEXT);
    CREATE TABLE runs(run_id TEXT PRIMARY KEY,benchmark_version TEXT,benchmark_id TEXT,status TEXT,created_at TEXT,adapter_id TEXT,task_count INTEGER,attempt_count INTEGER,source_files TEXT,raw_json TEXT);
    CREATE TABLE attempts(id TEXT PRIMARY KEY,run_id TEXT,task_id TEXT,domain TEXT,score REAL,status TEXT,seed INTEGER,evaluator_id TEXT,output TEXT,failure TEXT,raw_json TEXT);
    CREATE TABLE source_files(name TEXT PRIMARY KEY,sha256 TEXT,size_bytes INTEGER,entries INTEGER,imported_at TEXT);
    ''')
    for source in seed['source_archives']:
        db.execute('INSERT INTO source_files VALUES(?,?,?,?,?)',(source['name'],source['sha256'],source['size_bytes'],source['entries'],'2026-12-13'))
    for r in seed['runs']:
        raw=r['raw_json']; run=raw['run']
        db.execute('INSERT INTO runs VALUES(?,?,?,?,?,?,?,?,?,?)',(r['run_id'],r['benchmark_version'],r['benchmark_id'],r['status'],r['created_at'],r['adapter_id'],r['task_count'],r['attempt_count'],json.dumps(r['source_files']),json.dumps(raw)))
        for i,a in enumerate(run.get('attempts',[])):
            db.execute('INSERT INTO attempts VALUES(?,?,?,?,?,?,?,?,?,?,?)',(r['run_id']+'#'+str(i),r['run_id'],a.get('task_id'),a.get('domain'),a.get('score'),a.get('status'),a.get('seed'),a.get('evaluator_id'),a.get('agent_output'),a.get('failure_reason'),json.dumps(a)))
    for e in seed['special_evidence']:
        db.execute('INSERT INTO entries VALUES(?,?,?,?,?,?,?,?,?)',('evidence-'+str(db.execute('select count(*) from entries').fetchone()[0]),'evidence',e['title'],e.get('body') or json.dumps(e.get('raw_json',{})), 'AGI-XAT, imported', '2026-12-13',e['source'],0,json.dumps(e.get('raw_json',{}))))
    for m in seed['project_memory']:
        db.execute('INSERT INTO entries VALUES(?,?,?,?,?,?,?,?,?)',('memory-'+str(db.execute('select count(*) from entries').fetchone()[0]),'memory',m['title'],m['body'],m['tags'],'2026-12-13',m['source'],0,'{}'))
    db.commit()
    counts={t:db.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0] for t in ('source_files','runs','attempts','entries')}
    assert counts['source_files']==10 and counts['runs']==30 and counts['attempts']==210 and counts['entries']==12, counts
    assert db.execute("SELECT COUNT(*) FROM runs WHERE benchmark_version='0.2.1'").fetchone()[0] >= 6
    assert db.execute("SELECT COUNT(*) FROM attempts WHERE task_id='XAT-06-SCIENCE-001'").fetchone()[0] > 0
    assert db.execute("SELECT COUNT(*) FROM attempts WHERE domain='learning' AND score=1.0").fetchone()[0] > 0
    # Search queries expected to work through the app's LIKE strategy.
    assert db.execute("SELECT COUNT(*) FROM attempts WHERE task_id LIKE ? OR domain LIKE ?",('%SCIENCE%','%science%')).fetchone()[0] > 0
    assert db.execute("SELECT COUNT(*) FROM entries WHERE body LIKE ?",('%cross-session%',)).fetchone()[0] > 0
    assert db.execute("SELECT COUNT(*) FROM entries WHERE kind='memory'").fetchone()[0] == 4
    # Restart persistence: close and reopen the same DB file.
    db.close(); db=sqlite3.connect(tmp.name)
    assert db.execute('SELECT COUNT(*) FROM attempts').fetchone()[0]==210
    db.close()
print('PASS: SQLite schema/import simulation')
print('PASS: 10 sources, 30 runs, 210 attempts, 8 evidence documents, 4 project memories')
print('PASS: benchmark and task-level search queries')
print('PASS: records survive database close/reopen')
