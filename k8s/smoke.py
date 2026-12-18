"""Run inside the selected pod. Never print the key or the sample."""

import json
import os
import sys
import time
from urllib.error import URLError
from urllib.request import ProxyHandler, Request, build_opener

SAMPLE = {
    "HighBP": 0, "HighChol": 0, "CholCheck": 1, "BMI": 23, "Smoker": 0,
    "Stroke": 0, "HeartDiseaseorAttack": 0, "PhysActivity": 1, "Fruits": 1,
    "Veggies": 1, "HvyAlcoholConsump": 0, "AnyHealthcare": 1, "NoDocbcCost": 0,
    "GenHlth": 2, "MentHlth": 0, "PhysHlth": 0, "DiffWalk": 0, "Sex": 0,
    "Age": 5, "Education": 4, "Income": 6,
}


def check(version):
    opener = build_opener(ProxyHandler({}))

    def call(path, data=None):
        request = Request("http://diabetes-api:8000" + path, data=data)
        if path in ("/predict", "/model/info"):
            request.add_header("X-API-Key", os.environ["API_KEY"])
        if data:
            request.add_header("Content-Type", "application/json")
        with opener.open(request, timeout=5) as response:
            return json.load(response)

    # Service endpoints may propagate shortly after the rollout completes.
    for attempt in range(10):
        try:
            health = call("/health")
            break
        except (URLError, TimeoutError):
            if attempt == 9:
                raise
            time.sleep(1)

    if health.get("status") != "ok" or call("/ready").get("status") != "ready":
        raise ValueError("Probe failed")
    if call("/model/info").get("model_version") != version:
        raise ValueError("Wrong active model")
    result = call("/predict", json.dumps(SAMPLE).encode())
    if result.get("model_version") != version or result.get("prediction") not in (0, 1):
        raise ValueError("Unexpected prediction response")


if __name__ == "__main__":
    check(sys.argv[1])
