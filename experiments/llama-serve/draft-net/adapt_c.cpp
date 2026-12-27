#include "ngram-adapt.h"
extern "C" {
common_ngram_adapt * a_new(int past){ return new common_ngram_adapt(1,past); }
void a_free(common_ngram_adapt*a){ delete a; }
// context, then all but the hypothetical tail is committed with commit()
void a_begin(common_ngram_adapt*a,const int*t,int n){ a->begin(0,std::vector<llama_token>(t,t+n)); }
void a_commit(common_ngram_adapt*a,int t){ a->push(a->seqs[0],t,true); }
int  a_predict(common_ngram_adapt*a,const int*tail,int n,float*p){ auto&s=a->seqs[0]; size_t c=s.hist.size(); s.hist.insert(s.hist.end(),tail,tail+n); auto r=a->predict(s); s.hist.resize(c); *p=r.p; return r.id; }
}
