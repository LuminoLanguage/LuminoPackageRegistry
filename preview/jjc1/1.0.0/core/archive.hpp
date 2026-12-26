#pragma once
#include "codec.hpp"
#include <atomic>
#include <cstdio>
#include <filesystem>
#include <functional>
#include <memory>
#include <set>
#include <system_error>
#include <cerrno>
#include <cstring>
#ifdef _WIN32
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#include <bcrypt.h>
#include <io.h>
#include <fcntl.h>
#include <sys/stat.h>
#else
#include <openssl/evp.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>
#endif
namespace jjc1 {
namespace fs=std::filesystem;
inline constexpr uint64_t DEFAULT_MAX=10ull*1024*1024*1024;
inline constexpr size_t MAX_ENTRIES=100000,MAX_PATH_BYTES=4096;
inline const Bytes ARCHIVE{'J','J','C','1',0x80,1};
using Progress=std::function<void(uint64_t,uint64_t)>;
inline std::string utf8(const fs::path& p){auto x=p.u8string();return std::string(x.begin(),x.end());}
inline fs::path filepath(const std::string& str){check(str.find('\0')==std::string::npos,"Invalid path");return fs::u8path(str);}
inline bool valid_utf8(const std::string& s){
 for(size_t i=0;i<s.size();){unsigned c=static_cast<uint8_t>(s[i++]);if(c<128)continue;unsigned n,v,min;
  if(c>=0xc2&&c<=0xdf){n=1;v=c&31;min=128;}else if(c>=0xe0&&c<=0xef){n=2;v=c&15;min=2048;}else if(c>=0xf0&&c<=0xf4){n=3;v=c&7;min=65536;}else return false;
  if(n>s.size()-i)return false;while(n--){unsigned b=static_cast<uint8_t>(s[i++]);if((b&192)!=128)return false;v=(v<<6)|(b&63);}if(v<min||v>0x10ffff||(v>=0xd800&&v<=0xdfff))return false;
 }return true;
}
inline std::string ascii_upper(std::string s){for(char& c:s)if(c>='a'&&c<='z')c=char(c-'a'+'A');return s;}
inline std::string ascii_lower(std::string s){for(char& c:s)if(c>='A'&&c<='Z')c=char(c-'A'+'a');return s;}
inline std::string portable_key(const std::string& name){
#ifdef _WIN32
 auto w=filepath(name).wstring();int n=NormalizeString(NormalizationC,w.data(),int(w.size()),nullptr,0);
 if(n<=0)throw std::runtime_error("Invalid Unicode name");
 std::wstring norm(size_t(n),L'\0');int actual=NormalizeString(NormalizationC,w.data(),int(w.size()),norm.data(),n);
 check(actual>0,"Invalid Unicode name");norm.resize(actual);
 int count=LCMapStringEx(LOCALE_NAME_INVARIANT,LCMAP_LOWERCASE,norm.data(),int(norm.size()),nullptr,0,nullptr,nullptr,0);
 check(count>0,"Cannot normalize Unicode name");std::wstring fold(size_t(count),L'\0');
 check(LCMapStringEx(LOCALE_NAME_INVARIANT,LCMAP_LOWERCASE,norm.data(),int(norm.size()),fold.data(),count,nullptr,nullptr,0)>0,"Cannot normalize Unicode name");
 return utf8(fs::path(fold));
#else
 return ascii_lower(name);
#endif
}
inline std::vector<std::string> safe_parts(const std::string& name){
 check(!name.empty()&&name.size()<=MAX_PATH_BYTES&&valid_utf8(name),"Invalid archive path");
 std::vector<std::string> parts;size_t p=0;while(true){
  size_t q=name.find('/',p);auto part=name.substr(p,q==std::string::npos?std::string::npos:q-p);
  check(!part.empty()&&part.size()<=255&&part!="."&&part!=".."&&part.back()!='.'&&part.back()!=' ',"Unsafe archive path");
  for(unsigned char c:part)check(c>=32&&std::string("<>:\"\\|?*").find(char(c))==std::string::npos,"Unsafe archive path");
  std::string stem=ascii_upper(part.substr(0,part.find('.')));while(!stem.empty()&&stem.back()==' ')stem.pop_back();
  bool device=stem=="CON"||stem=="PRN"||stem=="AUX"||stem=="NUL"||stem=="CONIN$"||stem=="CONOUT$";
  if(stem.rfind("COM",0)==0||stem.rfind("LPT",0)==0){auto tail=stem.substr(3);if((tail.size()==1&&tail[0]>='1'&&tail[0]<='9')||tail=="¹"||tail=="²"||tail=="³")device=true;}
  check(!device,"Reserved Windows device path");parts.push_back(part);check(parts.size()<=128,"Archive path too deep");
  if(q==std::string::npos)break;p=q+1;
 }return parts;
}
struct Names{
 std::map<std::string,std::pair<std::string,unsigned>> entries;
 std::vector<std::string> add(const std::string& name,unsigned kind){auto parts=safe_parts(name);auto key=portable_key(name);
  check(entries.size()<MAX_ENTRIES,"Too many archive entries");check(!entries.count(key),"Duplicate archive path");
  if(parts.size()>1){auto parent=name.substr(0,name.rfind('/'));auto it=entries.find(portable_key(parent));check(it!=entries.end()&&it->second==std::make_pair(parent,1u),"Parent directory missing or invalid");}
  entries.emplace(std::move(key),std::make_pair(name,kind));return parts;
 }
};
inline bool reparse(const fs::path& p){
#ifdef _WIN32
 auto attr=GetFileAttributesW(p.c_str());return attr!=INVALID_FILE_ATTRIBUTES&&(attr&FILE_ATTRIBUTE_REPARSE_POINT);
#else
 std::error_code ec;return fs::is_symlink(fs::symlink_status(p,ec));
#endif
}
inline bool exists_any(const fs::path& p){std::error_code ec;auto s=fs::symlink_status(p,ec);return fs::exists(s)||fs::is_symlink(s)||reparse(p);}
inline void ensure_dir(const fs::path& p){check(!reparse(p)&&fs::is_directory(fs::symlink_status(p)),"Unsafe destination folder");}
inline fs::path abs_path(const fs::path& p){auto a=fs::absolute(p).lexically_normal();while(a!=a.root_path()&&!a.has_filename())a=a.parent_path();return a;}
inline std::string pathkey(const fs::path& p){auto v=utf8(fs::weakly_canonical(p));
#ifdef _WIN32
 return portable_key(v);
#else
 return v;
#endif
}
inline bool is_child(const fs::path& p,const fs::path& parent){auto k=pathkey(p),root=pathkey(parent);if(k==root)return true;if(root.empty()||root.back()!=fs::path::preferred_separator)root+=fs::path::preferred_separator;return k.rfind(root,0)==0;}
class File {
 FILE* f=nullptr;
public:
 File(const fs::path& path,bool write){
#ifdef _WIN32
  DWORD access=write?GENERIC_WRITE:GENERIC_READ,share=write?0:FILE_SHARE_READ;
  HANDLE h=CreateFileW(path.c_str(),access,share,nullptr,write?CREATE_NEW:OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL|FILE_FLAG_OPEN_REPARSE_POINT,nullptr);
  if(h==INVALID_HANDLE_VALUE)throw std::runtime_error(write?"Output exists or cannot be created":"Cannot open source file");
  BY_HANDLE_FILE_INFORMATION info{};if(!GetFileInformationByHandle(h,&info)||(info.dwFileAttributes&(FILE_ATTRIBUTE_REPARSE_POINT|FILE_ATTRIBUTE_DIRECTORY))||GetFileType(h)!=FILE_TYPE_DISK){CloseHandle(h);throw std::runtime_error("Links and non-regular files are refused");}
  int fd=_open_osfhandle(reinterpret_cast<intptr_t>(h),_O_BINARY|(write?_O_WRONLY:_O_RDONLY));if(fd<0){CloseHandle(h);if(write){std::error_code ec;fs::remove(path,ec);}throw std::runtime_error("Cannot create file descriptor");}
  f=_fdopen(fd,write?"wb":"rb");if(!f){_close(fd);if(write){std::error_code ec;fs::remove(path,ec);}}
#else
  int flags=write?(O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW):(O_RDONLY|O_NOFOLLOW|O_NONBLOCK);
  int fd=::open(path.c_str(),flags,0600);if(fd<0)throw std::runtime_error(write?"Output exists or cannot be created":"Cannot open source file");
  struct stat st{};if(fstat(fd,&st)!=0||!S_ISREG(st.st_mode)){::close(fd);throw std::runtime_error("Links and non-regular files are refused");}
  f=fdopen(fd,write?"wb":"rb");if(!f){::close(fd);if(write){std::error_code ec;fs::remove(path,ec);}}
#endif
  check(f!=nullptr,"Cannot open file stream");
 }
 ~File(){if(f)fclose(f);}
 File(const File&)=delete;File& operator=(const File&)=delete;
 uint64_t size(){
#ifdef _WIN32
  struct _stat64 st{};check(_fstat64(_fileno(f),&st)==0&&st.st_size>=0,"Cannot obtain file size");
#else
  struct stat st{};check(fstat(fileno(f),&st)==0&&st.st_size>=0,"Cannot obtain file size");
#endif
  return uint64_t(st.st_size);
 }
 Bytes read(size_t n){Bytes b(n);size_t got=n?fread(b.data(),1,n,f):0;check(!ferror(f),"File read error");b.resize(got);return b;}
 Bytes exact(size_t n){auto b=read(n);check(b.size()==n,"Archive or source truncated");return b;}
 void write(const Bytes& b){check(b.empty()||fwrite(b.data(),1,b.size(),f)==b.size(),"File write error");}
 void finish(){check(fflush(f)==0,"File flush failed");auto x=f;f=nullptr;check(fclose(x)==0,"File close failed");}
};
class SHA256 {
#ifdef _WIN32
 BCRYPT_ALG_HANDLE alg=nullptr;BCRYPT_HASH_HANDLE hash=nullptr;Bytes object;
 static void ok(NTSTATUS x){check(x>=0,"SHA-256 failure");}
 void clear(){if(hash)BCryptDestroyHash(hash);if(alg)BCryptCloseAlgorithmProvider(alg,0);}
#else
 EVP_MD_CTX* ctx=nullptr;
#endif
public:
 SHA256(){
#ifdef _WIN32
  try{ok(BCryptOpenAlgorithmProvider(&alg,BCRYPT_SHA256_ALGORITHM,nullptr,0));DWORD n=0,v=0;ok(BCryptGetProperty(alg,BCRYPT_OBJECT_LENGTH,reinterpret_cast<PUCHAR>(&n),sizeof(n),&v,0));object.resize(n);ok(BCryptCreateHash(alg,&hash,object.data(),n,nullptr,0,0));}catch(...){clear();throw;}
#else
  ctx=EVP_MD_CTX_new();check(ctx!=nullptr,"SHA-256 failure");if(EVP_DigestInit_ex(ctx,EVP_sha256(),nullptr)!=1){EVP_MD_CTX_free(ctx);ctx=nullptr;throw std::runtime_error("SHA-256 failure");}
#endif
 }
 ~SHA256(){
#ifdef _WIN32
  clear();
#else
  if(ctx)EVP_MD_CTX_free(ctx);
#endif
 }
 SHA256(const SHA256&)=delete; SHA256& operator=(const SHA256&)=delete;
 void update(const Bytes& b){if(b.empty())return;
#ifdef _WIN32
  check(b.size()<=std::numeric_limits<ULONG>::max());ok(BCryptHashData(hash,const_cast<PUCHAR>(b.data()),ULONG(b.size()),0));
#else
  check(EVP_DigestUpdate(ctx,b.data(),b.size())==1,"SHA-256 failure");
#endif
 }
 Bytes finish(){Bytes b(32);
#ifdef _WIN32
  ok(BCryptFinishHash(hash,b.data(),ULONG(b.size()),0));
#else
  unsigned n=0;check(EVP_DigestFinal_ex(ctx,b.data(),&n)==1&&n==32,"SHA-256 failure");
#endif
  return b;}
};
struct Entry{unsigned kind;std::string name;uint64_t size=0;fs::path source;};
struct Result{std::vector<Entry> entries;uint64_t total=0,packed=0;bool legacy=false;};
inline void safe_add(uint64_t& total,uint64_t n,uint64_t limit=std::numeric_limits<uint64_t>::max()){check(n<=limit-total,"Output size limit exceeded");total+=n;}
inline std::vector<Entry> collect(const std::vector<fs::path>& sources,const fs::path& target){
 check(!sources.empty(),"No sources selected");Names names;std::vector<Entry> entries;auto out=abs_path(target);
 std::function<void(fs::path,std::string)> walk=[&](fs::path p,std::string name){
  check(!reparse(p),"Symbolic links and reparse points are refused");auto info=fs::symlink_status(p);
  check(pathkey(p)!=pathkey(out),"Output archive cannot contain itself");
  if(fs::is_directory(info)){check(!is_child(out,p),"Put archive outside the source directories");names.add(name,1);entries.push_back({1,name,0,p});std::vector<fs::path> children;for(auto& it:fs::directory_iterator(p))children.push_back(it.path());std::sort(children.begin(),children.end(),[](auto& a,auto& b){return utf8(a.filename())<utf8(b.filename());});for(auto& ch:children)walk(ch,name+"/"+utf8(ch.filename()));}
  else if(fs::is_regular_file(info)){names.add(name,2);entries.push_back({2,name,fs::file_size(p),p});}
  else throw std::runtime_error("Unsupported source file type");
 };
 for(auto& input:sources){auto p=abs_path(input);check(!p.filename().empty(),"Cannot archive a filesystem root");walk(p,utf8(p.filename()));}
 return entries;
}
inline Result create_archive(const fs::path& output,const std::vector<fs::path>& sources,const std::string& level="normal",Progress progress={}){
 auto out=abs_path(output);check(!exists_any(out),"Output already exists");auto entries=collect(sources,out);uint64_t work=0,done=0;for(auto& e:entries){safe_add(work,e.size);safe_add(work,1);}bool created=false;Result result;
 try{
  File file(out,true);created=true;SHA256 sha;
  auto write=[&](const Bytes& b){file.write(b);sha.update(b);};
  write(ARCHIVE);
  for(auto& entry:entries){auto& name=entry.name;Bytes header{uint8_t(entry.kind)};putle(header,name.size(),4);header.insert(header.end(),name.begin(),name.end());write(header);
   if(entry.kind==2){File source(entry.source,false);uint64_t size=source.size();check(size==entry.size,"Source file changed size");Bytes rawsize;putle(rawsize,size,8);write(rawsize);uint64_t remaining=size;
    while(remaining){auto raw=source.exact(size_t(std::min<uint64_t>(CHUNK,remaining)));auto packed=compress(raw,level);check(packed.size()<=MAX_FRAME);Bytes len;putle(len,packed.size(),4);write(len);write(packed);remaining-=raw.size();safe_add(done,raw.size());if(progress)progress(done,work);}
    check(source.read(1).empty(),"Source file grew during compression");safe_add(result.total,size);}
   ++done;if(progress)progress(done,work);result.entries.push_back({entry.kind,entry.name,entry.size,{}});
  }write(Bytes{0});file.write(sha.finish());file.finish();result.packed=fs::file_size(out);
 }catch(...){if(created){std::error_code ec;fs::remove(out,ec);}throw;}return result;
}
inline Result scan_archive(const fs::path& input,const fs::path* target,bool verify,uint64_t max_bytes=DEFAULT_MAX,Progress progress={}){
 Names names;Result r;File source(input,false);r.packed=source.size();SHA256 sha;uint64_t done=0;
 auto read=[&](size_t n,bool hashed=true){auto b=source.exact(n);if(hashed)sha.update(b);safe_add(done,n);if(progress)progress(done,r.packed);return b;};
 auto le=[&](unsigned n){auto b=read(n);Reader r{b};return r.le(n);};
 check(read(ARCHIVE.size())==ARCHIVE,"Not a JJC1 v1 archive");
 while(true){
  unsigned kind=read(1)[0];if(!kind)break;check(kind==1||kind==2,"Unknown archive entry");uint64_t n=le(4);check(n>=1&&n<=MAX_PATH_BYTES,"Invalid archive path length");
  auto b=read(size_t(n));std::string name(b.begin(),b.end());auto parts=names.add(name,kind);fs::path dest;
  if(target){dest=*target;for(size_t z=0;z<parts.size();++z){ensure_dir(dest);dest/=filepath(parts[z]);}check(!exists_any(dest),"Extraction would overwrite an existing path");}
  if(kind==1){if(target)check(fs::create_directory(dest),"Cannot create extracted directory");r.entries.push_back({kind,name,0,{}});continue;}
  uint64_t size=le(8);safe_add(r.total,size,max_bytes);r.entries.push_back({kind,name,size,{}});
  std::unique_ptr<File> output;if(target)output=std::make_unique<File>(dest,true);uint64_t remaining=size;
  while(remaining){auto count=le(4);check(count>=1&&count<=MAX_FRAME,"Invalid compressed block length");auto packed=read(size_t(count));auto expected=size_t(std::min<uint64_t>(CHUNK,remaining));
   if(verify||output){check(packed.size()>=5&&packed[0]=='J'&&packed[1]=='J'&&packed[2]=='C'&&packed[3]=='1'&&direct_mode(packed[4]),"Invalid archive block mode");auto raw=unpack(packed,expected);check(raw.size()==expected,"Incorrect decompressed block size");if(output)output->write(raw);}
   remaining-=expected;
  }if(output)output->finish();
 }
 auto expected=read(32,false);check(expected==sha.finish()&&source.read(1).empty(),"Invalid SHA-256 or trailing archive data");return r;
}
inline Result extract_archive(const fs::path& source,const fs::path& path,uint64_t max_bytes=DEFAULT_MAX,Progress progress={}){
 auto dest=abs_path(path);check(!exists_any(dest),"Extraction destination already exists");
 ensure_dir(dest.parent_path());check(fs::create_directory(dest),"Cannot reserve extraction directory");
 try{return scan_archive(source,&dest,true,max_bytes,progress);}catch(...){std::error_code ec;fs::remove_all(dest,ec);throw;}
}
inline bool is_archive(const fs::path& p){File f(p,false);auto b=f.read(5);return b==Bytes({'J','J','C','1',0x80});}
inline Bytes read_legacy(const fs::path& p){File f(p,false);check(f.size()<=MAX_FILE,"Legacy stream exceeds limit");return decompress(f.read(MAX_FILE+1));}
inline Result legacy_compress(const fs::path& path,const fs::path& output,const std::string& level){File source(path,false);check(source.size()<=LIMIT,"Legacy stream exceeds 10 MiB");auto raw=source.read(LIMIT+1);auto packed=compress(raw,level);bool created=false;try{File out(output,true);created=true;out.write(packed);out.finish();}catch(...){if(created){std::error_code ec;fs::remove(output,ec);}throw;}Result result;result.legacy=true;result.total=raw.size();result.packed=packed.size();result.entries.push_back({2,"(original name unavailable)",raw.size(),{}});return result;}
inline Result legacy_scan(const fs::path& path,const fs::path* output=nullptr,uint64_t limit=DEFAULT_MAX){auto raw=read_legacy(path);check(raw.size()<=limit,"Output size limit exceeded");if(output){bool created=false;try{File out(*output,true);created=true;out.write(raw);out.finish();}catch(...){if(created){std::error_code ec;fs::remove(*output,ec);}throw;}}Result r;r.legacy=true;r.total=raw.size();r.packed=fs::file_size(path);r.entries.push_back({2,"(original name unavailable)",raw.size(),{}});return r;}
inline Result operation(const std::string& op,const std::string& source,const std::string& dest,const std::vector<std::string>& paths,const std::string& level,Progress progress={},uint64_t limit=DEFAULT_MAX){
 auto in=filepath(source),out=filepath(dest);
 if(op=="create"){std::vector<fs::path> p;for(auto& s:paths)p.push_back(filepath(s));return create_archive(out,p,level,progress);}
 if(op=="compress")return legacy_compress(in,out,level);
 if(op=="decompress")return legacy_scan(in,&out,limit);
 if(op=="list"||op=="test"){if(is_archive(in))return scan_archive(in,nullptr,op=="test",limit,progress);return legacy_scan(in,nullptr,limit);}
 if(op=="extract"){if(is_archive(in))return extract_archive(in,out,limit,progress);return legacy_scan(in,&out,limit);}
 throw std::runtime_error("Unknown JJC1 operation");
}
}
