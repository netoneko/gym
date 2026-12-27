#include "tool-response-ngram.h"
#include <fstream>
#include <array>
#include <map>
struct T{int k;std::vector<llama_token> c,o;};
static std::vector<T> rd(std::ifstream&f){int n;f>>n;std::vector<T> v(n);for(auto&t:v){int x,y;f>>t.k>>x>>y;t.c.resize(x);t.o.resize(y);for(auto&q:t.c)f>>q;for(auto&q:t.o)f>>q;}return v;}
static const double C[]={12.7,14.2,17.8,21.8};
// start of the last message and whether it is a tool response
static size_t lastmsg(const std::vector<int>&c,bool&tool){ int seen=0; for(size_t i=c.size();i-->0;) if(c[i]==124899 && ++seen==2){ tool=i+1<c.size()&&c[i+1]==46765; return i; } tool=false; return 0; }
int main(){ std::ifstream f("exp.txt"); auto tr=rd(f), te=rd(f);
 auto go=[&](const char*name,float wr,float wo,int cl,bool detail){ W_REC=wr;W_OPEN=wo;OPEN_CLS=cl; double ms=0;long N=0,d=0,acc=0; std::map<std::string,std::array<long,2>> H;
  for(int k=0;k<2;k++){ common_ngram_adapt A(1,true); auto&s=A.seqs[0];
   auto start=[&](const T&t){ std::fill(A.rec.begin(),A.rec.end(),common_ngram_adapt::entry{}); bool tool; size_t b=lastmsg(t.c,tool); std::vector<int> head(t.c.begin(),t.c.begin()+b); A.log_path.clear();
     float w=W_REC; W_REC=0; A.begin(0,head); W_REC=w; for(size_t i=b;i<t.c.size();i++) A.push(s,t.c[i],false); s.n_prompt=s.hist.size(); A.t0=s.hist.size();
     size_t len=t.c.size()-b; uint64_t c=1; if(OPEN_CLS>=1)c=c*2+tool; if(OPEN_CLS>=2&&tool){ c=c*8+(len<14?0:len<20?1:len<60?2:len<200?3:4); uint64_t h=0; for(size_t i=t.c.size()-std::min<size_t>(14,len);i<t.c.size();i++)h=h*31+t.c[i]; if(len<14)c=c*1000003+h; else {/* exit status digits */ c=c*31+t.c[t.c.size()-std::min<size_t>(7,len)];} } A.cls=c*0x9E3779B97F4A7C15ull; return tool; };
   for(auto&t:tr) if(t.k!=k && t.o.size()){ start(t); for(int x:t.o) A.push(s,x,true); }
   for(auto&t:te) if(t.k==k){ bool tool=start(t); auto&o=t.o; const char*reg="think"; std::vector<llama_token> dr; size_t i=0; bool nof=true; N+=o.size();
     while(i<o.size()){ dr.clear(); size_t hs=s.hist.size(); if(!nof){ float sv=1,g=0,b=0; int tk=0; for(int q=0;q<3;q++){auto r=A.predict(s);if(r.id<0)break;sv*=r.p;g+=sv;s.hist.push_back(r.id);dr.push_back(r.id);float v=g-A.EXTRA[q];if(v>b){b=v;tk=q+1;}} s.hist.resize(hs);dr.resize(tk);} nof=false;
       size_t n=0; while(n<dr.size()&&i+n<o.size()&&dr[n]==o[i+n])n++; ms+=C[dr.size()];d+=dr.size();acc+=n; size_t e=std::min(i+n+1,o.size());
       for(;i<e;i++){ if(detail){ auto r=A.predict(s); std::string p=i<4?"0-3":i<16?"4-15":i<64?"16-63":"64+"; std::string kd=tool?"after tool ":"after user "; for(auto key:{kd+p,std::string("region ")+reg}){H[key][0]+=r.id==o[i];H[key][1]++;} if(o[i]==124902)reg="answer"; if(o[i]==124905)reg="tool call"; if(o[i]==124906)reg="answer"; } A.push(s,o[i],true); } } } }
  printf("%-34s %.1f tok/s, drafts/token %.2f, accepted %.2f\n",name,N/ms*1000,double(d)/N,double(acc)/d); for(auto&[a,b]:H)printf("      %-18s %5ld tokens, top guess right %.0f %%\n",a.c_str(),b[1],100.*b[0]/b[1]); fflush(stdout); };
 go("base",0,0,0,true);
 for(float w:{.5f,1.f,2.f,4.f}){char b[64];sprintf(b,"latest message x%.1f",w);go(b,w,0,0,false);}
 for(int c:{1,2})for(float w:{8.f,64.f,1024.f}){char b[64];sprintf(b,"opening class %d x%.0f",c,w);go(b,0,w,c,false);}
}
