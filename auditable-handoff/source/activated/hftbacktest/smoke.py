import hftbacktest as h
names=[n for n in dir(h) if not n.startswith("_")]
assert len(names)>5, names
print("PASS hftbacktest", getattr(h,"__version__","?"), names[:12])
