import subprocess,json,os,sys,time
BASE=os.path.expanduser('~/workspace/tribe-badge/deskmat-topdown')
P=[('coffee','10593662271734','Ideas Come After Coffee Desk Mat'),('data','10593874641142','Data Over Opinions Desk Mat'),('shipit','10593742848246','Ship It Desk Mat'),('dashboard','10593741832438','Data Dashboard Desk Mat'),('pop-art','10593740816630','Pop-Art Developer Desk Mat'),('bugs','10593774600438','Found 99 Bugs Desk Mat'),('ctrl','10593773388022','Ctrl Alt Del Feelings Desk Mat'),('wfh','10593771684086','Work From Home Beach Desk Mat'),('sql','10593805140214','SQL Cheat Sheet Desk Mat'),('vibe','10593803174134','Vibe Coder Desk Mat'),('code-city-dark','10593802354934','Code City Dark Desk Mat'),('signal-light','10593801502966','Signal Over Noise Light Desk Mat'),('neural-light','10593824243958','Neural Synthesis Light Desk Mat'),('code-city-light','10593822441718','Code City Light Desk Mat'),('works-machine','10593821458678','It Works On My Machine Desk Mat'),('correlation','10593881751798','Correlation Causation Desk Mat'),('confidently-wrong','10593880768758','Confidently Wrong Desk Mat'),('neural-dark','10593879818486','Neural Synthesis Dark Desk Mat'),('signal-dark','10593878147318','Signal Over Noise Dark Desk Mat'),('git-flow','10593876836598','Git Flow Desk Mat'),('data-pipeline','10593875525878','Data Pipeline Desk Mat')]
def run(tool,q,v=None):
 a={'query':q}
 if v:a['variables']=v
 r=subprocess.run(['/opt/hatch/bin/shopify',tool,'--arguments-json',json.dumps(a)],capture_output=True,text=True)
 d=json.loads(r.stdout); sc=d.get('structuredContent',d)
 if isinstance(sc,dict) and sc.get('errors'): print('ERRORS',json.dumps(sc['errors'])[:1000])
 return sc
def ue(sc,path):
 cur=sc
 for p in path: cur=cur.get(p,{}) if isinstance(cur,dict) else {}
 if cur: print(' userErrors',cur)
 return cur
Q='query($id:ID!){product(id:$id){id title handle status featuredMedia{id alt} media(first:20){nodes{id alt status ... on MediaImage{image{url width height}}}} variants(first:10){nodes{id title price compareAtPrice media(first:5){nodes{id alt}}}}}}'
def get(pid): return run('graphql_query',Q,{'id':pid})['data']['product']

def process(name,pid,title):
 gid=f'gid://shopify/Product/{pid}'
 p=get(gid); print(name,p['title'],p['status'],p['handle'],'media',[m['alt'] for m in p['media']['nodes']],flush=True)
 assert p['title']==title and p['status']=='ACTIVE',(p['title'],p['status'])
 marker=f'topdown-{name}-v1'
 existing=[m for m in p['media']['nodes'] if marker in ((m.get('image') or {}).get('url') or '')]
 if existing:
  new_id=existing[0]['id']; print(' reuse',new_id)
 else:
  path=os.path.join(BASE,f'topdown-{name}.jpg'); size=os.path.getsize(path)
  st=run('graphql_mutation','mutation($input:[StagedUploadInput!]!){stagedUploadsCreate(input:$input){stagedTargets{url resourceUrl parameters{name value}} userErrors{field message}}}',{'input':[{'filename':f'{marker}.jpg','mimeType':'image/jpeg','httpMethod':'POST','resource':'IMAGE','fileSize':str(size)}]})
  if ue(st,['data','stagedUploadsCreate','userErrors']): raise RuntimeError('staged')
  t=st['data']['stagedUploadsCreate']['stagedTargets'][0]
  cmd=['curl','-s','-o','/dev/null','-w','%{http_code}']
  for par in t['parameters']: cmd+=['-F',f"{par['name']}={par['value']}"]
  cmd+=['-F',f'file=@{path};type=image/jpeg',t['url']]
  code=subprocess.run(cmd,capture_output=True,text=True).stdout; print(' upload http',code)
  assert code in ('200','201','204')
  old={m['id'] for m in p['media']['nodes']}
  r=run('graphql_mutation','mutation($product:ProductUpdateInput!,$media:[CreateMediaInput!]){productUpdate(product:$product,media:$media){product{id status media(first:20){nodes{id alt ... on MediaImage{image{url}}}}} userErrors{field message}}}',
   {'product':{'id':gid},'media':[{'originalSource':t['resourceUrl'],'alt':title+' - top-down mockup','mediaContentType':'IMAGE'}]})
  if ue(r,['data','productUpdate','userErrors']): raise RuntimeError('productUpdate')
  new=[n for n in r['data']['productUpdate']['product']['media']['nodes'] if n['id'] not in old]
  for _ in range(5):
   if len(new)==1: break
   time.sleep(3); p2=get(gid); new=[n for n in p2['media']['nodes'] if n['id'] not in old]
  assert len(new)==1,new
  new_id=new[0]['id']; print(' added',new_id)
 # variant image only (price untouched)
 p=get(gid)
 variants=[{'id':v['id'],'mediaId':new_id} for v in p['variants']['nodes']]
 r=run('graphql_mutation','mutation($productId:ID!,$variants:[ProductVariantsBulkInput!]!){productVariantsBulkUpdate(productId:$productId,variants:$variants){productVariants{id price compareAtPrice media(first:5){nodes{id}}} userErrors{field message}}}',{'productId':gid,'variants':variants})
 if ue(r,['data','productVariantsBulkUpdate','userErrors']): raise RuntimeError('variants')
 # reorder topdown, hero, Front, Mockup, rest
 p=get(gid); nodes=p['media']['nodes']
 def rank(m):
  alt=m['alt'] or ''
  if m['id']==new_id: return 0
  if 'hero mockup' in alt: return 1
  if alt.startswith('Front'): return 2
  if alt.startswith('Mockup'): return 3
  return 4
 ordered=sorted(nodes,key=rank)
 moves=[{'id':m['id'],'newPosition':str(i)} for i,m in enumerate(ordered)]
 r=run('graphql_mutation','mutation($id:ID!,$moves:[MoveInput!]!){productReorderMedia(id:$id,moves:$moves){job{id} mediaUserErrors{field message}}}',{'id':gid,'moves':moves})
 if ue(r,['data','productReorderMedia','mediaUserErrors']): raise RuntimeError('reorder')
 return new_id

def verify(name,pid,new_id):
 gid=f'gid://shopify/Product/{pid}'
 for _ in range(8):
  p=get(gid); nodes=p['media']['nodes']
  if nodes and nodes[0]['id']==new_id and (p.get('featuredMedia') or {}).get('id')==new_id: break
  time.sleep(2)
 nodes=p['media']['nodes']; alts=[m['alt'] for m in nodes]
 checks={
  'ACTIVE':p['status']=='ACTIVE',
  'topdown_first':bool(nodes) and nodes[0]['id']==new_id,
  'featured_topdown':(p.get('featuredMedia') or {}).get('id')==new_id,
  'variant_topdown':all([x['id'] for x in v['media']['nodes']]==[new_id] for v in p['variants']['nodes']),
  'hero_second':len(alts)>1 and 'hero mockup' in (alts[1] or ''),
  'supplier_after':len(alts)>3 and (alts[2] or '').startswith('Front') and (alts[3] or '').startswith('Mockup'),
  'single_topdown':sum('top-down mockup' in (a or '') for a in alts)==1,
  'file_1600':bool(nodes) and f'topdown-{name}-v1' in ((nodes[0].get('image') or {}).get('url') or '') and (nodes[0].get('image') or {}).get('width')==1600 and (nodes[0].get('image') or {}).get('height')==1600,
 }
 print('VERIFY',name,p['title'],'handle',p['handle'],'media_id',new_id.split('/')[-1],'order',alts,'checks',checks,flush=True)
 return p,checks

if __name__=='__main__':
 only=sys.argv[1:]
 results={}; failures={}
 for name,pid,title in P:
  if only and name not in only: continue
  try:
   nid=process(name,pid,title); p,checks=verify(name,pid,nid)
   results[name]={'title':p['title'],'handle':p['handle'],'product_id':pid,'topdown_media_id':nid.split('/')[-1],'order':[m['alt'] for m in p['media']['nodes']],'checks':checks,'url':(p['media']['nodes'][0].get('image') or {}).get('url')}
   if not all(checks.values()): failures[name]=checks
  except Exception as e:
   failures[name]=repr(e); print('FAIL',name,repr(e),flush=True)
 print('RESULTS_JSON',json.dumps(results))
 print('FAILURES_JSON',json.dumps(failures))
 sys.exit(1 if failures else 0)
