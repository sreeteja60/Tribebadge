import subprocess,json,os
def run(tool,q,v=None):
 a={'query':q}
 if v:a['variables']=v
 r=subprocess.run(['/opt/hatch/bin/shopify',tool,'--arguments-json',json.dumps(a)],capture_output=True,text=True)
 d=json.loads(r.stdout); sc=d.get('structuredContent',d)
 if isinstance(sc,dict) and sc.get('errors'): print('ERRORS',sc)
 return sc
def errs(sc,path):
 cur=sc
 for p in path: cur=cur.get(p,{}) if isinstance(cur,dict) else {}
 if cur: print('userErrors',cur)
 return cur
IDS=['10593662271734','10593874641142','10593742848246','10593741832438','10593740816630','10593774600438','10593773388022','10593771684086','10593805140214','10593803174134','10593802354934','10593801502966','10593824243958','10593822441718','10593821458678','10593881751798','10593880768758','10593879818486','10593878147318','10593876836598','10593875525878']
PUBS=['161889190134','173812515062','179805323510']
for pid in IDS:
 gid=f'gid://shopify/Product/{pid}'
 r=run('graphql_mutation','mutation($p:ProductUpdateInput!){productUpdate(product:$p){product{id status} userErrors{field message}}}',{'p':{'id':gid,'status':'ACTIVE'}})
 errs(r,['data','productUpdate','userErrors'])
 r=run('graphql_mutation','mutation($id:ID!,$input:[PublicationInput!]!){publishablePublish(id:$id,input:$input){publishable{... on Product{id status}} userErrors{field message}}}',{'id':gid,'input':[{'publicationId':f'gid://shopify/Publication/{p}'} for p in PUBS]})
 errs(r,['data','publishablePublish','userErrors']); print(pid,'active+published')
# menu
items=[{'title':'Home','type':'FRONTPAGE','url':'/'},
{'title':'Software and IT','type':'COLLECTION','resourceId':'gid://shopify/Collection/460018581750'},
{'title':'T-Shirts','type':'COLLECTION','resourceId':'gid://shopify/Collection/508438937846'},
{'title':'Hoodies','type':'COLLECTION','resourceId':'gid://shopify/Collection/498052890870'},
{'title':'Desk Mats','type':'COLLECTION','resourceId':'gid://shopify/Collection/508489302262'},
{'title':'Contact','type':'PAGE','resourceId':'gid://shopify/Page/120116674806'}]
r=run('graphql_mutation','mutation($id:ID!,$title:String!,$items:[MenuItemUpdateInput!]!){menuUpdate(id:$id,title:$title,items:$items){menu{items{title url}} userErrors{field message}}}',{'id':'gid://shopify/Menu/238823899382','title':'Main menu','items':items})
print('menu',r); errs(r,['data','menuUpdate','userErrors'])
# discounts if not exist
existing=run('graphql_query','{discountNodes(first:30){nodes{discount{... on DiscountAutomaticBasic{title}}}}}')
titles=[n['discount'].get('title') for n in existing['data']['discountNodes']['nodes']]
for title,qty,amt in [('Desk Mats Buy 2 @ 1799',2,'99.50'),('Desk Mats Buy 3 @ 2499',3,'166.00')]:
 if title in titles: print('discount exists',title); continue
 inp={'title':title,'startsAt':'2026-12-29T00:00:00Z','context':{'all':'ALL'},
 'minimumRequirement':{'quantity':{'greaterThanOrEqualToQuantity':str(qty)}},
 'customerGets':{'appliesOnOneTimePurchase':True,'appliesOnSubscription':False,'items':{'collections':{'add':['gid://shopify/Collection/508489302262']} },'value':{'discountAmount':{'amount':amt,'appliesOnEachItem':True}}},
 'combinesWith':{'orderDiscounts':False,'productDiscounts':False,'shippingDiscounts':True}}
 r=run('graphql_mutation','mutation($d:DiscountAutomaticBasicInput!){discountAutomaticBasicCreate(automaticBasicDiscount:$d){automaticDiscountNode{id} userErrors{field message}}}',{'d':inp})
 print(title,r); errs(r,['data','discountAutomaticBasicCreate','userErrors'])
# collection image staged upload
path=os.path.expanduser('~/workspace/imagine_media/media-generation-stylish-wide-e-commerce-collec-0-5752b846-9e6f-4e54-be89-0f95dd30ba47.webp')
# convert to jpg
from PIL import Image
jpg='/tmp/desk-mats-hero.jpg'; Image.open(path).convert('RGB').save(jpg,quality=90); size=os.path.getsize(jpg)
st=run('graphql_mutation','mutation($input:[StagedUploadInput!]!){stagedUploadsCreate(input:$input){stagedTargets{url resourceUrl parameters{name value}} userErrors{field message}}}',{'input':[{'filename':'desk-mats-hero.jpg','mimeType':'image/jpeg','httpMethod':'POST','resource':'IMAGE','fileSize':str(size)}]})
t=st['data']['stagedUploadsCreate']['stagedTargets'][0]
cmd=['curl','-s','-o','/dev/null','-w','%{http_code}']
for par in t['parameters']: cmd+=['-F',f"{par['name']}={par['value']}"]
cmd+=['-F',f'file=@{jpg};type=image/jpeg',t['url']]
print('hero upload',subprocess.run(cmd,capture_output=True,text=True).stdout)
r=run('graphql_mutation','mutation($c:CollectionUpdateInput!){collectionUpdate(collection:$c){collection{id title image{url}} userErrors{field message}}}',{'c':{'id':'gid://shopify/Collection/508489302262','image':{'src':t['resourceUrl'],'altText':'Tribe Badge Desk Mats'}}})
print('collection image',r)
