"""Portable integration: real sqlite3 CLI and temporary database, verified with Python sqlite3."""
import os,sys,pathlib,tempfile,subprocess,json,sqlite3,contextlib,shutil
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
row=sqlite.queryOne(db,"SELECT typeof(?1) AS t,?1 AS v",[1.0])
assert(row["t"]=="real" AND row["v"]==1.0)
row=sqlite.queryOne(db,"SELECT typeof(?1) AS t,hex(?1) AS v",[bytes([])])
assert(row["t"]=="blob" AND row["v"]=="")
Console.println("SQLITE_OK")
'''
with tempfile.TemporaryDirectory() as td:
    path=pathlib.Path(td)
    # SQLite 3.55.0 can return code 1 without diagnostics for .parameter
    # commands when -bail is enabled. Probe the actual executable and prove
    # that the guarded workaround detects a missing/wrong binding before SQL.
    cli=shutil.which("sqlite3")
    assert cli, "sqlite3 CLI not on PATH"
    init=path/"empty init.sql";init.touch()
    base=[cli,"-batch","-bail","-safe","-init",str(init),"-json"]
    def probe(commands,sql="SELECT ?1 AS v",readonly=False):
        argv=base+(["-readonly"] if readonly else [])
        for command in commands:argv.extend(["-cmd",command])
        argv.extend(["--",str(path/"probe.sqlite"),sql])
        result=subprocess.run(argv,stdin=subprocess.DEVNULL,capture_output=True,encoding="utf-8",timeout=30)
        print("SQLite CLI probe",result.returncode,repr(result.stdout),repr(result.stderr),flush=True)
        return result
    version=subprocess.run([cli,"-version"],capture_output=True,encoding="utf-8",check=True).stdout.strip()
    baseline=probe([".parameter init",".parameter set ?1 123"])
    print("SQLite version",version,"original parameter/bail exit",baseline.returncode,flush=True)
    def guarded_probe(binding):
        commands=[".bail off",".parameter init",binding,".bail on",
            "CREATE TEMP TABLE __lumino_check_bound(v INTEGER CHECK(v=1));"
            "INSERT INTO __lumino_check_bound SELECT CASE WHEN ?1 IS expected AND typeof(?1)=typeof(expected) THEN 1 ELSE 0 END FROM (SELECT 123 AS expected);"
            "DROP TABLE __lumino_check_bound;"]
        return probe(commands,"CREATE TABLE IF NOT EXISTS marker(v); INSERT INTO marker VALUES(?1);")
    good=guarded_probe(".parameter set ?1 123")
    assert good.returncode==0
    assert guarded_probe(".parameter set ?1 124").returncode!=0
    assert guarded_probe(".parameter set ?2 123").returncode!=0
    assert guarded_probe(".parameter set ?1 123.0").returncode!=0
    with contextlib.closing(sqlite3.connect(path/"probe.sqlite")) as con:
        assert con.execute("SELECT v FROM marker").fetchall()==[(123,)]
    p=path/"test.lmno";p.write_text(script,encoding="utf-8")
    cp=subprocess.run([runtime,p],cwd=td,env=dict(os.environ,LUMINO_LEGACY="0"),encoding="utf-8",capture_output=True,timeout=60)
    print(cp.stdout,cp.stderr)
    assert cp.returncode==0 and "SQLITE_OK" in cp.stdout
    db=path/"test database.sqlite"
    with contextlib.closing(sqlite3.connect(db)) as con:
        rows=con.execute("SELECT title,n,x,z,b FROM t ORDER BY id").fetchall()
        assert rows==[("x'); DROP TABLE t; -- héllø 世界",-9223372036854775808,1.25,None,b"\x00\x7f\xff"),("transaction1",None,None,None,None),("transaction2",None,None,None,None)]
