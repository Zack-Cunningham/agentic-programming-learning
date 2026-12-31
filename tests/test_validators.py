from pathlib import Path

import pytest

from validator import SAMPLE_DATA, Finding, validate


@pytest.fixture
def synthetic_inputs(monkeypatch):
    directory = SAMPLE_DATA / "synthetic-tests"
    files = {
        "Model.xml": b'<Model><Asset id="A1" type="Road"/></Model>',
        "settings.json": b'{"allowed_asset_types": ["Road", "Bridge"]}',
        "mappings.json": b'{"default_type": "Road"}',
        "assets.csv": b"asset_id,type\nA1,Road\n",
        "lookup.csv": b"type,description\nRoad,Roadway\n",
    }

    def read_bytes(path):
        assert path.parent == directory
        if path.name not in files:
            raise FileNotFoundError(path)
        return files[path.name]

    monkeypatch.setattr(Path, "read_bytes", read_bytes)
    return directory, files


def test_selected_sample_data(selected_sample):
    choice, findings = selected_sample
    if findings:
        details = "\n".join(
            f"{finding.rule_id} | {finding.severity} | {finding.file} | {finding.message}"
            for finding in findings
        )
        pytest.fail(f"{choice} sample failed validation:\n{details}", pytrace=False)


def test_synthetic_sample_is_valid(synthetic_inputs):
    directory, _ = synthetic_inputs
    assert validate(directory) == []


def test_missing_xml_type_is_a_structural_error(synthetic_inputs):
    directory, files = synthetic_inputs
    files["Model.xml"] = b'<Model><Asset id="A1"/></Model>'
    assert validate(directory) == [
        Finding("RULE002", "high", "Model.xml", "Asset type attribute is missing")
    ]


@pytest.mark.parametrize(
    ("content", "message"),
    [
        (b'{"allowed_assettypes": ["Road"]}', "Missing required allowed_asset_types field"),
        (b'{"allowed_asset_types": "Road"}', "allowed_asset_types must be an array of nonblank strings"),
        (b'{"allowed_asset_types": ["Road", 1]}', "allowed_asset_types must be an array of nonblank strings"),
        (b'{"allowed_asset_types": [" "]}', "allowed_asset_types must be an array of nonblank strings"),
        (b"null", "Settings JSON must be an object"),
    ],
)
def test_invalid_settings_structure_is_rule003(synthetic_inputs, content, message):
    directory, files = synthetic_inputs
    files["settings.json"] = content
    assert validate(directory) == [Finding("RULE003", "high", "settings.json", message)]


@pytest.mark.parametrize(
    ("name", "content", "expected"),
    [
        ("Model.xml", b"<Model>", Finding("RULE002", "high", "Model.xml", "Malformed XML: no element found: line 1, column 7")),
        ("Model.xml", b'<?xml version="1.0" encoding="nonsense"?><Model/>', Finding("RULE002", "high", "Model.xml", "Malformed XML: unknown encoding: nonsense")),
        ("settings.json", b"{", Finding("RULE003", "high", "settings.json", "Malformed JSON: Expecting property name enclosed in double quotes: line 1 column 2 (char 1)")),
        ("mappings.json", b"NaN", Finding("RULE003", "high", "mappings.json", "Malformed JSON: Invalid JSON constant: NaN")),
        ("assets.csv", b"asset_id\nA1\n", Finding("RULE004", "medium", "assets.csv", "Missing CSV columns: type")),
        ("lookup.csv", b"type\nRoad\n", Finding("RULE004", "medium", "lookup.csv", "Missing CSV columns: description")),
        ("assets.csv", b"asset_id,type\nA1,Road\nA1,Road\n", Finding("RULE005", "medium", "assets.csv", "Duplicate asset ID: A1")),
        ("Model.xml", b'<Model><Asset id="A1" type="Road"/><Asset id="A1" type="Road"/></Model>', Finding("RULE005", "medium", "Model.xml", "Duplicate asset ID: A1")),
        ("assets.csv", b"asset_id,type\n,Road\n", Finding("RULE006", "medium", "assets.csv", "Asset ID is blank or missing")),
        ("Model.xml", b'<Model><Asset type="Road"/></Model>', Finding("RULE006", "medium", "Model.xml", "Asset ID is blank or missing")),
        ("assets.csv", b"asset_id,type\nA1,Unknown\n", Finding("RULE007", "medium", "assets.csv", "Unknown asset type: Unknown")),
        ("Model.xml", b'<Model><Asset id="A1" type="Unknown"/></Model>', Finding("RULE007", "medium", "Model.xml", "Unknown asset type: Unknown")),
        ("mappings.json", b'{"default_type": "Unknown"}', Finding("RULE008", "medium", "mappings.json", "Unknown default_type: Unknown")),
        ("mappings.json", b'{"defaulttype": "Road"}', Finding("RULE003", "high", "mappings.json", "Missing required default_type field")),
        ("mappings.json", b"null", Finding("RULE003", "high", "mappings.json", "Mapping JSON must be an object")),
        ("mappings.json", b'{"default_type": ""}', Finding("RULE008", "medium", "mappings.json", "default_type must be a nonblank string")),
        ("assets.csv", b"asset_id,type\nA2,Road\n", Finding("RULE009", "high", "Model.xml, assets.csv", "XML and CSV asset IDs do not match")),
        ("lookup.csv", b"type,description\nRoad,One\nRoad,Two\n", Finding("RULE010", "medium", "lookup.csv", "Duplicate lookup type: Road")),
        ("Model.xml", b"<Other/>", Finding("INPUT001", "high", "Model.xml", "Root element must be Model")),
        ("Model.xml", b"<Model><asset/></Model>", Finding("INPUT001", "high", "Model.xml", "Model may contain only Asset elements")),
        ("assets.csv", b"asset_id,type,type\nA1,Road,Road\n", Finding("INPUT001", "high", "assets.csv", "CSV contains duplicate column names")),
    ],
)
def test_invalid_inputs_produce_structured_findings(synthetic_inputs, name, content, expected):
    directory, files = synthetic_inputs
    files[name] = content
    assert expected in validate(directory)


@pytest.mark.parametrize("name", ["Model.xml", "settings.json", "mappings.json", "assets.csv", "lookup.csv"])
def test_missing_file_produces_finding(synthetic_inputs, name):
    directory, files = synthetic_inputs
    del files[name]
    assert Finding("RULE012", "low", name, "Input file is missing") in validate(directory)


@pytest.mark.parametrize("outside", [SAMPLE_DATA.parent / "outside", SAMPLE_DATA / ".." / "outside"])
def test_rejects_directory_outside_sample_data_without_reading(monkeypatch, outside):
    def reject_read(path):
        pytest.fail(f"Unexpected read: {path}")

    monkeypatch.setattr(Path, "read_bytes", reject_read)
    assert validate(outside) == [
        Finding("RULE011", "low", str(outside.resolve()), "Input path is outside sample-data")
    ]


def test_rejects_input_symlink_outside_sample_data_without_reading_target(synthetic_inputs, monkeypatch):
    directory, _ = synthetic_inputs
    real_resolve = Path.resolve
    outside = SAMPLE_DATA.parent / "outside.xml"

    def resolve(path, *args, **kwargs):
        if path == directory / "Model.xml":
            return outside
        return real_resolve(path, *args, **kwargs)

    monkeypatch.setattr(Path, "resolve", resolve)
    assert Finding("RULE011", "low", "Model.xml", "Input path is outside sample-data") in validate(directory)


def test_unreadable_input_produces_controlled_finding(synthetic_inputs, monkeypatch):
    directory, _ = synthetic_inputs
    read_bytes = Path.read_bytes

    def fail_read(path):
        if path.name == "settings.json":
            raise PermissionError("access denied")
        return read_bytes(path)

    monkeypatch.setattr(Path, "read_bytes", fail_read)
    assert Finding("INPUT001", "high", "settings.json", "Cannot read input file: access denied") in validate(directory)
