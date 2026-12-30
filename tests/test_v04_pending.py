"""The comparison of the pending V0.3 conditions: a short arm is read against the same number of days of the base."""
from vits.experiments import pending_v03 as P


def test_a_life_read_until_a_day_has_nothing_after_it():
    r = {"marks": [{"day": 7.0}, {"day": 30.0}, {"day": 60.0}], "ties": {"a|b": {"history": [[1, "x"], [45, "y"]]}}, "deeds": [["flertar", "a", "b", "sim", 3], ["flertar", "a", "b", "sim", 50]],
         "courts": [[2, "a", "b"], [40, "a", "b"]], "known": [[5, "a"], [31, "a"]], "turns": [[1, "x"], [59, "x"]]}
    cut = P.until(r, 30)
    assert [m["day"] for m in cut["marks"]] == [7.0, 30.0] and [len(cut[k]) for k in ("deeds", "courts", "known", "turns")] == [1, 1, 1, 1]
    assert cut["ties"]["a|b"]["history"] == [[1, "x"]] and len(r["ties"]["a|b"]["history"]) == 2 and len(r["known"]) == 2
