import pandas as pd
from statsforecast import StatsForecast
from statsforecast.models import Naive, SeasonalNaive
df=pd.DataFrame({"unique_id":["ES"]*24,"ds":pd.date_range("2026-01-01",periods=24,freq="h"),
                 "y":[100+ (i%4) for i in range(24)]})
sf=StatsForecast(models=[Naive(),SeasonalNaive(season_length=4)],freq="h")
fc=sf.forecast(df=df,h=4)
assert len(fc)==4 and fc["Naive"].notna().all()
print("PASS statsforecast", fc[["Naive","SeasonalNaive"]].values.tolist())
