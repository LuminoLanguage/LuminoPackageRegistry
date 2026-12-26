#include "archive.hpp"
#include <iostream>
int main(int argc,char** argv){
 try{
  jjc1::check(argc>=3,"usage");
  std::string op=argv[1],src=argv[2],dst=argc>3?argv[3]:"",level="normal";std::vector<std::string> paths;
  if(op=="create"){jjc1::check(argc>=5);level=argv[3];dst=src;src="";for(int i=4;i<argc;++i)paths.push_back(argv[i]);}
  else if(op=="compress"&&argc>4)level=argv[4];
  auto result=jjc1::operation(op,src,dst,paths,level);
  std::cout<<result.entries.size()<<" "<<result.total<<" "<<result.packed<<" "<<result.legacy<<"\n";
  for(auto& e:result.entries)std::cout<<e.kind<<" "<<e.size<<" "<<e.name<<"\n";
  return 0;
 }catch(const std::exception& e){std::cerr<<e.what()<<"\n";return 1;}
}
