"""Versioned exact decimal enclosure with lossless count transport."""
import enclosure
from exact_count import encode
def evaluate(o):
 r=enclosure.evaluate(o)
 r["grid_points"]=encode(r["grid_points"])
 r["schema_version"]=2
 return r
