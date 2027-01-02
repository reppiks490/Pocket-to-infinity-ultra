import importlib.metadata as md
import astropy.units as u
from astropy.coordinates import SkyCoord
d=(1*u.pc).to(u.lyr)
c1=SkyCoord(ra=0*u.deg, dec=0*u.deg); c2=SkyCoord(ra=1*u.deg, dec=0*u.deg)
sep=c1.separation(c2).deg
assert abs(float(d.value)-3.26156)<0.01 and abs(sep-1.0)<1e-6, (d,sep)
print("PASS astropy", md.version("astropy"), "1pc=", d, "separation_deg", sep)
print("QUALIFICATION: full offline units/coordinate computation")
