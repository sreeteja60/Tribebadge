import subprocess,json,os,sys
def run(tool,query,variables=None):
 args={'query':query}
 if variables: args['variables']=variables
 r=subprocess.run(['/opt/hatch/bin/shopify',tool,'--arguments-json',json.dumps(args)],capture_output=True,text=True)
 return json.loads(r.stdout).get('structuredContent',{})
# specs from coffee product
d=run('graphql_query','{product(id:"gid://shopify/Product/10587336278262"){descriptionHtml}}')['data']['product']['descriptionHtml']
spec=d[d.index('<p><span'):] 
COLS=['gid://shopify/Collection/460018581750','gid://shopify/Collection/478552490230','gid://shopify/Collection/498052890870']
# colour order for mockups: uploaded order = Melange,BabyBlue,Golden,White,Black,Navy,Olive,Maroon
UP=[('Melange Grey','melange-grey'),('Baby Blue','baby-blue'),('Golden Yellow','golden-yellow'),('White','white'),('Black','black'),('Navy Blue','navy-blue'),('Olive Green','olive-green'),('Maroon','maroon')]
ORDER=['Black','Navy Blue','Olive Green','Maroon','Baby Blue','Golden Yellow','Melange Grey','White']
PRODUCTS=[
 dict(pid='10588885090550',slug='work-from-home-beach',title='Work From Home Beach Hoodie',tags='hoodie, remote-work, software-engineer, tech-professional, work-from-home',
  intro='Home is wherever the beach is. A hoodie for remote workers dreaming of coconut water and sea breeze between meetings. Made in a soft premium cotton blend for everyday comfort.',
  files=['1_Black-6a9ad211.jpg','1_Blue__8-b0f12f54.jpg','1_Brown-74f1ecfc.jpg','1_White-84461877.jpg','2_Black__5-c375c130.jpg','2_Blue-f0b81dd3.jpg','2_Green-b2aa7742.jpg','2_Maroon-9c3d1b0b.jpg']),
 dict(pid='10588934734070',slug='frontend-dreams-backend-nightmares',title='Frontend Dreams Backend Nightmares Hoodie',tags='developer, frontend, backend, full-stack, hoodie, software-engineer, tech-professional',
  intro='Pretty pixels up front, chaos behind the scenes. A hoodie for full-stack developers living both sides. Made in a soft premium cotton blend for everyday comfort.',
  files=['2_Black-8b9c39e9.jpg','1_Blue__8-0dcfd2c6.jpg','1_Brown-2696655f.jpg','1_White-26cd42f8.jpg','2_Black__5-33f7d083.jpg','2_Blue-55ccebca.jpg','2_Green-9d591857.jpg','2_Maroon-84d14a3d.jpg']),
]
for p in PRODUCTS:
 PID=f"gid://shopify/Product/{p['pid']}"
 cur=run('graphql_query','{product(id:"'+PID+'"){title status variantsCount{count} media(first:20){nodes{id alt}}}}')['data']['product']
 print(p['slug'],cur['title'],cur['status'],cur['variantsCount'])
 old=[n['id'] for n in cur['media']['nodes']]
 bycolour={UP[i][0]:(p['files'][i],UP[i][1]) for i in range(8)}
 media=[]
 for colour in ORDER:
  fn,cs=bycolour[colour]; path=f'workspace/user/media_library/image/{fn}'
  size=os.path.getsize(path)
  st=run('graphql_mutation','mutation($input:[StagedUploadInput!]!){stagedUploadsCreate(input:$input){stagedTargets{url resourceUrl parameters{name value}} userErrors{field message}}}',
   {'input':[{'filename':f"{p['slug']}-{cs}.jpg",'mimeType':'image/jpeg','httpMethod':'POST','resource':'IMAGE','fileSize':str(size)}]})
  t=st['data']['stagedUploadsCreate']['stagedTargets'][0]
  cmd=['curl','-s','-o','/dev/null','-w','%{http_code}']
  for par in t['parameters']: cmd+=['-F',f"{par['name']}={par['value']}"]
  cmd+=['-F',f'file=@{path};type=image/jpeg',t['url']]
  code=subprocess.run(cmd,capture_output=True,text=True).stdout
  print(' upload',colour,code)
  media.append({'originalSource':t['resourceUrl'],'alt':f"{p['title']} - {colour}",'mediaContentType':'IMAGE'})
 desc=f"<p>{p['intro']}</p>"+spec
 r=run('graphql_mutation','mutation($product:ProductUpdateInput!,$media:[CreateMediaInput!]){productUpdate(product:$product,media:$media){product{id status media(first:20){nodes{id alt}}} userErrors{field message}}}',
  {'product':{'id':PID,'productType':'Hoodie','tags':p['tags'].split(', '),'descriptionHtml':desc,'collectionsToJoin':COLS},'media':media})
 print(' update',json.dumps(r)[:400])
 if old:
  r=run('graphql_mutation','mutation($files:[FileUpdateInput!]!){fileUpdate(files:$files){files{id} userErrors{field message}}}',
   {'files':[{'id':fid,'referencesToRemove':[PID]} for fid in old]})
  print(' detach old',json.dumps(r)[:300])
 v=run('graphql_query','{product(id:"'+PID+'"){title status productType tags variantsCount{count} collections(first:10){nodes{title}} media(first:20){nodes{alt}}}}')['data']['product']
 print(' VERIFY',json.dumps(v))
