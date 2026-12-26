"""Portable integration test for an installed concurrent 1.0.0."""
import os
import pathlib
import subprocess
import sys
import tempfile

runtime = pathlib.Path(sys.argv[1]).resolve()
source = r'''
addm //Console,concurrent,multitasks,time//
#[Console,concurrent,multitasks,time]#.init()
function square(x:(int);return:(int)):{return x*x}
function maybe_fail(x:(int);return:(int)):{
    if(x==2):{raise("map failure")}
    return x*x
}
function slow(x:(int);return:(int)):{time.sleep(5) return x}
function echo(ch:(int),answer:(int);return:(int)):{
    var received:(tuple)=multitasks.receive(ch,2)
    assert(received[0])
    assert(multitasks.send(answer,received[1],2))
    multitasks.close(answer)
    return 7
}
assert(concurrent.poolLimit()==2 AND concurrent.poolSize()==0)
assert(concurrent.map(square,[],2)==[])
assert(concurrent.map("square",[3,2,1,4],2)==[9,4,1,16])
var a:(int)=concurrent.submit(square,(6,))
var b:(int)=concurrent.submit(square,(7,))
assert(concurrent.gather([b,a])==[49,36])
assert(concurrent.status(a)=="DONE" AND concurrent.done(b))
assert(concurrent.result(a)==36 AND concurrent.getError(a)=="")
concurrent.release(a)
concurrent.release(b)

^ Failed map must cancel and free only its own task IDs. ^
var elsewhere:(int)=concurrent.submit(slow,(5,))
var caught:(bool)=FALSE
try:{concurrent.map(maybe_fail,[1,2,3],3)}except():{caught=TRUE}
assert(caught)
assert(concurrent.status(elsewhere)=="RUNNING")
assert(concurrent.cancel(elsewhere))
concurrent.join(elsewhere)
assert(concurrent.status(elsewhere)=="CANCELLED")
concurrent.release(elsewhere)
caught=FALSE
try:{concurrent.map(slow,[1,2],2,0.05)}except():{caught=TRUE}
assert(caught)
caught=FALSE
try:{concurrent.map(square,[1],0)}except():{caught=TRUE}
assert(caught)
list items:(int)=[]
for(var i:(int)=0,i<1030,i++):{items.append(i)}
var mapped:(lst)=concurrent.map(square,items,16)
assert(mapped.len()==1030 AND mapped[1029]==1029*1029)
assert(multitasks.active().len()==0 AND concurrent.poolSize()<=2)

^ Bounded queue, FIFO, snapshot semantics, VOID, timeout and close/drain. ^
var ch:(int)=concurrent.channel(2)
var packet:(lst)=[1,2]
assert(concurrent.send(ch,packet))
packet.append(3)
assert(concurrent.send(ch,VOID))
assert(concurrent.channelSize(ch)==2)
assert(NOT concurrent.send(ch,"full"))
assert(NOT concurrent.send(ch,"full",0.01))
var received:(tuple)=concurrent.receive(ch)
assert(received[0] AND received[1]==[1,2])
received=concurrent.receive(ch)
assert(received[0] AND received[1]==VOID)
assert(NOT concurrent.receive(ch,0.01)[0])
assert(concurrent.close(ch) AND concurrent.channelClosed(ch))
assert(NOT concurrent.close(ch) AND NOT concurrent.send(ch,1))
concurrent.releaseChannel(ch)
caught=FALSE
try:{concurrent.receive(ch)}except():{caught=TRUE}
assert(caught)

^ The worker uses supported native multitasks; external wrappers are main-only. ^
var inbound:(int)=concurrent.channel()
var outbound:(int)=concurrent.channel()
var work:(int)=concurrent.submit(echo,(inbound,outbound),5)
assert(concurrent.send(inbound,[10,20],2))
concurrent.close(inbound)
received=concurrent.receive(outbound,2)
assert(received[0] AND received[1]==[10,20])
concurrent.join(work)
assert(concurrent.result(work)==7)
concurrent.release(work)
assert(concurrent.channelClosed(outbound))
concurrent.releaseChannel(inbound)
concurrent.releaseChannel(outbound)
Console.println("CONCURRENT_OK")
'''
with tempfile.TemporaryDirectory() as temp:
    path = pathlib.Path(temp) / "concurrent-test.lmno"
    path.write_text(source, encoding="utf-8")
    for mode, local in (("0", "0"), ("1", "0"), ("1", "1")):
        env = dict(os.environ, LUMINO_LEGACY="0", LUMINO_VM=mode,
                   LUMINO_LVM_LOCAL=local, LUMINO_MULTITASKS_POOL_SIZE="2")
        p = subprocess.run([runtime, path], cwd=temp, env=env, encoding="utf-8",
                           capture_output=True, timeout=60)
        assert p.returncode == 0 and "CONCURRENT_OK" in p.stdout, (mode, local, p.stdout, p.stderr)
    print("CONCURRENT_OK: ordered map/gather, bounded owned tasks and cleanup, deadlines, 1030 mapped jobs, FIFO/copy/VOID/channel lifecycle and worker exchange; 3 execution modes")
