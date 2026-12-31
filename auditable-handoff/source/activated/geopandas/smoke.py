import importlib.metadata as md, geopandas as gpd
from shapely.geometry import Point
df=gpd.GeoDataFrame({"name":["a","b"]}, geometry=[Point(0,0),Point(1,1)], crs="EPSG:4326")
areas=df.geometry.buffer(0.1).area.tolist()
assert all(a>0 for a in areas), areas
print("PASS geopandas", md.version("geopandas"), "rows", len(df), "buffer areas", [round(a,5) for a in areas], "crs", str(df.crs))
print("QUALIFICATION: full offline GeoDataFrame geometry computation on synthetic points")
