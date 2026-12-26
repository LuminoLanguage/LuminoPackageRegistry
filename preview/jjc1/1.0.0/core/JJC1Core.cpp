#include "native_module.hpp"
#include "archive.hpp"
#include <mutex>
#include <thread>
namespace jjc1binding {
using jjc1::Result;
void arity(const A& a,size_t lo,size_t hi){if(a.size()<lo||a.size()>hi)throw Error("JJC1: incorrect number of arguments");}
jjc1::Bytes octets(const V& v){if(v->type_id!=LVSId::Bytes&&v->type_id!=LVSId::List&&v->type_id!=LVSId::Tuple)throw Error("JJC1: expected bytes or integer sequence");if(clvs_collection_size(v)>jjc1::MAX_FILE)throw Error("JJC1: input exceeds size limit");auto values=clvs_sequence(v);jjc1::Bytes b; b.reserve(values.size());for(auto& x:values){auto n=asint(x);if(n<0||n>255)throw Error("JJC1: byte outside 0..255");b.push_back(n.convert_to<unsigned char>());}return b;}
V boxed_bytes(const jjc1::Bytes& b){A arrs;arrs.reserve(b.size());for(auto x:b)arrs.push_back(integer_small(x));return arr(std::move(arrs),"bytes");}
V boxed(const Result& r){auto d=val("dct");A rows;rows.reserve(r.entries.size());for(auto& e:r.entries)rows.push_back(arr({integer(e.kind),text(e.name),integer(e.size)}));dictput(d,text("entries"),arr(std::move(rows)));dictput(d,text("total"),integer(r.total));dictput(d,text("packed"),integer(r.packed));dictput(d,text("legacy"),make_lumino_bool(r.legacy));return d;}
struct Request{string operation,source,dest,level;vector<string> paths;uint64_t limit=jjc1::DEFAULT_MAX;};
Request request(const A& a){arity(a,5,6);Request r{stringval(a[0]),stringval(a[1]),stringval(a[2]),stringval(a[4]),{}};if(a[3]->type_id!=LVSId::List&&a[3]->type_id!=LVSId::Tuple)throw Error("JJC1: sources must be a list");for(auto& x:clvs_sequence(a[3]))r.paths.push_back(stringval(x));if(a.size()==6){auto n=asint(a[5]);if(n<0||n>jjc1::DEFAULT_MAX)throw Error("JJC1: output limit must be between 0 and 10 GiB");r.limit=n.convert_to<uint64_t>();}return r;}
Result execute(const Request& r,jjc1::Progress p={}){return jjc1::operation(r.operation,r.source,r.dest,r.paths,r.level,std::move(p),r.limit);}
struct Job{
 std::mutex lock;std::thread worker;string state="idle",message;uint64_t done=0,total=0;Result result;
 ~Job(){if(worker.joinable())worker.join();}
 void start(Request r){
  {std::lock_guard<std::mutex> g(lock);if(state!="idle")throw Error("JJC1: a job is still pending");state="running";message.clear();done=total=0;result=Result{};}
  try{worker=std::thread([this,r=std::move(r)](){
   try{auto res=execute(r,[this](uint64_t d,uint64_t t){std::lock_guard<std::mutex> g(lock);done=d;total=t;});
    std::lock_guard<std::mutex> g(lock);result=std::move(res);done=total=std::max<uint64_t>(1,total);state="success";
   }catch(const std::exception& e){std::lock_guard<std::mutex> g(lock);message=e.what();state="error";}
    catch(...){std::lock_guard<std::mutex> g(lock);message="Unknown archive error";state="error";}
  });}catch(...){std::lock_guard<std::mutex> g(lock);state="idle";throw;}
 }
 V poll(){string s,m;uint64_t d,t;{std::lock_guard<std::mutex> g(lock);s=state;m=message;d=done;t=total;}auto out=val("dct");dictput(out,text("state"),text(s));dictput(out,text("message"),text(m));dictput(out,text("done"),integer(d));dictput(out,text("total"),integer(t));return out;}
 V take(){
  {std::lock_guard<std::mutex> g(lock);if(state=="idle"||state=="running")throw Error("JJC1: result is not ready");}
  if(worker.joinable())worker.join();Result res;string error;{std::lock_guard<std::mutex> g(lock);if(state=="error")error=message;res=std::move(result);state="idle";message.clear();done=total=0;}
  if(!error.empty())throw Error("JJC1: "+error);return boxed(res);
 }
};
}
LUMINO_EXPORT const char* lumino_native_abi(){return native_abi();}
LUMINO_EXPORT const char* lumino_native_name(){return "JJC1Core";}
LUMINO_EXPORT NativeModule* lumino_native_open(const NativeHost*){
 using namespace jjc1binding;auto out=make_unique<NativeModule>();auto job=make_shared<Job>();out->lifetime=job;
 out->functions["compress"]=native([](A a){arity(a,1,2);try{return boxed_bytes(jjc1::compress(octets(a[0]),a.size()==2?stringval(a[1]):"normal"));}catch(const std::exception& e){throw Error("JJC1: "+string(e.what()));}});
 out->functions["decompress"]=native([](A a){arity(a,1,1);try{return boxed_bytes(jjc1::decompress(octets(a[0])));}catch(const std::exception& e){throw Error("JJC1: "+string(e.what()));}});
 out->functions["sync"]=native([](A a){try{return boxed(execute(request(a)));}catch(const std::exception& e){throw Error("JJC1: "+string(e.what()));}});
 out->functions["start"]=native([job](A a){job->start(request(a));return val();});
 out->functions["poll"]=native([job](A a){arity(a,0,0);return job->poll();});
 out->functions["take"]=native([job](A a){arity(a,0,0);return job->take();});
 out->functions["isArchive"]=native([](A a){arity(a,1,1);try{return make_lumino_bool(jjc1::is_archive(jjc1::filepath(stringval(a[0]))));}catch(const std::exception& e){throw Error("JJC1: "+string(e.what()));}});
 return out.release();
}
LUMINO_EXPORT void lumino_native_close(NativeModule* module){delete module;}
