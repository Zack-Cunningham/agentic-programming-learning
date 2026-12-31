"""Validate synthetic configuration files without modifying them."""

import csv
import io
import json
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path


SAMPLE_DATA = Path(__file__).resolve().parent / "sample-data"


@dataclass(frozen=True)
class Finding:
    rule_id: str
    severity: str
    file: str
    message: str


def validate(directory: str | Path = SAMPLE_DATA / "valid") -> list[Finding]:
    """Return findings for a configuration directory within sample-data."""
    findings: list[Finding] = []
    root = SAMPLE_DATA

    def report(rule_id: str, severity: str, name: str, message: str) -> None:
        findings.append(Finding(rule_id, severity, name, message))

    try:
        if root.resolve() != root:
            report("RULE011", "low", str(root), "sample-data must not be a symlink")
            return findings
        directory = Path(directory).resolve()
    except (OSError, RuntimeError) as exc:
        report("INPUT001", "high", str(directory), f"Cannot resolve input path: {exc}")
        return findings
    if not directory.is_relative_to(root):
        report("RULE011", "low", str(directory), "Input path is outside sample-data")
        return findings

    def read(name: str) -> bytes | None:
        path = directory / name
        try:
            resolved = path.resolve()
            if not resolved.is_relative_to(root):
                report("RULE011", "low", name, "Input path is outside sample-data")
                return None
            return resolved.read_bytes()
        except FileNotFoundError:
            report("RULE012", "low", name, "Input file is missing")
        except (OSError, RuntimeError) as exc:
            report("INPUT001", "high", name, f"Cannot read input file: {exc}")
        return None

    invalid_json = object()

    def read_json(name: str) -> object:
        content = read(name)
        if content is None:
            return invalid_json
        try:
            def reject_constant(value: str) -> None:
                raise ValueError(f"Invalid JSON constant: {value}")

            return json.loads(content, parse_constant=reject_constant)
        except (ValueError, UnicodeDecodeError) as exc:
            report("RULE003", "high", name, f"Malformed JSON: {exc}")
            return invalid_json

    def read_csv(name: str, required: set[str]) -> list[dict[str, str]] | None:
        content = read(name)
        if content is None:
            return None
        try:
            reader = csv.DictReader(io.StringIO(content.decode("utf-8-sig"), newline=""), strict=True)
            fields = reader.fieldnames or []
            if len(fields) != len(set(fields)):
                report("INPUT001", "high", name, "CSV contains duplicate column names")
                return None
            missing = required - set(fields)
            if missing:
                report("RULE004", "medium", name, f"Missing CSV columns: {', '.join(sorted(missing))}")
                return None
            rows = []
            for row in reader:
                if None in row or any(value is None for value in row.values()):
                    report("INPUT001", "high", name, "CSV row does not match its header")
                    return None
                rows.append(row)
            return rows
        except (UnicodeDecodeError, csv.Error) as exc:
            report("INPUT001", "high", name, f"Invalid CSV: {exc}")
            return None

    xml_content = read("Model.xml")
    model = None
    if xml_content is not None:
        try:
            model = ET.fromstring(xml_content)
        except (ET.ParseError, ValueError, LookupError) as exc:
            report("RULE002", "high", "Model.xml", f"Malformed XML: {exc}")
    if model is not None and model.tag != "Model":
        report("INPUT001", "high", "Model.xml", "Root element must be Model")
        model = None
    elif model is not None and any(child.tag != "Asset" for child in model):
        report("INPUT001", "high", "Model.xml", "Model may contain only Asset elements")
        model = None

    settings = read_json("settings.json")
    allowed = None
    if settings is not invalid_json:
        if not isinstance(settings, dict):
            report("RULE003", "high", "settings.json", "Settings JSON must be an object")
        elif "allowed_asset_types" not in settings:
            report("RULE003", "high", "settings.json", "Missing required allowed_asset_types field")
        elif (
            isinstance(settings["allowed_asset_types"], list)
            and all(isinstance(item, str) and item.strip() for item in settings["allowed_asset_types"])
        ):
            allowed = set(settings["allowed_asset_types"])
        else:
            report("RULE003", "high", "settings.json", "allowed_asset_types must be an array of nonblank strings")

    mappings = read_json("mappings.json")
    if mappings is not invalid_json:
        if not isinstance(mappings, dict):
            report("RULE003", "high", "mappings.json", "Mapping JSON must be an object")
        elif "default_type" not in mappings:
            report("RULE003", "high", "mappings.json", "Missing required default_type field")
        else:
            default = mappings["default_type"]
            if not isinstance(default, str) or not default.strip():
                report("RULE008", "medium", "mappings.json", "default_type must be a nonblank string")
            elif allowed is not None and default not in allowed:
                report("RULE008", "medium", "mappings.json", f"Unknown default_type: {default}")

    assets = read_csv("assets.csv", {"asset_id", "type"})
    lookup = read_csv("lookup.csv", {"type", "description"})

    def check_assets(rows: list[tuple[str | None, str | None]], name: str) -> set[str]:
        identifiers: set[str] = set()
        for asset_id, asset_type in rows:
            if not isinstance(asset_id, str) or not asset_id.strip():
                report("RULE006", "medium", name, "Asset ID is blank or missing")
            elif asset_id in identifiers:
                report("RULE005", "medium", name, f"Duplicate asset ID: {asset_id}")
            else:
                identifiers.add(asset_id)
            if asset_type is None and name == "Model.xml":
                report("RULE002", "high", name, "Asset type attribute is missing")
            elif not isinstance(asset_type, str) or not asset_type.strip():
                report("RULE007", "medium", name, "Asset type is blank or missing")
            elif allowed is not None and asset_type not in allowed:
                report("RULE007", "medium", name, f"Unknown asset type: {asset_type}")
        return identifiers

    xml_ids = None
    if model is not None:
        xml_ids = check_assets([(asset.get("id"), asset.get("type")) for asset in model.findall("Asset")], "Model.xml")
    csv_ids = None
    if assets is not None:
        csv_ids = check_assets([(row["asset_id"], row["type"]) for row in assets], "assets.csv")
    if xml_ids is not None and csv_ids is not None and xml_ids != csv_ids:
        report("RULE009", "high", "Model.xml, assets.csv", "XML and CSV asset IDs do not match")

    if lookup is not None:
        seen: set[str] = set()
        for row in lookup:
            asset_type = row["type"]
            if not asset_type.strip():
                report("INPUT001", "high", "lookup.csv", "Lookup type is blank")
            elif asset_type in seen:
                report("RULE010", "medium", "lookup.csv", f"Duplicate lookup type: {asset_type}")
            else:
                seen.add(asset_type)

    return findings