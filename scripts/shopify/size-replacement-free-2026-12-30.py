import subprocess,json,re,os,shlex
B=os.path.expanduser('~/workspace/tribe-badge/theme-backup-2026-12-30-size-replacement')
os.makedirs(B,exist_ok=True)
def run(tool,args):
 r=subprocess.run(['/opt/hatch/bin/shopify',tool,'--arguments-json',json.dumps(args)],capture_output=True,text=True)
 try:d=json.loads(r.stdout)
 except Exception: print(r.stdout[-3000:],r.stderr[-1000:]); raise
 sc=d.get('structuredContent',d)
 return sc
def q(query,v=None):
 a={'query':query}
 if v:a['variables']=v
 return run('graphql_query',a)
def m(query,v=None):
 a={'query':query}
 if v:a['variables']=v
 return run('graphql_mutation',a)

data=q('{pages(first:50){nodes{id title handle isPublished body}}}')['data']
open(f'{B}/pages-before.json','w').write(json.dumps(data,indent=1))
pages={p['handle']:p for p in data['pages']['nodes']}

SIZE = ("<strong>Apparel size doesn't fit?</strong> We offer <strong>one free replacement in another size</strong> "
        "within <strong>7 days of delivery</strong> — <strong>no return needed</strong>. "
        "Available once per order, for the same design and colour. Share your order ID and a clear photo of the size label, "
        "and we will dispatch the replacement size free of charge.")
DAMAGED = ("<strong>Damaged, defective, or wrong item?</strong> Contact us within <strong>7 days of delivery</strong> "
           "with your order ID and clear photos/video — we will arrange a <strong>free replacement</strong>, "
           "or a <strong>refund</strong> if replacement is not possible.")

def update(handle, body):
 p=pages[handle]
 assert 'return shipping is paid by the customer' not in body.lower(), handle
 assert 'return shipping paid by customer' not in body.lower(), handle
 if body==p['body']:
  print(handle,'unchanged'); return
 r=m('mutation($id:ID!,$page:PageUpdateInput!){pageUpdate(id:$id,page:$page){page{id handle isPublished} userErrors{field message code}}}',
     {'id':p['id'],'page':{'body':body,'isPublished':True}})
 errs=r['data']['pageUpdate']['userErrors']
 print(handle,'updated','errors=',errs)
 if errs: raise SystemExit(f'page update failed {handle} {errs}')

# --- Return policy: rewrite relevant steps/sections cleanly ---
b=pages['return-policy']['body']
b=b.replace(
 'Share your <strong>order ID</strong> and clear <strong>photos/video</strong> showing the issue (for damaged/wrong items), or the size you need (for apparel size exchange).',
 'Share your <strong>order ID</strong> and clear <strong>photos/video</strong> showing the issue (for damaged/wrong items). For an apparel size replacement, share your order ID, a clear <strong>photo of the size label</strong>, and the size you need.')
b=b.replace(
 'We verify the request and reply within <strong>24–48 hours</strong> with the next steps. Please do not ship anything back until we confirm.',
 'We verify the request and reply within <strong>24–48 hours</strong> with the next steps. For size replacements, <strong>no return is needed</strong> — please do not ship anything back.')
# replace whole size li
b=re.sub(r'<li><strong>Apparel size exchange \(once\):</strong>.*?</li>',
         f'<li>{SIZE} Size replacement does not apply to desk mats.</li>', b, flags=re.S)
b=b.replace('Apparel size issues are covered only by the one-time size exchange above',
            'Apparel size issues are covered only by the one free size replacement above')
assert 'free replacement in another size' in b and 'no return needed' in b
update('return-policy', b)

# --- FAQ ---
b=pages['faq']['body']
b=re.sub(r'(<h2>Can I return or exchange my order\?</h2>\s*)<p>.*?</p>',
         r'\1<p>Because products are made to order, we do not accept returns for change of mind or colour preference. '
         + SIZE + ' ' + DAMAGED + '</p>', b, flags=re.S)
assert 'free replacement in another size' in b
update('faq', b)

# --- Terms: fix size issues exclusion, 48h -> 7 days, add free size replacement ---
b=pages['terms-of-service']['body']
# remove Size issues list item (now covered)
b=re.sub(r'<li data-start="\d+" data-end="\d+">\s*<p data-start="\d+" data-end="\d+">Size issues</p>\s*</li>','',b)
b=b.replace('48 hours of delivery','7 days of delivery')
if 'free replacement in another size' not in b:
 b=b.replace('Please refer to our <strong data-start="2324" data-end="2350">Return &amp; Refund Policy</strong> for complete information.',
   'For apparel, if the size doesn\'t fit, we offer <strong>one free replacement in another size</strong> within <strong>7 days of delivery</strong> — <strong>no return needed</strong>, once per order, same design and colour, with a photo of the size label. Damaged, defective, or wrong items reported within 7 days receive a free replacement, or a refund if replacement is not possible.</p>\n<p>Please refer to our <strong>Return &amp; Refund Policy</strong> for complete information.')
b=re.sub(r'<h2>Apparel Size Exchange</h2><p>.*?</p>',
         '<h2>Apparel Size Replacement</h2><p>'+SIZE+' No returns are accepted for change of mind, as products are made to order. Damaged, defective, or wrong items reported within 7 days of delivery are eligible for a free replacement, or a refund if replacement is not possible.</p>', b, flags=re.S)
assert 'free replacement in another size' in b and '48 hours' not in b
update('terms-of-service', b)

print('PAGES DONE')
