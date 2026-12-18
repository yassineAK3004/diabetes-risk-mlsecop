from src.monitoring.drift import decision, simulate


def test_simulation():
    assert simulate(0)["alert"] is False
    assert simulate() == {"simulated": True, "alert": True,
                          "drifted_columns": 1, "propose_retraining": False}


def test_proposal():
    for flags in ((False, True, True), (True, False, True), (True, True, False),
                  (True, True, "false"), (True, True, True)):
        result = decision(1, new=flags[0], labelled=flags[1], validated=flags[2])
        assert result["propose_retraining"] == (flags == (True, True, True))
    assert not decision(0, new=True, labelled=True, validated=True)["propose_retraining"]
