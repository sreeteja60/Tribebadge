import subprocess, json, os, urllib.request

PID="gid://shopify/Product/10587336278262"
def run(tool,query,variables=None):
    args={'query':query}
    if variables: args['variables']=variables
    r=subprocess.run(['/opt/hatch/bin/shopify',tool,'--arguments-json',json.dumps(args)],capture_output=True,text=True)
    d=json.loads(r.stdout)
    sc=d.get('structuredContent',{})
    if sc.get('error') or sc.get('errors'):
        print(tool,'ERROR',json.dumps(sc)[:2000]); raise SystemExit(1)
    return sc['data']

# description: coffee copy + size guide/specs from existing hoodie
vibe=open('/tmp/vibe_desc.html').read()
idx=vibe.find('<p><span style=\\"text-decoration: underline;\\"><b>Size Guide')
if idx<0: idx=vibe.find('Size Guide'); idx=vibe.rfind('<p>',0,idx)
desc="<p>Some ideas need a little caffeine first. This hoodie is for developers, creators and office folks whose best thinking starts after coffee. Made in a soft premium cotton blend for everyday comfort.</p>\n"+vibe[idx:]

d=run('graphql_mutation','mutation($input:ProductUpdateInput!){productUpdate(product:$input){product{id tags productType status} userErrors{field message}}}',
 {'input':{'id':PID,'tags':['hoodie','software-engineer','tech-professional','coffee'],'productType':'Hoodie','descriptionHtml':desc}})
print('update',d)

files=[('2_Black__5.jpg','Black'),('2_Blue.jpg','Navy Blue'),('2_Green.jpg','Olive Green'),('2_Maroon.jpg','Maroon'),
       ('1_Blue__8.jpg','Baby Blue'),('1_Brown.jpg','Golden Yellow'),('1_Black.jpg','Melange Grey'),('1_White.jpg','White')]
base='workspace/user/media_library/image/'
inputs=[{'filename':f'ideas-come-after-coffee-{c.lower().replace(" ","-")}.jpg','mimeType':'image/jpeg','resource':'IMAGE','fileSize':str(os.path.getsize(base+f))} for f,c in files]
d=run('graphql_mutation','mutation($input:[StagedUploadInput!]!){stagedUploadsCreate(input:$input){stagedTargets{url resourceUrl parameters{name value}} userErrors{field message}}}',{'input':inputs})
targets=d['stagedUploadsCreate']['stagedTargets']
print('staged',len(targets),d['stagedUploadsCreate']['userErrors'])
media=[]
for (f,c),t in zip(files,targets):
    data=open(base+f,'rb').read()
    req=urllib.request.Request(t['url'],data=data,method='PUT',headers={'Content-Type':'image/jpeg'})
    with urllib.request.urlopen(req) as resp: print('upload',c,resp.status)
    media.append({'originalSource':t['resourceUrl'],'alt':f'Ideas Come After Coffee Hoodie - {c}','mediaContentType':'IMAGE'})
d=run('graphql_mutation','mutation($product:ProductUpdateInput!,$media:[CreateMediaInput!]!){productUpdate(product:$product,media:$media){product{id media(first:30){nodes{id alt}}} userErrors{field message}}}',{'product':{'id':PID},'media':media})
print('media',json.dumps(d)[:1500])

# delete old Printrove media (all except newly created)
new_ids={m['id'] for m in d['productUpdate']['product']['media']['nodes'] if 'Ideas Come After Coffee Hoodie -' in (m.get('alt') or '')}
d2=run('graphql_query','{ product(id:"'+PID+'"){ media(first:30){nodes{id ... on MediaImage{image{url}}}} } }')
old=[n['id'] for n in d2['product']['media']['nodes'] if n['id'] not in new_ids]
print('old media to delete',len(old))
if old:
    d=run('graphql_mutation','mutation($productId:ID!,$mediaIds:[ID!]!){productDeleteMedia(productId:$productId,mediaIds:$mediaIds){deletedMediaIds mediaUserErrors{field message}}}',{'productId':PID,'mediaIds':old})
    print('deleted',d)

for cid,name in [('gid://shopify/Collection/460018581750','SoftwareIT'),('gid://shopify/Collection/478552490230','BrowseAll'),('gid://shopify/Collection/498052890870','Hoodies')]:
    d=run('graphql_mutation','mutation($id:ID!,$productIds:[ID!]!){collectionAddProducts(id:$id,productIds:$productIds){collection{title productsCount{count}} userErrors{field message}}}',{'id':cid,'productIds':[PID]})
    print('collection',name,d)
print('DONE')
