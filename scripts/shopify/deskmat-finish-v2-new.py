import subprocess,json,os,time,sys
def run(tool,q,v=None):
 a={'query':q}
 if v:a['variables']=v
 r=subprocess.run(['/opt/hatch/bin/shopify',tool,'--arguments-json',json.dumps(a)],capture_output=True,text=True)
 d=json.loads(r.stdout); sc=d.get('structuredContent',d)
 if isinstance(sc,dict) and sc.get('errors'): print('ERRORS',sc['errors'])
 return sc
def ue(sc,path):
 cur=sc
 for p in path: cur=cur.get(p,{}) if isinstance(cur,dict) else {}
 if cur: print(' userErrors',cur)
 return cur
COL='gid://shopify/Collection/508489302262'
# name, new_id, old_id, title
P=[
('coffee','10593662271734','10592169558262','Ideas Come After Coffee Desk Mat'),
('data','10593874641142','10592217727222','Data Over Opinions Desk Mat'),
('shipit','10593742848246','10592225984758','Ship It Desk Mat'),
('dashboard','10593741832438','10592235946230','Data Dashboard Desk Mat'),
('pop-art','10593740816630','10592253214966','Pop-Art Developer Desk Mat'),
('bugs','10593774600438','10592583090422','Found 99 Bugs Desk Mat'),
('ctrl','10593773388022','10592594493686','Ctrl Alt Del Feelings Desk Mat'),
('wfh','10593771684086','10592602292470','Work From Home Beach Desk Mat'),
('sql','10593805140214','10592683393270','SQL Cheat Sheet Desk Mat'),
('vibe','10593803174134','10592684769526','Vibe Coder Desk Mat'),
('code-city-dark','10593802354934','10593131561206','Code City Dark Desk Mat'),
('signal-light','10593801502966','10593139196150','Signal Over Noise Light Desk Mat'),
('neural-light','10593824243958','10593147519222','Neural Synthesis Light Desk Mat'),
('code-city-light','10593822441718','10593154695414','Code City Light Desk Mat'),
('works-machine','10593821458678','10593161904374','It Works On My Machine Desk Mat'),
('correlation','10593881751798','10593168883958','Correlation Causation Desk Mat'),
('confidently-wrong','10593880768758','10593177075958','Confidently Wrong Desk Mat'),
('neural-dark','10593879818486','10593185136886','Neural Synthesis Dark Desk Mat'),
('signal-dark','10593878147318','10593194770678','Signal Over Noise Dark Desk Mat'),
('git-flow','10593876836598','10593204142326','Git Flow Desk Mat'),
('data-pipeline','10593875525878','10593213251830','Data Pipeline Desk Mat'),
]
only=sys.argv[1:]
for name,new,old,title in P:
 if only and name not in only: continue
 gid=f'gid://shopify/Product/{new}'
 oldp=run('graphql_query','{product(id:"gid://shopify/Product/'+old+'"){descriptionHtml}}')['data']['product']
 desc=oldp['descriptionHtml'] or f"<p>{title}. Made to order. 80x33cm desk mat with 3mm thickness, stitched edges, anti-skid base and full-surface print. Shipping across India (PAN India).</p>"
 cur=run('graphql_query','{product(id:"'+gid+'"){title status media(first:10){nodes{id alt ... on MediaImage{image{url}}}} variants(first:5){nodes{id}}}}')['data']['product']
 print(name,cur['title'],cur['status'],'media',[m['alt'] for m in cur['media']['nodes']])
 assert cur['status']=='DRAFT'
 hero=[m for m in cur['media']['nodes'] if f'hero-{name}-v2' in ((m.get('image') or {}).get('url') or '')]
 media=[]
 if hero:
  hero_id=hero[0]['id']; print(' reuse hero',hero_id)
 else:
  path=os.path.expanduser(f'~/workspace/tribe-badge/deskmat-mockups-v2/hero-{name}.jpg'); size=os.path.getsize(path)
  st=run('graphql_mutation','mutation($input:[StagedUploadInput!]!){stagedUploadsCreate(input:$input){stagedTargets{url resourceUrl parameters{name value}} userErrors{field message}}}',{'input':[{'filename':f'hero-{name}-v2.jpg','mimeType':'image/jpeg','httpMethod':'POST','resource':'IMAGE','fileSize':str(size)}]})
  ue(st,['data','stagedUploadsCreate','userErrors']); t=st['data']['stagedUploadsCreate']['stagedTargets'][0]
  cmd=['curl','-s','-o','/dev/null','-w','%{http_code}']
  for par in t['parameters']: cmd+=['-F',f"{par['name']}={par['value']}"]
  cmd+=['-F',f'file=@{path};type=image/jpeg',t['url']]
  code=subprocess.run(cmd,capture_output=True,text=True).stdout; print(' upload',code)
  assert code in ('200','201','204')
  media=[{'originalSource':t['resourceUrl'],'alt':title+' - hero mockup','mediaContentType':'IMAGE'}]
  hero_id=None
 r=run('graphql_mutation','mutation($product:ProductUpdateInput!,$media:[CreateMediaInput!]){productUpdate(product:$product,media:$media){product{id title status productType tags media(first:10){nodes{id alt}}} userErrors{field message}}}',
  {'product':{'id':gid,'title':title,'descriptionHtml':desc,'productType':'Desk Mat','tags':['desk-mat','tech-professional'],'status':'DRAFT','collectionsToJoin':[COL]},'media':media})
 if ue(r,['data','productUpdate','userErrors']): raise SystemExit(name)
 time.sleep(2)
 cur=run('graphql_query','{product(id:"'+gid+'"){media(first:10){nodes{id alt ... on MediaImage{image{url}}}} variants(first:5){nodes{id}}}}')['data']['product']
 nodes=cur['media']['nodes']
 heroes=[n for n in nodes if 'hero mockup' in (n['alt'] or '')]
 assert len(heroes)==1,(name,nodes)
 hero_id=heroes[0]['id']
 variants=[{'id':v['id'],'mediaId':hero_id,'price':'999.00','compareAtPrice':'1799.00'} for v in cur['variants']['nodes']]
 r=run('graphql_mutation','mutation($productId:ID!,$variants:[ProductVariantsBulkInput!]!){productVariantsBulkUpdate(productId:$productId,variants:$variants){productVariants{id price compareAtPrice media(first:5){nodes{id}}} userErrors{field message}}}',{'productId':gid,'variants':variants})
 if ue(r,['data','productVariantsBulkUpdate','userErrors']): raise SystemExit(name)
 rest=[n for n in nodes if n['id']!=hero_id]
 ordered=[heroes[0]]+rest
 moves=[{'id':n['id'],'newPosition':str(i)} for i,n in enumerate(ordered)]
 r=run('graphql_mutation','mutation($id:ID!,$moves:[MoveInput!]!){productReorderMedia(id:$id,moves:$moves){job{id} mediaUserErrors{field message}}}',{'id':gid,'moves':moves})
 ue(r,['data','productReorderMedia','mediaUserErrors'])
 print(' done',name,[n['alt'] for n in ordered])
print('ALL DONE')
