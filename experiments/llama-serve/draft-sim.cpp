// Offline score of common/ngram-adapt.h (llama.cpp fork, branch akuma-hip) on recorded turns, every task held out of its own table.
// g++ -O2 -std=c++17 -I$LLAMA/common -I$LLAMA/include -I$LLAMA/ggml/include draft-sim.cpp -o draft-sim && ./draft-sim turns.txt
// turns.txt: the number of turns, then per turn: task number, context length, output length, context tokens, output tokens.
#include "ngram-adapt.h"
#include <cstdio>
#include <fstream>
#include <string>
#include <chrono>
struct T{int task;std::vector<llama_token> c,o;};
static const double C[]={12.7,14.2,17.8,21.8};
int main(int a,char**v){ std::ifstream f(v[1]); int n; f>>n; std::vector<T> ts(n); int nt=0;
 for(auto&t:ts){int x,y;f>>t.task>>x>>y;t.c.resize(x);t.o.resize(y);for(auto&k:t.c)f>>k;for(auto&k:t.o)f>>k;nt=std::max(nt,t.task+1);}
 for(int past=0;past<2;past++)for(int mx=1;mx<=3;mx++){ double ms=0,cpu=0;long N=0,d=0,acc=0,P=0;
  auto turn=[&](common_ngram_adapt&A,const T&t,bool score){ auto h=t.c; std::vector<llama_token> dr;
    auto t0=std::chrono::steady_clock::now(); A.begin(0,h); size_t i=0; llama_token last=t.o[0]; i=1;
    if(score){ms+=C[0];N+=t.o.size();P++;}
    while(i<t.o.size()){ dr.clear(); A.draft(0,h,last,mx,dr); size_t k=0; while(k<dr.size()&&i+k<t.o.size()&&dr[k]==t.o[i+k])k++;
      if(score){ms+=C[dr.size()];d+=dr.size();acc+=k;P++;}
      h.push_back(last); size_t e=std::min(i+k+1,t.o.size()); for(size_t j=i;j+1<e;j++)h.push_back(t.o[j]); last=t.o[e-1]; i=e;}
    if(score)cpu+=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t0).count(); };
  for(int k=0;k<nt;k++){ common_ngram_adapt A(1,past); for(auto&t:ts)if(t.task!=k)turn(A,t,false); for(auto&t:ts)if(t.task==k)turn(A,t,true); if(0)break;}
  printf("%s max %d: %.1f tok/s, drafts/token %.2f, accepted %.2f, table work %.3f ms/pass\n",past?"+ past turns ":"context only",mx,N/ms*1000,(double)d/N,(double)acc/d,cpu/P);}
}
