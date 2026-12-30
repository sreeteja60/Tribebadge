import subprocess, json, os, sys, time

BASE = os.path.expanduser('~/workspace/tribe-badge/deskmat-mockups-v2')
COL = 'gid://shopify/Collection/508489302262'

# hero name -> product handle (21 approved; push-pray + git cheat sheet excluded)
MAP = {
 'coffee': 'ideas-come-after-coffee-desk-mat-80x33',
 'data': 'data-over-opinions-desk-mat-80x33',
 'shipit': 'ship-it-desk-mat-80x33',
 'dashboard': 'data-dashboard-desk-mat-80x33',
 'pop-art': 'tribe-badge-pop-art-developer-desk-mat-80x33',
 'bugs': 'found-99-bugs-desk-mat-80x33',
 'ctrl': 'ctrl-alt-del-feelings-desk-mat-80x33',
 'wfh': 'work-from-home-beach-desk-mat-80x33',
 'sql': 'sql-cheat-sheet-desk-mat-80x33',
 'vibe': 'vibe-coder-desk-mat-80x33',
 'code-city-dark': 'code-city-dark-desk-mat-80x33',
 'signal-light': 'signal-over-noise-light-desk-mat-80x33',
 'neural-light': 'neural-synthesis-light-desk-mat-80x33',
 'code-city-light': 'code-city-light-desk-mat-80x33',
 'works-machine': 'it-works-on-my-machine-desk-mat-80x33',
 'correlation': 'correlation-causation-desk-mat-80x33',
 'confidently-wrong': 'confidently-wrong-desk-mat-80x33',
 'neural-dark': 'neural-synthesis-dark-desk-mat-80x33',
 'signal-dark': 'signal-over-noise-dark-desk-mat-80x33',
 'git-flow': 'git-flow-desk-mat-80x33',
 'data-pipeline': 'data-pipeline-desk-mat-80x33',
}
EXCLUDED = ['push-pray-refresh-desk-mat-80x33', 'git-cheat-sheet-desk-mat-80x33']
assert not set(MAP.values()) & set(EXCLUDED)
assert len(MAP) == 21

def run(tool, q, v=None):
    a = {'query': q}
    if v: a['variables'] = v
    r = subprocess.run(['/opt/hatch/bin/shopify', tool, '--arguments-json', json.dumps(a)],
                       capture_output=True, text=True)
    try:
        d = json.loads(r.stdout)
    except Exception:
        print('PARSE FAIL', r.stdout[:2000], r.stderr[:500]); raise
    sc = d.get('structuredContent', d)
    if isinstance(sc, dict) and (sc.get('errors') or sc.get('error')):
        print('ERRORS', json.dumps(sc)[:2000])
    return sc

def user_errors(sc, path):
    cur = sc
    for p in path:
        cur = cur.get(p, {}) if isinstance(cur, dict) else {}
    if cur:
        print(' userErrors', cur)
    return cur

PRODUCT_Q = '''query($id:ID!){product(id:$id){id title handle status
 featuredMedia{id alt}
 media(first:20){nodes{id alt mediaContentType status ... on MediaImage{image{url}}}}
 variants(first:10){nodes{id title price compareAtPrice media(first:5){nodes{id alt}}}}}}'''

def get_product(pid):
    sc = run('graphql_query', PRODUCT_Q, {'id': pid})
    return sc['data']['product']

def get_collection():
    q = '''{collection(id:"%s"){products(first:100){nodes{id title handle status}}}}''' % COL
    sc = run('graphql_query', q)
    return sc['data']['collection']['products']['nodes']

def upload_and_add(p, name):
    """Return new media id. Reuses an existing hero-<name>-v2 media if present (resume-safe)."""
    marker = f'hero-{name}-v2'
    for m in p['media']['nodes']:
        url = (m.get('image') or {}).get('url') or ''
        if marker in url:
            print(f"  reuse existing v2 media {m['id']}")
            return m['id']
    path = os.path.join(BASE, f'hero-{name}.jpg')
    size = os.path.getsize(path)
    fname = f'hero-{name}-v2.jpg'
    st = run('graphql_mutation',
        'mutation($input:[StagedUploadInput!]!){stagedUploadsCreate(input:$input){stagedTargets{url resourceUrl parameters{name value}} userErrors{field message}}}',
        {'input': [{'filename': fname, 'mimeType': 'image/jpeg', 'httpMethod': 'POST',
                    'resource': 'IMAGE', 'fileSize': str(size)}]})
    user_errors(st, ['data', 'stagedUploadsCreate', 'userErrors'])
    t = st['data']['stagedUploadsCreate']['stagedTargets'][0]
    cmd = ['curl', '-s', '-o', '/dev/null', '-w', '%{http_code}']
    for par in t['parameters']:
        cmd += ['-F', f"{par['name']}={par['value']}"]
    cmd += ['-F', f'file=@{path};type=image/jpeg', t['url']]
    code = subprocess.run(cmd, capture_output=True, text=True).stdout
    print(f"  staged upload {fname} http {code}")
    if code not in ('200', '201', '204'):
        raise RuntimeError(f'upload failed {code}')
    old_ids = {m['id'] for m in p['media']['nodes']}
    media = [{'originalSource': t['resourceUrl'],
              'alt': p['title'] + ' - hero mockup',
              'mediaContentType': 'IMAGE'}]
    r = run('graphql_mutation',
        'mutation($product:ProductUpdateInput!,$media:[CreateMediaInput!]){productUpdate(product:$product,media:$media){product{id status media(first:20){nodes{id alt ... on MediaImage{image{url}}}}} userErrors{field message}}}',
        {'product': {'id': p['id'], 'status': 'DRAFT'}, 'media': media})
    if user_errors(r, ['data', 'productUpdate', 'userErrors']):
        raise RuntimeError('productUpdate userErrors')
    nodes = r['data']['productUpdate']['product']['media']['nodes']
    new = [n for n in nodes if n['id'] not in old_ids]
    if len(new) != 1:
        # media may lag; re-query
        time.sleep(3)
        p2 = get_product(p['id'])
        new = [n for n in p2['media']['nodes'] if n['id'] not in old_ids]
    if len(new) != 1:
        raise RuntimeError(f'expected 1 new media, got {len(new)}: {new}')
    print(f"  added media {new[0]['id']} url={(new[0].get('image') or {}).get('url')}")
    return new[0]['id']

def process(name, pid):
    p = get_product(pid)
    print(f"{name}: {p['title']} ({p['handle']}) status={p['status']} media={[m['alt'] for m in p['media']['nodes']]}")
    assert p['handle'] == MAP[name], (p['handle'], MAP[name])
    assert p['status'] == 'DRAFT', p['status']
    new_id = upload_and_add(p, name)
    # variant image + price
    variants = [{'id': v['id'], 'mediaId': new_id, 'price': '999.00', 'compareAtPrice': '1799.00'}
                for v in p['variants']['nodes']]
    r = run('graphql_mutation',
        'mutation($productId:ID!,$variants:[ProductVariantsBulkInput!]!){productVariantsBulkUpdate(productId:$productId,variants:$variants){productVariants{id price compareAtPrice media(first:5){nodes{id}}} userErrors{field message}}}',
        {'productId': pid, 'variants': variants})
    if user_errors(r, ['data', 'productVariantsBulkUpdate', 'userErrors']):
        raise RuntimeError('variant update userErrors')
    print(f"  variant(s) set to hero: {json.dumps(r['data']['productVariantsBulkUpdate']['productVariants'])}")
    # delete old hero mockup media (not new, not angled, not supplier)
    p = get_product(pid)
    old_heroes = [m['id'] for m in p['media']['nodes']
                  if 'hero mockup' in (m['alt'] or '') and m['id'] != new_id]
    if old_heroes:
        r = run('graphql_mutation',
            'mutation($fileIds:[ID!]!){fileDelete(fileIds:$fileIds){deletedFileIds userErrors{field message}}}',
            {'fileIds': old_heroes})
        if user_errors(r, ['data', 'fileDelete', 'userErrors']):
            raise RuntimeError('fileDelete userErrors')
        print(f"  deleted old hero media {r['data']['fileDelete']['deletedFileIds']}")
    else:
        print("  no old hero media to delete")
    # reorder: hero, angled, Front, Mockup, rest
    for attempt in range(6):
        p = get_product(pid)
        nodes = p['media']['nodes']
        if not any(m['id'] in old_heroes for m in nodes):
            break
        time.sleep(2)
    def rank(m):
        alt = m['alt'] or ''
        if m['id'] == new_id: return 0
        if 'angled mockup' in alt: return 1
        if alt.startswith('Front'): return 2
        if alt.startswith('Mockup'): return 3
        return 4
    ordered = sorted(nodes, key=rank)  # stable: keeps existing order within rank
    moves = [{'id': m['id'], 'newPosition': str(i)} for i, m in enumerate(ordered)]
    r = run('graphql_mutation',
        'mutation($id:ID!,$moves:[MoveInput!]!){productReorderMedia(id:$id,moves:$moves){job{id} mediaUserErrors{field message}}}',
        {'id': pid, 'moves': moves})
    if user_errors(r, ['data', 'productReorderMedia', 'mediaUserErrors']):
        raise RuntimeError('reorder userErrors')
    print(f"  reorder job {r['data']['productReorderMedia'].get('job')} order={[m['alt'] for m in ordered]}")
    return new_id

def verify(name, pid, new_id=None):
    for attempt in range(8):
        p = get_product(pid)
        nodes = p['media']['nodes']
        first = nodes[0] if nodes else None
        ok_first = first and 'hero mockup' in (first['alt'] or '') and (new_id is None or first['id'] == new_id)
        feat = p.get('featuredMedia')
        ok_feat = feat and first and feat['id'] == first['id']
        if ok_first and ok_feat:
            break
        time.sleep(2)
    nodes = p['media']['nodes']
    heroes = [m for m in nodes if 'hero mockup' in (m['alt'] or '')]
    checks = {
        'status_DRAFT': p['status'] == 'DRAFT',
        'single_hero': len(heroes) == 1,
        'hero_first': bool(nodes) and nodes[0]['id'] == heroes[0]['id'] if heroes else False,
        'featured_is_hero': bool(p.get('featuredMedia')) and bool(heroes) and p['featuredMedia']['id'] == heroes[0]['id'],
        'variant_is_hero': all([m['id'] for m in v['media']['nodes']] == [heroes[0]['id']]
                               for v in p['variants']['nodes']) if heroes else False,
        'price_999_1799': all(v['price'] == '999.00' and v['compareAtPrice'] == '1799.00'
                              for v in p['variants']['nodes']),
        'hero_v2_file': bool(heroes) and f'hero-{name}-v2' in ((heroes[0].get('image') or {}).get('url') or ''),
    }
    print(f"VERIFY {name}: {p['title']} id={pid.split('/')[-1]} handle={p['handle']} "
          f"media={[m['alt'] for m in nodes]} hero_id={heroes[0]['id'].split('/')[-1] if heroes else None} "
          f"checks={checks}")
    return p, checks

if __name__ == '__main__':
    only = sys.argv[1:] or list(MAP.keys())
    products = get_collection()
    by_handle = {p['handle']: p for p in products}
    print(f"collection products: {len(products)}")
    missing = [h for h in list(MAP.values()) + EXCLUDED if h not in by_handle]
    if missing:
        print('MISSING handles:', missing); sys.exit(1)
    results, failures = {}, {}
    for name in only:
        pid = by_handle[MAP[name]]['id']
        try:
            new_id = process(name, pid)
            p, checks = verify(name, pid, new_id)
            results[name] = {'title': p['title'], 'handle': p['handle'],
                             'product_id': pid.split('/')[-1], 'hero_media_id': new_id.split('/')[-1],
                             'media_alts': [m['alt'] for m in p['media']['nodes']], 'checks': checks}
            if not all(checks.values()):
                failures[name] = checks
        except Exception as e:
            failures[name] = repr(e)
            print(f"FAIL {name}: {e!r}")
    # excluded untouched check (status only, read-only)
    for h in EXCLUDED:
        p = get_product(by_handle[h]['id'])
        print(f"EXCLUDED {p['title']} id={p['id'].split('/')[-1]} handle={h} status={p['status']} "
              f"media={[m['alt'] for m in p['media']['nodes']]} "
              f"prices={[(v['price'], v['compareAtPrice']) for v in p['variants']['nodes']]}")
    print('RESULTS_JSON', json.dumps(results))
    print('FAILURES_JSON', json.dumps(failures))
    sys.exit(1 if failures else 0)
