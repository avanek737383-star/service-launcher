import json,pathlib
r=json.loads(pathlib.Path('registry.json').read_text())
assert len(r['services'])>=20
assert len({s['id'] for s in r['services']})==len(r['services'])
assert any(s['id']=='mars' and s['port']==8471 for s in r['services'])
print('ok',len(r['services']))
