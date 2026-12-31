from river import linear_model, preprocessing, metrics
model=preprocessing.StandardScaler() | linear_model.LinearRegression()
mae=metrics.MAE()
for i in range(200):
    x={"a":float(i%10),"b":float(i%3)}; y=2*x["a"]-x["b"]
    mae.update(y, model.predict_one(x)); model.learn_one(x,y)
assert mae.get() < 2.0, mae.get()
print("PASS river online MAE", round(float(mae.get()),3))
