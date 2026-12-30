import subprocess,json,os
def run(tool,q,v=None):
 a={'query':q}
 if v:a['variables']=v
 r=subprocess.run(['/opt/hatch/bin/shopify',tool,'--arguments-json',json.dumps(a)],capture_output=True,text=True)
 try:
  d=json.loads(r.stdout)
 except Exception:
  print('PARSE FAIL',r.stdout[:1000],r.stderr[:500]); raise
 sc=d.get('structuredContent',{})
 # structured error check only
 if sc.get('errors'): print('ERRORS',sc['errors'])
 return sc

# collection
c=run('graphql_mutation','mutation($collection:CollectionCreateInput!){collectionCreate(collection:$collection){collection{id title handle} userErrors{field message}}}',
 {'collection':{'title':'Desk Mats','handle':'desk-mats','descriptionHtml':'<p>Desk mats for tech professionals.</p>'}})
print('collection',json.dumps(c)[:800])
col=c['data']['collectionCreate']['collection']['id']

PRODUCTS=[
 ('Ideas Come After Coffee Desk Mat','ideas-come-after-coffee-desk-mat','workspace/tribe-badge/deskmat-final/mat-coffee.jpg',['desk-mat','tech-professional','coffee','developer'],'Some ideas need caffeine first. A desk mat for developers and office folks whose best thinking starts after coffee.'),
 ('Data Over Opinions Desk Mat','data-over-opinions-desk-mat','workspace/tribe-badge/deskmat-final/mat-data.jpg',['desk-mat','tech-professional','data-analyst','data-scientist'],'Data over opinions, every time. A desk mat for analysts and data folks who let the numbers speak.'),
 ('Ship It Desk Mat','ship-it-desk-mat','workspace/tribe-badge/deskmat-final/mat-shipit.jpg',['desk-mat','tech-professional','developer','software-engineer'],'Ship it. A bold pop-art desk mat for builders who deploy with confidence.'),
 ('Data Dashboard Desk Mat','data-dashboard-desk-mat','workspace/tribe-badge/deskmat-final/mat-dashboard.jpg',['desk-mat','tech-professional','data-analyst','business-intelligence'],'Charts, dashboards and good decisions. A bright desk mat for data and BI professionals.'),
 ('Push Pray Refresh Desk Mat','push-pray-refresh-desk-mat','workspace/tribe-badge/deskmat-final/mat-pushpray.jpg',['desk-mat','tech-professional','developer','software-engineer'],'Push, pray, refresh. The deployment ritual, now on your desk.'),
 ('Pop-Art Developer Desk Mat','pop-art-developer-desk-mat','workspace/tribe-badge/deskmat-samples/pop-art-developer-mat.jpg',['desk-mat','tech-professional','developer','software-engineer'],'A bright pop-art desk mat made for developers and tech professionals.'),
]
for title,handle,path,tags,intro in PRODUCTS:
 desc=f"<p>{intro}</p><p>Made to order. 80x33cm desk mat with 3mm thickness, stitched edges, anti-skid base and full-surface print. Made for tech professionals. Shipping across India.</p>"
 # staged upload
 size=os.path.getsize(path)
 st=run('graphql_mutation','mutation($input:[StagedUploadInput!]!){stagedUploadsCreate(input:$input){stagedTargets{url resourceUrl parameters{name value}} userErrors{field message}}}',
  {'input':[{'filename':handle+'.jpg','mimeType':'image/jpeg','httpMethod':'POST','resource':'IMAGE','fileSize':str(size)}]})
 t=st['data']['stagedUploadsCreate']['stagedTargets'][0]
 cmd=['curl','-s','-o','/dev/null','-w','%{http_code}']
 for par in t['parameters']: cmd+=['-F',f"{par['name']}={par['value']}"]
 cmd+=['-F',f'file=@{path};type=image/jpeg',t['url']]
 code=subprocess.run(cmd,capture_output=True,text=True).stdout
 print(title,'upload',code)
 media=[{'originalSource':t['resourceUrl'],'alt':title,'mediaContentType':'IMAGE'}]
 r=run('graphql_mutation','mutation($product:ProductCreateInput!,$media:[CreateMediaInput!]){productCreate(product:$product,media:$media){product{id title handle status variants(first:5){nodes{id price compareAtPrice}}} userErrors{field message}}}',
  {'product':{'title':title,'handle':handle,'descriptionHtml':desc,'productType':'Desk Mat','tags':tags,'status':'DRAFT','collectionsToJoin':[col]},'media':media})
 print(' create',json.dumps(r)[:900])
 prod=r['data']['productCreate']['product']
 pid=prod['id']; vid=prod['variants']['nodes'][0]['id']
 # set price/compare
 r2=run('graphql_mutation','mutation($productId:ID!,$variants:[ProductVariantsBulkInput!]!){productVariantsBulkUpdate(productId:$productId,variants:$variants){productVariants{id price compareAtPrice} userErrors{field message}}}',
  {'productId':pid,'variants':[{'id':vid,'price':'999.00','compareAtPrice':'1799.00'}]})
 print(' price',json.dumps(r2)[:500])
 v=run('graphql_query','{product(id:"'+pid+'"){id title handle status productType tags collections(first:5){nodes{title handle}} media(first:5){nodes{alt mediaContentType}} variants(first:5){nodes{price compareAtPrice}}}}')
 print(' VERIFY',json.dumps(v)[:1200])
print('COLLECTION_ID',col)
