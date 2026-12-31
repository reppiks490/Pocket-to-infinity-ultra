import os, tempfile, importlib.metadata as md
os.environ["MLFLOW_ALLOW_FILE_STORE"] = "true"
tmp = tempfile.mkdtemp(prefix="mlflow-smoke-")
import mlflow
from mlflow.tracking import MlflowClient
uri = "file://" + os.path.join(tmp, "mlruns")
mlflow.set_tracking_uri(uri)
mlflow.set_experiment("u3-synthetic")
with mlflow.start_run() as run:
    mlflow.log_param("alpha", "0.5")
    mlflow.log_metric("score", 0.875)
    run_id = run.info.run_id
client = MlflowClient(tracking_uri=uri)
got = client.get_run(run_id)
assert got.data.params.get("alpha") == "0.5", got.data.params
assert abs(got.data.metrics.get("score", -1) - 0.875) < 1e-9, got.data.metrics
print("PASS mlflow", md.version("mlflow"), "file-store tmp run", run_id,
      "param alpha=0.5 metric score", got.data.metrics["score"])
