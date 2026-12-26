"""Portable integration: real sqlite3 CLI and temporary database, verified with Python sqlite3."""
import os,sys,pathlib,tempfile,subprocess,json,sqlite3,contextlib
runtime=pathlib.Path(sys.argv[1]).resolve()
script='''
addm //sqlite,Console//
#[sqlite,Console]#.init()
assert(sqlite.available())
assert(sqlite.version().len()>0)
var db:(string)="test database.sqlite"
sqlite.execute(db,"CREATE TABLE t(id INTEGER PRIMARY KEY, title TEXT, n INTEGER, x REAL, z TEXT, b BLOB)")
var malicious:(string)="x'); DROP TABLE t; -- héllø 世界"
var blob:(bytes)=bytes([0,127,255])
sqlite.execute(db,"INSERT INTO t(title,n,x,z,b) VALUES(?1,?2,?3,?4,?5)",[malicious,-9223372036854775808,1.25,VOID,blob])
var rows:(lst)=sqlite.query(db,"SELECT title,n,x,z,hex(b) AS b FROM t WHERE title=?1",[malicious])
assert(rows.len()==1)
assert(rows[0]["title"]==malicious AND rows[0]["n"]== -9223372036854775808 AND rows[0]["x"]==1.25 AND rows[0]["z"]==VOID AND rows[0]["b"]=="007FFF")
assert(sqlite.query(db,"SELECT * FROM t WHERE 0").len()==0)
assert(sqlite.queryOne(db,"SELECT id FROM t WHERE 0")==VOID)
var row:(dct)=sqlite.queryOne(db,"SELECT id FROM t")
assert(row["id"]==1)
sqlite.transaction(db,["INSERT INTO t(title) VALUES(?1)","INSERT INTO t(title) VALUES(?2)"],["transaction1","transaction2"])
row=sqlite.queryOne(db,"SELECT count(*) AS n FROM t")
assert(row["n"]==3)
var caught:(bool)=FALSE
try:{sqlite.transaction(db,["INSERT INTO t(title) VALUES('rolled back')","INSERT INTO nonexistent VALUES(1)"])}except():{caught=TRUE}
assert(caught)
row=sqlite.queryOne(db,"SELECT count(*) AS n FROM t")
assert(row["n"]==3)
caught=FALSE
try:{sqlite.query(db,"DELETE FROM t RETURNING id")}except():{caught=TRUE}
assert(caught)
caught=FALSE
try:{sqlite.execute(db," .shell echo unsafe")}except():{caught=TRUE}
assert(caught)
caught=FALSE
try:{sqlite.execute(db,"\n. quit")}except():{caught=TRUE}
assert(caught)
caught=FALSE
try:{sqlite.query(db,"SELECT ?1 AS n",[9223372036854775808])}except():{caught=TRUE}
assert(caught)
caught=FALSE
try:{sqlite.execute(db,"SELECT 1",[],0)}except():{caught=TRUE}
assert(caught)
row=sqlite.queryOne(db,"SELECT typeof(?1) AS t,?1 AS v",[TRUE])
assert(row["t"]=="integer" AND row["v"]==1)
Console.println("SQLITE_OK")
'''
with tempfile.TemporaryDirectory() as td:
    path=pathlib.Path(td)
    p=path/"test.lmno";p.write_text(script,encoding="utf-8")
    cp=subprocess.run([runtime,p],cwd=td,env=dict(os.environ,LUMINO_LEGACY="0"),encoding="utf-8",capture_output=True,timeout=60)
    print(cp.stdout,cp.stderr)
    assert cp.returncode==0 and "SQLITE_OK" in cp.stdout
    db=path/"test database.sqlite"
    with contextlib.closing(sqlite3.connect(db)) as con:
        rows=con.execute("SELECT title,n,x,z,b FROM t ORDER BY id").fetchall()
        assert rows==[("x'); DROP TABLE t; -- héllø 世界",-9223372036854775808,1.25,None,b"\x00\x7f\xff"),("transaction1",None,None,None,None),("transaction2",None,None,None,None)]
