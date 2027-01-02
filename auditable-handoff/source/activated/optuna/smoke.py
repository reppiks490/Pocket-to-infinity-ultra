import optuna
optuna.logging.set_verbosity(optuna.logging.WARNING)
st=optuna.create_study(direction="minimize")
st.optimize(lambda t:(t.suggest_float("x",-5,5)-2)**2, n_trials=30)
assert st.best_value < 1.0, st.best_value
print("PASS optuna", optuna.__version__, round(st.best_value,4), st.best_params)
