"""Synthetic demo. Never export Evidently's detailed snapshot."""
import json
import os


def decision(count, *, new=False, labelled=False, validated=False):
    alert = count > 0
    return {"simulated": True, "drifted_columns": count, "alert": alert,
            "propose_retraining": alert and all(x is True for x in (new, labelled, validated))}


def simulate(shift=10):
    os.environ["DO_NOT_TRACK"] = "1"
    import pandas as pd
    from evidently import Report
    from evidently.metrics import DriftedColumnsCount

    reference = pd.DataFrame({"BMI": [20.0 + i / 20 for i in range(200)]})
    snapshot = Report([DriftedColumnsCount()]).run(
        reference_data=reference, current_data=reference + shift)
    return decision(int(snapshot.dict()["metrics"][0]["value"]["count"]))


if __name__ == "__main__":
    print(json.dumps(simulate()))
