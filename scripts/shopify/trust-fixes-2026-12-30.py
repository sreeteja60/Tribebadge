import subprocess,json,re,os
B=os.path.expanduser('~/workspace/tribe-badge/theme-backup-2026-12-30-trust')
os.makedirs(B,exist_ok=True)
def run(tool,args):
 r=subprocess.run(['/opt/hatch/bin/shopify',tool,'--arguments-json',json.dumps(args)],capture_output=True,text=True)
 try:d=json.loads(r.stdout)
 except: print(r.stdout,r.stderr); raise
 sc=d.get('structuredContent',d)
 if isinstance(sc,dict) and sc.get('errors'): print('ERROR',sc)
 return sc
def q(query,v=None):
 a={'query':query}
 if v:a['variables']=v
 return run('graphql_query',a)
def m(query,v=None):
 a={'query':query}
 if v:a['variables']=v
 return run('graphql_mutation',a)
def check(sc,path):
 cur=sc
 for p in path: cur=cur.get(p,{}) if isinstance(cur,dict) else {}
 if cur: print('USERERRORS',path,cur)
 return cur

# Fetch + backup pages/menus/delivery
data=q('{pages(first:50){nodes{id title handle isPublished body}} menus(first:20){nodes{id title handle items{id title url type resourceId}}} shop{shopPolicies{id title body url type}} deliveryProfiles(first:5){nodes{id name profileLocationGroups{locationGroup{id} locationGroupZones(first:10){nodes{zone{id name} methodDefinitions(first:10){nodes{id name active rateProvider{... on DeliveryRateDefinition{id price{amount}}}}}}}}}}}')['data']
open(f'{B}/pages-menus-delivery-before.json','w').write(json.dumps(data,indent=1))
pages={p['handle']:p for p in data['pages']['nodes']}
print('pages',list(pages))

def update_page(handle,newbody=None,transform=None):
 p=pages[handle]; body=transform(p['body']) if transform else newbody
 if body==p['body']: print(handle,'unchanged'); return
 r=m('mutation($id:ID!,$page:PageUpdateInput!){pageUpdate(id:$id,page:$page){page{id title handle isPublished body} userErrors{field message code}}}',{'id':p['id'],'page':{'body':body,'isPublished':True}})
 check(r,['data','pageUpdate','userErrors']); print(handle,'updated',len(body))

# Returns 48h -> 7 days, ensure damaged/wrong only wording present
def ret(b):
 b=b.replace('48 hours of delivery','7 days of delivery').replace('48 hours','7 days')
 return b
update_page('return-policy',transform=ret)

# Shipping delivery 5-10 days total, free COD
def ship(b):
 # replace timeline specifics
 b=re.sub(r'5–8 business days','5–10 days',b)
 b=b.replace('after dispatch','in total')
 # production line keep but align: replace 2-4 business days phrasing? keep production info, total promise added
 if '5–10 days' not in b:
  b+='<p><strong>Estimated delivery: 5–10 days in total across India.</strong></p>'
 if 'Cash on Delivery' not in b and 'COD' not in b:
  b+='<h2>Cash on Delivery (COD)</h2><p>COD is available across India at no extra charge — free COD, with no COD fee. Free shipping across India.</p>'
 else:
  b=re.sub(r'₹\s?79','₹0',b)
 return b
update_page('shipping-policy',transform=ship)

# Terms placeholder + delivery/COD/returns consistency append if missing
def terms(b):
 b=b.replace('[Your Brand Name]','Tribe Badge')
 if '5–10 days' not in b:
  b+='<h2>Delivery, COD &amp; Returns</h2><p>Products are made to order. Estimated delivery is 5–10 days across India. Cash on Delivery (COD) is available at no extra charge. Returns are accepted only for damaged, defective, or wrong items reported within 7 days of delivery; see our Return &amp; Refund Policy.</p>'
 return b
update_page('terms-of-service',transform=terms)

# About
about='''<p>We believe a profession is more than a job title. It’s a mindset, a routine, and a set of inside jokes only your tribe understands.</p>
<p><strong>Tribe Badge</strong> makes classy, relatable gear for tech professionals — desk mats and apparel inspired by real work: debugging, data, deadlines, deployments, and coffee.</p>
<p>From late-night debugging sessions to sprint reviews and production incidents, our designs are inspired by real professional lives. The pressure, the pride, the humour, and the moments that make you say, <em>“Only someone in this field would get this.”</em></p>
<p>We create made-to-order desk mats and apparel for tech professionals who don’t just work in their field — they live it. Quality materials, clean design, and details that feel personal, relatable, and made for your desk and everyday life.</p>
<p>No loud slogans. No fake motivation.<br>Just honest designs that speak your language.</p>
<p>Made to order in India. Designed with intention.<br>Built for tech professionals — one tribe at a time.</p>
<hr>
<h2>Why We Do This</h2>
<p>Because work is a huge part of who we are. And it deserves to be represented with authenticity, respect, and a bit of humour.</p>
<h2>What We Stand For</h2>
<ul><li><strong>Relatability over trends</strong></li><li><strong>Quality over quantity</strong></li><li><strong>Clarity over hype</strong></li></ul>'''
update_page('about-us',newbody=about)

# FAQ create/update
faq='''<h2>How long will delivery take?</h2>
<p>Our products are made to order. Estimated delivery is <strong>5–10 days</strong> across India. Tracking details are shared by SMS/email after dispatch.</p>
<h2>Is Cash on Delivery (COD) available?</h2>
<p>Yes. <strong>COD is available at no extra charge</strong> — there is no COD fee. Shipping is free across India.</p>
<h2>Can I return or exchange my order?</h2>
<p>Because products are made to order, we do not accept returns or exchanges for size selection, colour preference, or change of mind. If you receive a <strong>damaged, defective, or wrong item</strong>, contact us within <strong>7 days of delivery</strong> with your order ID and clear photos/video, and we will arrange a replacement, or a refund if replacement is not possible.</p>
<h2>What size and material are the desk mats?</h2>
<p>Desk mats are 80 × 33 cm, 3 mm thick, with stitched edges, an anti-skid base, and full-surface print.</p>
<h2>How do I track my order?</h2>
<p>Tracking details are shared by SMS/email after dispatch. You can also use Track Your Order in the footer.</p>
<h2>How do I contact support?</h2>
<p>Email <strong>tribebadge@gmail.com</strong> or WhatsApp <strong>+91 9364007256</strong> with your order ID. We try to respond within 24 hours.</p>'''
if 'faq' in pages:
 update_page('faq',newbody=faq); faq_id=pages['faq']['id']
else:
 r=m('mutation($page:PageCreateInput!){pageCreate(page:$page){page{id title handle isPublished} userErrors{field message code}}}',{'page':{'title':'FAQ','handle':'faq','body':faq,'isPublished':True}})
 check(r,['data','pageCreate','userErrors']); print('FAQ created',r['data']['pageCreate']['page']); faq_id=r['data']['pageCreate']['page']['id']

# COD rate 79 -> 0
prof=data['deliveryProfiles']['nodes'][0]
for lg in prof['profileLocationGroups']:
 for z in lg['locationGroupZones']['nodes']:
  for md in z['methodDefinitions']['nodes']:
   amt=md.get('rateProvider',{}).get('price',{}).get('amount')
   print('rate',z['zone']['name'],md['name'],amt)
   if 'COD' in md['name'] and amt not in ('0.0','0'):
    inp={'locationGroupsToUpdate':[{'id':lg['locationGroup']['id'],'zonesToUpdate':[{'id':z['zone']['id'],'methodDefinitionsToUpdate':[{'id':md['id'],'name':'Cash on Delivery (COD)','active':True,'rateDefinition':{'id':md['rateProvider']['id'],'price':{'amount':'0.00','currencyCode':'INR'}}}]}]}]}
    r=m('mutation($id:ID!,$profile:DeliveryProfileInput!){deliveryProfileUpdate(id:$id,profile:$profile){profile{id name} userErrors{field message}}}',{'id':prof['id'],'profile':inp})
    check(r,['data','deliveryProfileUpdate','userErrors']); print('COD rate set 0',r)

# Menus: footer + policy-menu
menus={x['handle']:x for x in data['menus']['nodes']}
privacy=[p for p in data['shop']['shopPolicies'] if p['type']=='PRIVACY_POLICY'][0]
def page_item(title,handle):
 pid=faq_id if handle=='faq' else pages[handle]['id']
 return {'title':title,'type':'PAGE','resourceId':pid,'url':f'/pages/{handle}'}
footer_items=[
 {'title':'Search','type':'SEARCH','url':'/search'},
 {'title':'Track Your Order','type':'HTTP','url':'https://account.tribebadge.com/orders'},
 page_item('FAQ','faq'),
 page_item('About Us','about-us'),
 page_item('Shipping Policy','shipping-policy'),
 page_item('Return and Refund Policy','return-policy'),
 page_item('Terms of Service','terms-of-service'),
 {'title':'Privacy Policy','type':'SHOP_POLICY','resourceId':privacy['id'],'url':'/policies/privacy-policy'},
 page_item('Contact Us','contact'),
]
policy_items=[
 page_item('Shipping Policy','shipping-policy'),
 page_item('Return and Refund Policy','return-policy'),
 page_item('Terms of Service','terms-of-service'),
 {'title':'Privacy Policy','type':'SHOP_POLICY','resourceId':privacy['id'],'url':'/policies/privacy-policy'},
 page_item('FAQ','faq'),
 page_item('About Us','about-us'),
]
for handle,items in [('footer',footer_items),('policy-menu',policy_items)]:
 menu=menus[handle]
 r=m('mutation($id:ID!,$title:String!,$items:[MenuItemUpdateInput!]!){menuUpdate(id:$id,title:$title,items:$items){menu{id handle items{title url type}} userErrors{field message code}}}',{'id':menu['id'],'title':menu['title'],'items':items})
 check(r,['data','menuUpdate','userErrors']); print(handle,r['data']['menuUpdate']['menu'])
print('DONE data')
