"""compare.py TEXT SCAN: our text against the OCR of the 1933 magazine, word for word from the second paragraph on; prints what differs by more than bad letters."""
import re,difflib,sys
L=open(sys.argv[2],errors='replace').read().split('\n'); t='\n'.join(L[3814:5560]); t=re.sub(r'-\s*\n\s*','',t)
w=lambda s:re.findall(r"[a-z]+",s.lower())
a=w(open(sys.argv[1]).read()); b=w(t); f=lambda x:next(i for i in range(len(x)) if x[i:i+5]==['in','one','of','these','dens']); a,b=a[f(a):],b[f(b):]
m=difflib.SequenceMatcher(None,a,b,autojunk=False); print(len(a),len(b),'ratio',round(m.ratio(),4)); A=' '.join
for op,i1,i2,j1,j2 in m.get_opcodes():
    x,y=A(a[i1:i2]),A(b[j1:j2])
    if op!='equal' and (i2-i1>=2 or j2-j1>=3) and difflib.SequenceMatcher(None,x.replace(' ',''),y.replace(' ','')).ratio()<.7: print(op,'|',x[:200],'|',y[:200])
