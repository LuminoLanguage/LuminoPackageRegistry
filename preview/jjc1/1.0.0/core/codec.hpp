#pragma once
#include <algorithm>
#include <array>
#include <bitset>
#include <cstdint>
#include <limits>
#include <map>
#include <stdexcept>
#include <string>
#include <vector>
#include <utility>
namespace jjc1 {
using Bytes=std::vector<uint8_t>;
inline constexpr size_t LIMIT=10*1024*1024, CHUNK=16384, MAX_FILE=LIMIT*4+65536, MAX_FRAME=CHUNK+64;
inline void check(bool ok,const char* msg="Invalid or truncated JJC1 data"){if(!ok)throw std::runtime_error(msg);}
inline void add(Bytes& a,const Bytes& b){a.insert(a.end(),b.begin(),b.end());}
inline Bytes slice(const Bytes& b,size_t p,size_t n){check(p<=b.size()&&n<=b.size()-p);return Bytes(b.begin()+p,b.begin()+p+n);}
inline void putle(Bytes& b,uint64_t n,unsigned count){for(unsigned i=0;i<count;++i){b.push_back(uint8_t(n));n>>=8;}}
inline Bytes number(uint32_t n){check(n<0x80000000u,"JJC1 integer out of range");Bytes b;while(n>=128){b.push_back(uint8_t(n)|128);n>>=7;}b.push_back(uint8_t(n));return b;}
template<class Read> uint32_t varint(Read read){uint64_t v=0;for(unsigned shift=0;shift<35;shift+=7){auto x=read(8);v|=uint64_t(x&127)<<shift;if(x<128){check(v<0x80000000u);return uint32_t(v);}}throw std::runtime_error("Invalid JJC1 varint");}
struct Reader {
 const Bytes& data;size_t pos=0;
 uint8_t byte(unsigned=8){check(pos<data.size());return data[pos++];}
 uint32_t num(){return varint([&](unsigned w){return byte(w);});}
 Bytes take(size_t n){auto out=slice(data,pos,n);pos+=n;return out;}
 uint64_t le(unsigned n){uint64_t v=0;for(unsigned i=0;i<n;++i)v|=uint64_t(byte())<<(i*8);return v;}
 bool done()const{return pos==data.size();}
};
struct Bits{
 const Bytes& data;size_t size,pos=0;
 uint32_t read(unsigned width){check(width<=32&&pos<=size&&width<=size-pos);uint32_t v=0;for(unsigned i=0;i<width;++i,++pos){check(pos/8<data.size());v=(v<<1)|((data[pos/8]>>(7-pos%8))&1);}return v;}
};
inline uint32_t crc32(const Bytes& b){static const auto table=[](){std::array<uint32_t,256> t{};for(uint32_t i=0;i<256;++i){auto c=i;for(int j=0;j<8;++j)c=(c>>1)^((c&1)?0xedb88320u:0);t[i]=c;}return t;}();uint32_t c=~0u;for(auto x:b)c=table[(c^x)&255]^(c>>8);return ~c;}
inline constexpr uint64_t Q=1ull<<30, HALF=2*Q, THREE=3*Q;
using Counts=std::map<std::string,std::array<unsigned,2>>;
inline std::array<unsigned,2>& counts(Counts& c,const std::string& k){auto it=c.try_emplace(k,std::array<unsigned,2>{1,1});return it.first->second;}
inline void adapt(std::array<unsigned,2>& c,unsigned bit){++c[bit];if(c[0]+c[1]>=1024){c[0]=(c[0]+1)/2;c[1]=(c[1]+1)/2;}}
inline std::string key(const char* type,unsigned a,unsigned b=0){return std::string(type)+":"+std::to_string(a)+":"+std::to_string(b);}
struct Decoder{
 Bytes padded;Bits bits;uint64_t value=0,low=0,high=0xffffffffull;Counts model;
 explicit Decoder(const Bytes& data):padded(data),bits{padded,(data.size()+4)*8}{padded.resize(data.size()+4,0);value=bits.read(32);}
 unsigned choose(const std::vector<unsigned>& w){
  unsigned total=0;for(auto n:w)total+=n;check(total>0&&total<=32768&&low<=value&&value<=high);
  uint64_t span=high-low+1,target=((value-low+1)*total-1)/span;
  unsigned index=0,start=0;while(index<w.size()&&target>=start+w[index]){start+=w[index++];}
  check(index<w.size()&&w[index]>0);high=low+span*(start+w[index])/total-1;low+=span*start/total;
  while(true){uint64_t off;if(high<HALF)off=0;else if(low>=HALF)off=HALF;else if(low>=Q&&high<THREE)off=Q;else break;
   low=(low-off)*2;high=(high-off)*2+1;value=(value-off)*2+bits.read(1);}
  return index;
 }
 unsigned bit(const std::string& k){auto& c=counts(model,k);unsigned b=choose({c[0],c[1]});adapt(c,b);return b;}
 uint32_t integer(const std::string& k){unsigned w=0;while(bit(k+key("e",w))){++w;check(w<=26);}uint32_t v=1;for(unsigned i=w;i>0;--i)v=v*2+bit(k+key("m",w,i-1));return v;}
};
struct Encoder{
 uint64_t low=0,high=0xffffffffull;size_t pending=0;Bytes output;unsigned acc=0,width=0;Counts model;
 void write(unsigned bit){acc=(acc<<1)|bit;if(++width==8){output.push_back(uint8_t(acc));acc=width=0;}}
 void emit(unsigned bit){write(bit);while(pending){write(1-bit);--pending;}}
 void choose(const std::vector<unsigned>& w,unsigned index){
  unsigned total=0,start=0;for(unsigned i=0;i<w.size();++i){total+=w[i];if(i<index)start+=w[i];}check(index<w.size()&&total&&total<=32768&&w[index]);
  uint64_t span=high-low+1;high=low+span*(start+w[index])/total-1;low+=span*start/total;
  while(true){uint64_t off;if(high<HALF){emit(0);off=0;}else if(low>=HALF){emit(1);off=HALF;}else if(low>=Q&&high<THREE){++pending;off=Q;}else break;
   low=(low-off)*2;high=(high-off)*2+1;}
 }
 void bit(const std::string& k,unsigned b){auto& c=counts(model,k);choose({c[0],c[1]},b);adapt(c,b);}
 void integer(const std::string& k,uint32_t v){check(v>0);unsigned width=0;for(auto x=v;x>1;x>>=1)++width;for(unsigned i=0;i<width;++i)bit(k+key("e",i),1);bit(k+key("e",width),0);for(unsigned i=width;i>0;--i)bit(k+key("m",width,i-1),(v>>(i-1))&1);}
 Bytes finish(){++pending;emit(low>=Q);if(width)output.push_back(uint8_t(acc<<(8-width)));return output;}
};
struct PPM{
 unsigned order;std::string history;struct Context{std::map<unsigned,unsigned> counts;unsigned total=0;};std::map<std::string,Context> contexts;
 explicit PPM(unsigned order):order(order){}
 unsigned symbol(Decoder& d){
  std::bitset<256> excluded;
  for(size_t i=0;i<=history.size();++i){auto it=contexts.find(history.substr(i));if(it==contexts.end())continue;std::vector<unsigned> symbols,w;
   for(auto [s,n]:it->second.counts)if(!excluded[s]){symbols.push_back(s);w.push_back(n);}
   if(symbols.empty())continue;w.push_back(unsigned(symbols.size()));auto j=d.choose(w);if(j<symbols.size())return symbols[j];for(auto s:symbols)excluded.set(s);
  }
  std::vector<unsigned> symbols;for(unsigned s=0;s<256;++s)if(!excluded[s])symbols.push_back(s);
  return symbols[d.choose(std::vector<unsigned>(symbols.size(),1))];
 }
 void encode(Encoder& e,unsigned symbol){
  std::bitset<256> excluded;
  for(size_t i=0;i<=history.size();++i){auto it=contexts.find(history.substr(i));if(it==contexts.end())continue;std::vector<unsigned> symbols,w;
   for(auto [s,n]:it->second.counts)if(!excluded[s]){symbols.push_back(s);w.push_back(n);}
   if(symbols.empty())continue;w.push_back(unsigned(symbols.size()));auto p=std::find(symbols.begin(),symbols.end(),symbol);
   e.choose(w,unsigned(p-symbols.begin()));if(p!=symbols.end())return;for(auto s:symbols)excluded.set(s);
  }
  std::vector<unsigned> symbols;for(unsigned s=0;s<256;++s)if(!excluded[s])symbols.push_back(s);
  auto p=std::find(symbols.begin(),symbols.end(),symbol);check(p!=symbols.end());e.choose(std::vector<unsigned>(symbols.size(),1),unsigned(p-symbols.begin()));
 }
 void update(unsigned symbol){for(size_t i=0;i<=history.size();++i){auto& c=contexts[history.substr(i)];++c.counts[symbol];if(++c.total>=8192){c.total=0;for(auto& x:c.counts){x.second=(x.second+1)/2;c.total+=x.second;}}}
  if(order){history.push_back(char(symbol));if(history.size()>order)history.erase(0,history.size()-order);}
 }
};
inline bool direct_mode(unsigned m){return m==0||m==2||m==3||m==4||m==16||m==17;}
inline Bytes decode_chunk(const Bytes& data,size_t size,unsigned mode){
 check(size<=CHUNK);if(mode==0){check(data.size()==size);return data;}check(direct_mode(mode));Decoder d(data);PPM model(mode%16);std::vector<uint32_t> recent;Bytes out;out.reserve(size);unsigned previous=0;
 while(out.size()<size){unsigned match=mode>=16?d.bit(key("match",previous)):0;previous=match;
  if(!match){unsigned s=model.symbol(d);out.push_back(uint8_t(s));model.update(s);continue;}
  uint32_t len=d.integer("len")+2,dist;if(d.bit("rep")){check(!recent.empty());size_t i=0;while(i<recent.size()-1&&!d.bit(key("ri",unsigned(i))))++i;dist=recent[i];recent.erase(recent.begin()+i);}else dist=d.integer("dist");
  check(dist>0&&dist<=out.size()&&len<=size-out.size());recent.insert(recent.begin(),dist);if(recent.size()>4)recent.pop_back();
  while(len--){auto s=out[out.size()-dist];out.push_back(s);model.update(s);}
 }return out;
}
inline Bytes encode_chunk(const Bytes& data,unsigned mode){
 Encoder e;PPM model(mode%16);unsigned previous=0;std::map<uint32_t,size_t> positions;std::vector<uint32_t> recent;
 auto code=[&](size_t i){return (uint32_t(data[i])<<16)|(uint32_t(data[i+1])<<8)|data[i+2];};
 size_t i=0;while(i<data.size()){size_t len=0,dist=0;if(mode>=16&&i+3<=data.size()){auto it=positions.find(code(i));if(it!=positions.end()){dist=i-it->second;len=3;while(i+len<data.size()&&data[i+len]==data[it->second+len])++len;}}
  unsigned match=len>=3;if(mode>=16){e.bit(key("match",previous),match);previous=match;}
  if(match){e.integer("len",uint32_t(len-2));auto p=std::find(recent.begin(),recent.end(),dist);
   if(p!=recent.end()){e.bit("rep",1);size_t index=p-recent.begin();for(size_t j=0;j<index;++j)e.bit(key("ri",unsigned(j)),0);if(index<recent.size()-1)e.bit(key("ri",unsigned(index)),1);recent.erase(p);}
   else{e.bit("rep",0);e.integer("dist",uint32_t(dist));}
   recent.insert(recent.begin(),uint32_t(dist));if(recent.size()>4)recent.pop_back();
  }else{len=1;model.encode(e,data[i]);}
  for(size_t j=i;j<i+len;++j){if(mode>=16&&j+3<=data.size())positions[code(j)]=j;model.update(data[j]);}i+=len;
 }return e.finish();
}
inline Bytes frame(unsigned mode,size_t size,uint32_t crc,const Bytes& body){check(size<0x80000000u&&body.size()<0x80000000u);Bytes out{'J','J','C','1',uint8_t(mode)};add(out,number(uint32_t(size)));putle(out,crc,4);add(out,number(uint32_t(body.size())));add(out,body);return out;}
inline std::pair<unsigned,Bytes> compress_chunk(const Bytes& data,const std::string& level){
 check(level=="store"||level=="normal"||level=="max","Invalid compression level");unsigned mode=0;Bytes body=data;
 if(level!="store"){auto methods=level=="normal"?std::vector<unsigned>{17}:std::vector<unsigned>{17,2,4};for(auto m:methods){auto candidate=encode_chunk(data,m);if(candidate.size()<body.size()){mode=m;body=std::move(candidate);}}}return {mode,std::move(body)};
}
inline Bytes compress(const Bytes& data,const std::string& level="normal"){
 check(data.size()<=LIMIT,"Legacy JJC1 stream exceeds 10 MiB");
 if(data.size()<=CHUNK){auto [mode,body]=compress_chunk(data,level);return frame(mode,data.size(),crc32(data),body);}
 Bytes parts;for(size_t i=0;i<data.size();i+=CHUNK){auto block=slice(data,i,std::min(CHUNK,data.size()-i));auto [mode,payload]=compress_chunk(block,level);add(parts,number(uint32_t(block.size())));parts.push_back(uint8_t(mode));add(parts,number(uint32_t(payload.size())));add(parts,payload);}
 return parts.size()<data.size()?frame(32,data.size(),crc32(data),parts):frame(0,data.size(),crc32(data),data);
}
inline Bytes blocks(const Bytes& data,size_t size){
 Reader r{data};auto length=r.num();check(length<=LIMIT*24);auto raw=r.take((length+7u)/8u);check(r.done());if(length%8)check((raw.back()&((1u<<(8-length%8))-1))==0);
 Bits bits{raw,length};Bytes out;out.reserve(size);
 const std::array<std::string,16> signs={"?","SX=","cls","ecl","=>","<=","<=>","<!>","<x>","</x>","~~~","{","}","[","]",";"};
 while(bits.pos<length){unsigned tag=bits.read(2);check(tag==0||tag==3);auto count=varint([&](unsigned w){return bits.read(w);});check(count<=size-out.size());
  if(tag==3){for(uint32_t i=0;i<count;++i){unsigned j=bits.read(4);auto& sign=signs[j];out.insert(out.end(),sign.begin(),sign.end());if(j==2||j==3){if(!bits.read(1))out.push_back('!');out.push_back('=');}check(out.size()<=size);}}
  else{auto stop=out.size()+count;unsigned base=65;while(out.size()<stop){auto code=bits.read(5);if(code<26)out.push_back(uint8_t(base+code));else if(code==26)out.push_back(32);else if(code==27){auto l=bits.read(5);check(l<26);out.push_back(uint8_t(97+l));}else if(code==28||code==29)base=code==28?97:65;else if(code==30)out.push_back(10);else out.push_back(uint8_t(bits.read(8)));}}
  check(bits.read(2)==tag);
 }return out;
}
inline Bytes unpack(const Bytes& data,size_t limit,bool nested=false){
 Reader r{data};check(r.take(4)==Bytes({'J','J','C','1'}),"Missing JJC1 signature");auto mode=r.byte();auto size=r.num();check(size<=limit,"JJC1 output limit exceeded");auto crc=uint32_t(r.le(4));auto body=r.take(r.num());check(r.done());Bytes out;
 if(mode==0)out=std::move(body);else if(mode==32){Reader parts{body};out.reserve(size);while(out.size()<size){auto count=parts.num();check(count>=1&&count<=std::min(CHUNK,size-out.size()));auto method=parts.byte();add(out,decode_chunk(parts.take(parts.num()),count,method));}check(parts.done());}
 else if(mode==64){check(!nested&&size<=262144);out=blocks(unpack(body,size*4+1024,true),size);}
 else out=decode_chunk(body,size,mode);
 check(out.size()==size&&crc32(out)==crc,"Invalid size or CRC32");return out;
}
inline Bytes decompress(const Bytes& data){check(data.size()<=MAX_FILE);return unpack(data,LIMIT);}
}
