import re, json, sqlite3, collections, datetime
base="/home/hatch/workspace/pocket-to-infinity"
h=open(f"{base}/ultra/composio-scratch/toolkits.html",encoding='utf-8',errors='ignore').read()
s=h.replace('\\\\"','\\"').replace('\\"','"')
i=s.find('"initialToolkits":[')+len('"initialToolkits":')
arr,_=json.JSONDecoder().raw_decode(s[i:])
i2=s.find('"instantSlugs":[')+len('"instantSlugs":')
instant,_=json.JSONDecoder().raw_decode(s[i2:])
instant=set(instant)
txt=open(f"{base}/ultra/composio-scratch/llms-full.txt").read().split('## Toolkit details')[1]
llms={m[1] for m in re.findall(r'^- \[(.+?)\]\(https://composio\.dev/toolkits/([a-z0-9_]+)\):',txt,re.M)}

def norm(x): return re.sub(r'[^a-z0-9]','',(x or '').lower())
con=sqlite3.connect(f"file:{base}/index/catalog.sqlite?mode=ro",uri=True)
pocket={}
for idx,kind,name in con.execute("select idx,kind,name from records"):
    for cand in [name, name.rsplit('/',1)[-1] if name else '']:
        n=norm(cand)
        if n and n not in pocket: pocket[n]={"idx":idx,"kind":kind,"name":name,"via":"records"}
for idx,kind,name in con.execute("select idx,kind,name from invoke_registry"):
    for cand in [name, name.rsplit('/',1)[-1] if name else '']:
        n=norm(cand)
        if n and n not in pocket: pocket[n]={"idx":idx,"kind":kind,"name":name,"via":"invoke_registry"}

out=[]
for a in sorted(arr,key=lambda x:x['slug']):
    match=None
    for cand in [a['name'], a['slug']]:
        if norm(cand) in pocket:
            match=pocket[norm(cand)]; break
    auths=[m['method_type'] for m in a.get('authentication_methods') or []]
    desc=re.sub(r'\s+',' ',(a.get('short_description') or '').replace('\\n',' ')).strip()
    out.append({
        "name":a['name'],"slug":a['slug'],
        "category":(a.get('categories') or [None])[0],
        "categories":a.get('categories') or [],
        "description":desc,
        "source_url":f"https://composio.dev/toolkits/{a['slug']}",
        "auth_type":auths[0] if auths else None,
        "auth_types":auths,
        "is_composio_managed":bool(a.get('is_composio_managed')),
        "instant":a['slug'] in instant,
        "in_llms_full_public_nonduplicate":a['slug'] in llms,
        "already_in_pocket":match is not None,
        "pocket_match":match,
    })
with open(f"{base}/ultra/composio-toolkits-manifest.json","w") as f:
    json.dump(out,f,indent=1,ensure_ascii=False)
print("total",len(out),"unique slugs",len({o['slug'] for o in out}))
print("already_in_pocket",sum(o['already_in_pocket'] for o in out),"new",sum(not o['already_in_pocket'] for o in out))
print("instant",sum(o['instant'] for o in out),"managed",sum(o['is_composio_managed'] for o in out),"llms",sum(o['in_llms_full_public_nonduplicate'] for o in out))
auth=collections.Counter(); primary=collections.Counter()
for o in out:
    for t in o['auth_types']: auth[t]+=1
    primary[o['auth_type']]+=1
print("auth all-methods",dict(auth)); print("auth primary",dict(primary))
print("multi-auth",sum(len(o['auth_types'])>1 for o in out))
cats=collections.Counter(o['category'] for o in out); print("categories",cats.most_common())
print("sample matches",[o for o in out if o['already_in_pocket']][:10])
