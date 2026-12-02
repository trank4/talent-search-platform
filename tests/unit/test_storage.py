"""Exporter -> files -> JsonRepository round trip, on synthetic results."""

import json

import pandas as pd
import pytest

from resume_platform import pack_secret
from resume_platform.postprocess.features import FeatureBuilder
from resume_platform.storage.exporter import build_record, export
from resume_platform.storage.repository import SECRET_KEY, JsonRepository, PackedRepository, pack
from tests.synthetic import AS_OF, make_edu, make_job, make_result


@pytest.fixture
def records() -> list[dict]:
    ok = make_result(
        [make_job(start="Jan 2023", end="Present"), make_job(start="2019", end="2022")],
        education=[make_edu("bachelor"), make_edu("master", "Tech Institute")],
    )
    failed = make_result([])
    failed.data, failed.status, failed.error, failed.file = None, "error", "boom", "other.pdf"
    builder = FeatureBuilder(AS_OF)
    return [build_record(ok, builder), build_record(failed, builder)]


@pytest.fixture
def exported(records, tmp_path):
    return export(records, tmp_path)


def test_export_writes_all_four_files(exported):
    assert {p.name for p in exported.values()} == {
        "candidates.json",
        "candidates.csv",
        "experience.csv",
        "education.csv",
    }


def test_csvs_have_one_row_per_candidate_job_and_degree(exported):
    assert len(pd.read_csv(exported["candidates.csv"])) == 2
    assert len(pd.read_csv(exported["experience.csv"])) == 2
    assert len(pd.read_csv(exported["education.csv"])) == 2


def test_csv_list_columns_are_joined(exported):
    row = pd.read_csv(exported["candidates.csv"]).iloc[0]
    assert row["schools"] == "State University; Tech Institute"


def test_json_record_keeps_extract_jobs_and_meta(exported):
    rec = json.loads(exported["candidates.json"].read_text())[0]
    assert rec["extract"]["name"] == "Jane  Doe"
    assert rec["jobs_normalized"][0]["end"] == "present"
    assert rec["meta"]["prompt_version"] == "v2"


def test_repository_reads_the_export(exported):
    repo = JsonRepository(exported["candidates.json"])
    df = repo.candidates()
    assert len(df) == 2
    assert df.loc[0, "schools"] == ["State University", "Tech Institute"]  # lists stay lists
    assert set(repo.experience().columns) >= {"candidate_id", "firm", "years"}
    cid = df.loc[0, "candidate_id"]
    assert repo.get(cid)["features"]["candidate_id"] == cid


def test_repository_get_unknown_id_raises(exported):
    with pytest.raises(KeyError):
        JsonRepository(exported["candidates.json"]).get("nope")


def test_failed_parse_is_exported_as_needs_review(exported):
    df = JsonRepository(exported["candidates.json"]).candidates()
    assert df.loc[1, "needs_review"]
    assert df.loc[1, "source_file"] == "other.pdf"


def test_packed_repository_round_trips_the_export(exported):
    raw = exported["candidates.json"].read_bytes()
    packed = PackedRepository(pack(raw))
    assert packed.records == JsonRepository(exported["candidates.json"]).records


def test_pack_secret_writes_one_toml_line(exported, tmp_path):
    out = pack_secret.main(exported["candidates.json"], tmp_path / "secrets.toml")
    key, value = out.read_text().strip().split(" = ")
    assert key == SECRET_KEY
    assert PackedRepository(value.strip('"')).records
