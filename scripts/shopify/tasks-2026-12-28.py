import subprocess,json
def run(tool,q,v=None):
 a={'query':q}
 if v:a['variables']=v
 r=subprocess.run(['/opt/hatch/bin/shopify',tool,'--arguments-json',json.dumps(a)],capture_output=True,text=True)
 return json.loads(r.stdout).get('structuredContent',{})

# 1. Mix first image across 9 new hoodies
new=['10587336278262','10587533836534','10587618246902','10587784773878','10588275736822','10588362277110','10588324102390','10588885090550','10588934734070']
firsts=['Navy Blue','Olive Green','Maroon','Baby Blue','Golden Yellow','Melange Grey','White','Black','Navy Blue']
for pid,colour in zip(new,firsts):
 PID=f'gid://shopify/Product/{pid}'
 d=run('graphql_query','{product(id:"'+PID+'"){title media(first:20){nodes{id alt}}}}')['data']['product']
 target=[n for n in d['media']['nodes'] if n['alt'].endswith('- '+colour)]
 if not target: print('no media',d['title'],colour); continue
 if d['media']['nodes'][0]['id']==target[0]['id']: print(d['title'],'already',colour); continue
 r=run('graphql_mutation','mutation($id:ID!,$moves:[MoveInput!]!){productReorderMedia(id:$id,moves:$moves){job{id} mediaUserErrors{field message}}}',{'id':PID,'moves':[{'id':target[0]['id'],'newPosition':'0'}]})
 print(d['title'],'-> first:',colour,json.dumps(r)[:200])

# 2. Create T-Shirts collection (smart, product_type = T-Shirt) if not exists
d=run('graphql_query','{collections(first:20){nodes{id title handle}}}')['data']['collections']['nodes']
existing=[c for c in d if c['handle']=='t-shirts']
if existing:
 print('T-Shirts exists',existing)
else:
 r=run('graphql_mutation','''mutation($input:CollectionInput!){collectionCreate(input:$input){collection{id title handle} userErrors{field message}}}''',
  {'input':{'title':'T-Shirts','handle':'t-shirts','descriptionHtml':'<p>All Tribe Badge t-shirts in one place.</p>','ruleSet':{'appliedDisjunctively':False,'rules':[{'column':'TYPE','relation':'EQUALS','condition':'T-Shirt'}]}}})
 print('create collection',json.dumps(r)[:500])
