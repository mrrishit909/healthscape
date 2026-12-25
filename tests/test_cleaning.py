import pytest

pytestmark = pytest.mark.slow


def test_ledger_accounts_every_drop(ledger):
    for s in ledger:
        assert s["rows_in"] - s["rows_out"] == s["dropped"] >= 0
    places = next(s for s in ledger if s["step"] == "places_typed")
    assert places["suppressed_rows"] == 66 and places["suppressed_locations"] == ["48301"] and places["counties"] == 3144
    assert places["rows_by_type"]["crude"] == places["rows_by_type"]["age_adjusted"]


def test_pos_scope_accounting(ledger):
    p = next(s for s in ledger if s["step"] == "pos_scope")["pos_ledger"]
    assert p["active_hospitals"] == p["in_scope_hospitals"] + p["excluded_foreign"] + p["excluded_territories"]
    assert p["assigned_to_county_hospitals"] + p["unassigned_hospitals"] == p["in_scope_hospitals"]
    assert sum(r["beds"] for r in p["unassigned_reasons"]) == p["unassigned_beds"]
    assert p["excluded_foreign"] > 0 and p["unassigned_reasons"][0]["hospitals"] == 47


def test_manifest_hashes_match_raw():
    import hashlib, json
    from pipelines.common import MANIFEST, ROOT
    files = json.loads(MANIFEST.read_text())["files"]
    if not any((ROOT / f["path"]).exists() for f in files):
        pytest.skip("data/raw is gitignored; fetch it with the pipeline to run this test")  # a partial set still fails
    for f in files:
        assert hashlib.sha256((ROOT / f["path"]).read_bytes()).hexdigest() == f["sha256"], f["id"]
