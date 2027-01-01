"""Synthetic projection control for shared MDN import alias regression."""
from universe_rest import execute,ProviderError
a={'query':'Saturn'}
r=execute('wikidata.entity_search',a,fetch=lambda u,t:{'success':1,'search':[{'id':'Q193','label':'Saturn'}]})
assert r['records']['items'][0]['id']=='Q193'
# Exercise independent existing route without network. Use exact input and public-shaped synthetic response.
a={"name":"rake"}
r=execute("rubygems.latest",a,fetch=lambda *_:{"version":"13.3.0"})
assert r["records"]["version"]=="13.3.0"
# shared REST package route explicitly proves normal project remains global;
# wiki control is sufficient for the formerly shadowed function.
print('Fixture-based non-MDN public projection uses common project function; no network.')
