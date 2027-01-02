import importlib.metadata as md
from locust import HttpUser, task, between
from locust.env import Environment
class SmokeUser(HttpUser):
    host="http://127.0.0.1:9"
    wait_time=between(0.1,0.2)
    @task
    def noop(self): pass
env=Environment(user_classes=[SmokeUser])
assert env.user_classes==[SmokeUser]
print("PASS locust", md.version("locust"), "Environment user_classes", [c.__name__ for c in env.user_classes])
print("QUALIFICATION: offline user-class/Environment construction; no load test run, no network")
