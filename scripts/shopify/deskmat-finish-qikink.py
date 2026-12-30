import subprocess,json,os,sys,time
def run(tool,q,v=None):
 a={'query':q}
 if v:a['variables']=v
 r=subprocess.run(['/opt/hatch/bin/shopify',tool,'--arguments-json',json.dumps(a)],capture_output=True,text=True)
 try:d=json.loads(r.stdout)
 except Exception: print('PARSE FAIL',r.stdout[:2000],r.stderr[:500]); raise
 sc=d.get('structuredContent',d)
 if isinstance(sc,dict) and sc.get('errors'): print('STRUCTURED ERRORS',sc['errors'])
 return sc
def ue(sc,path):
 cur=sc
 for p in path: cur=cur.get(p,{}) if isinstance(cur,dict) else {}
 if cur: print(' userErrors',cur)
 return cur

COL='gid://shopify/Collection/508489302262'
P=[
 ('10592169558262','Ideas Come After Coffee Desk Mat',['coffee-hero','coffee-angled'],'Some ideas need caffeine first. A desk mat for developers and office folks whose best thinking starts after coffee.'),
 ('10592217727222','Data Over Opinions Desk Mat',['data-hero','data-angled'],'Data over opinions, every time. A desk mat for analysts and data folks who let the numbers speak.'),
 ('10592225984758','Ship It Desk Mat',['ship-hero','ship-angled'],'Ship it. A bold pop-art desk mat for builders who deploy with confidence.'),
 ('10592235946230','Data Dashboard Desk Mat',['dash-hero','dash-angled'],'Charts, dashboards and good decisions. A bright desk mat for data and BI professionals.'),
 ('10592244596982','Push Pray Refresh Desk Mat',['push-hero','push-angled'],'Push, pray, refresh. The deployment ritual, now on your desk.'),
 ('10592253214966','Pop-Art Developer Desk Mat',['pop-hero'],'A bright pop-art desk mat made for developers and tech professionals.'),
]
for pid,title,imgs,intro in P:
 gid=f'gid://shopify/Product/{pid}'
 # current media ids
 cur=run('graphql_query','{product(id:"'+gid+'"){media(first:10){nodes{id alt}} variants(first:5){nodes{id}}}}')
 nodes=cur['data']['product']['media']['nodes']; vid=cur['data']['product']['variants']['nodes'][0]['id']
 print(title,'existing media',len(nodes))
 # upload new
 media=[]
 for name in imgs:
  path=f'/tmp/mats/{name}.jpg'; size=os.path.getsize(path)
  st=run('graphql_mutation','mutation($input:[StagedUploadInput!]!){stagedUploadsCreate(input:$input){stagedTargets{url resourceUrl parameters{name value}} userErrors{field message}}}',
   {'input':[{'filename':name+'.jpg','mimeType':'image/jpeg','httpMethod':'POST','resource':'IMAGE','fileSize':str(size)}]})
  ue(st,['data','stagedUploadsCreate','userErrors'])
  t=st['data']['stagedUploadsCreate']['stagedTargets'][0]
  cmd=['curl','-s','-o','/dev/null','-w','%{http_code}']
  for par in t['parameters']: cmd+=['-F',f"{par['name']}={par['value']}"]
  cmd+=['-F',f'file=@{path};type=image/jpeg',t['url']]
  code=subprocess.run(cmd,capture_output=True,text=True).stdout
  print(' upload',name,code)
  media.append({'originalSource':t['resourceUrl'],'alt':title+' - '+('hero mockup' if 'hero' in name else 'angled mockup'),'mediaContentType':'IMAGE'})
 desc=f"<p>{intro}</p><p>Made to order. 80x33cm desk mat with 3mm thickness, stitched edges, anti-skid base and full-surface print. Made for tech professionals. Shipping across India (PAN India).</p>"
 r=run('graphql_mutation','mutation($product:ProductUpdateInput!,$media:[CreateMediaInput!]){productUpdate(product:$product,media:$media){product{id title status productType tags media(first:10){nodes{id alt}}} userErrors{field message}}}',
  {'product':{'id':gid,'title':title,'descriptionHtml':desc,'productType':'Desk Mat','tags':['desk-mat','tech-professional'],'status':'DRAFT','collectionsToJoin':[COL]},'media':media})
 print(' update',json.dumps(r)[:1200]); ue(r,['data','productUpdate','userErrors'])
 r2=run('graphql_mutation','mutation($productId:ID!,$variants:[ProductVariantsBulkInput!]!){productVariantsBulkUpdate(productId:$productId,variants:$variants){productVariants{id price compareAtPrice} userErrors{field message}}}',
  {'productId':gid,'variants':[{'id':vid,'price':'999.00','compareAtPrice':'1799.00'}]})
 print(' price',json.dumps(r2)[:500]); ue(r2,['data','productVariantsBulkUpdate','userErrors'])
 # reorder: new media are appended; identify by alt
 time.sleep(2)
 cur=run('graphql_query','{product(id:"'+gid+'"){media(first:10){nodes{id alt}}}}')
 nodes=cur['data']['product']['media']['nodes']
 print(' media now',[(n['alt']) for n in nodes])
 hero=[n for n in nodes if 'hero mockup' in (n['alt'] or '')]
 angled=[n for n in nodes if 'angled mockup' in (n['alt'] or '')]
 rest=[n for n in nodes if n not in hero+angled]
 ordered=hero+angled+rest
 moves=[{'id':n['id'],'newPosition':str(i)} for i,n in enumerate(ordered)]
 rr=run('graphql_mutation','mutation($id:ID!,$moves:[MoveInput!]!){productReorderMedia(id:$id,moves:$moves){job{id} mediaUserErrors{field message}}}',{'id':gid,'moves':moves})
 print(' reorder',json.dumps(rr)[:500])

print('DONE updates')
