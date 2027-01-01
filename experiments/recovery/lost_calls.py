import json,sys,glob,os,collections
for d in sys.argv[1:]:
  if not os.path.exists(d+'/receipts/receipts.jsonl'): continue
  bl=lambda h: open(f'{d}/receipts/blobs/{h}').read()
  n=ans=hit=0; L=[]
  for l in open(d+'/receipts/receipts.jsonl'):
    r=json.loads(l)
    if r['kind']!='turn': continue
    n+=1
    if r['end']=='answered':
      ans+=1; w=bl(r['written_blob'])
      if '<tool_call>' in w: hit+=1; L.append((r['n'],r['seed'],r['hash'][:12],''.join(map(str,r['passed'])),'</think>' in w, w.rstrip().endswith('</tool_call><|im_end|>')))
  print(d,'turns',n,'answered',ans,'answer holds a tool call',hit); [print('   ',x) for x in L]
