"""Compare release metadata and verify the checked-in physical ERD."""
import argparse
from collections import defaultdict
import configparser
from pathlib import Path
import re
from xml.etree.ElementTree import parse

import mysql.connector

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--admin-config", required=True)
parser.add_argument("--schema", required=True, help="Existing disposable test schema")
parser.add_argument("--compare-schema", default="subtrack")
args = parser.parse_args()
if not re.fullmatch(r"subtrack_(?:test|workbench)_[0-9a-f]+", args.schema):
    parser.error("Select a disposable schema.")
config = configparser.ConfigParser(interpolation=None)
with open(args.admin_config, encoding="utf-8") as options:
    config.read_file(options)
credentials = config["client"]


def rows(cursor, query, *parameters):
    cursor.execute(query, parameters)
    return cursor.fetchall()


def metadata(cursor, schema):
    queries = {
        "tables": """SELECT TABLE_NAME,TABLE_TYPE,ENGINE,TABLE_COLLATION FROM information_schema.TABLES
                     WHERE TABLE_SCHEMA=%s ORDER BY TABLE_NAME""",
        "columns": """SELECT TABLE_NAME,COLUMN_NAME,COLUMN_TYPE,IS_NULLABLE,COLUMN_DEFAULT,EXTRA,COLLATION_NAME
                      FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=%s ORDER BY TABLE_NAME,ORDINAL_POSITION""",
        "keys": """SELECT TABLE_NAME,CONSTRAINT_NAME,COLUMN_NAME,REFERENCED_TABLE_NAME,REFERENCED_COLUMN_NAME
                   FROM information_schema.KEY_COLUMN_USAGE WHERE TABLE_SCHEMA=%s
                   ORDER BY TABLE_NAME,CONSTRAINT_NAME,ORDINAL_POSITION""",
        "checks": """SELECT tc.TABLE_NAME,cc.CONSTRAINT_NAME,cc.CHECK_CLAUSE,tc.ENFORCED
                     FROM information_schema.CHECK_CONSTRAINTS cc JOIN information_schema.TABLE_CONSTRAINTS tc
                     ON tc.CONSTRAINT_SCHEMA=cc.CONSTRAINT_SCHEMA AND tc.CONSTRAINT_NAME=cc.CONSTRAINT_NAME
                     WHERE cc.CONSTRAINT_SCHEMA=%s ORDER BY tc.TABLE_NAME,cc.CONSTRAINT_NAME""",
        "indexes": """SELECT TABLE_NAME,INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME,COLLATION
                      FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=%s
                      ORDER BY TABLE_NAME,INDEX_NAME,SEQ_IN_INDEX""",
        "actions": """SELECT TABLE_NAME,REFERENCED_TABLE_NAME,DELETE_RULE,UPDATE_RULE
                      FROM information_schema.REFERENTIAL_CONSTRAINTS WHERE CONSTRAINT_SCHEMA=%s
                      ORDER BY TABLE_NAME,CONSTRAINT_NAME""",
        "views": """SELECT TABLE_NAME,VIEW_DEFINITION,SECURITY_TYPE FROM information_schema.VIEWS
                    WHERE TABLE_SCHEMA=%s ORDER BY TABLE_NAME""",
        "triggers": """SELECT TRIGGER_NAME,EVENT_MANIPULATION,EVENT_OBJECT_TABLE,ACTION_TIMING,ACTION_STATEMENT
                       FROM information_schema.TRIGGERS WHERE TRIGGER_SCHEMA=%s ORDER BY TRIGGER_NAME""",
    }
    # MySQL can serialize the ASCII-only currency regex with either introducer
    # after ALTER TABLE. Its explicit case-match flag and pattern are identical.
    def comparable(value):
        if not isinstance(value, str):
            return value
        return value.replace(f"`{schema}`.", "`SCHEMA`.").replace(
            "_ascii\\'^[A-Z]{3}$", "_utf8mb4\\'^[A-Z]{3}$")

    return {name: [tuple(comparable(value)
                         for value in row) for row in rows(cursor, query, schema)]
            for name, query in queries.items()}


def verify_diagrams(snapshot):
    tables = {table.lower() for table, kind, _, _ in snapshot["tables"] if kind == "BASE TABLE"}
    columns = {(table.lower(), column.lower()): nullable for table, column, _, nullable, *_ in snapshot["columns"]}
    for absent in (("notifications", "scheduled_at"), ("usersubscriptions", "status"),
                   ("usersubscriptions", "is_unused"), ("subscriptionstatushistory", "old_status"),
                   ("notifications", "notification_type")):
        assert absent not in columns
    assert ("usersubscriptions", "marked_as_unused") in columns
    assert ("v_reminder_schedule", "scheduled_at") in columns
    assert ("v_current_subscription_status", "current_status") in columns

    unique = defaultdict(set)
    for table, index, non_unique, _, column, _ in snapshot["indexes"]:
        if not non_unique:
            unique[(table.lower(), index)].add(column.lower())
    erd = ROOT / "docs" / "erd"
    drawio = parse(erd / "SubTrack-physical.drawio")
    svg = parse(erd / "SubTrack-physical.svg")
    ns = {"svg": "http://www.w3.org/2000/svg"}
    labels = {node.text for node in svg.findall(".//svg:text", ns)}
    vertices = {node.attrib["id"].lower() for node in drawio.findall(".//mxCell[@vertex='1']")}
    assert vertices - {"heading", "legend"} == tables
    edges = {(edge.attrib["source"].lower(), edge.attrib["target"].lower()): edge.attrib
             for edge in drawio.findall(".//mxCell[@edge='1']")}
    fks = sorted((parent.lower(), child.lower(), column.lower(), referenced_column.lower())
                 for child, _, column, parent, referenced_column in snapshot["keys"] if parent)
    assert len(edges) == len(fks) == 9
    svg_edges = svg.findall(".//svg:polyline", ns)
    assert len(svg_edges) == len(fks)
    for parent, child, column, referenced_column in fks:
        assert columns[(child, column)] == "NO"
        optional_one = any(owner == child and key == {column} for (owner, _), key in unique.items())
        edge = edges[parent, child]
        assert edge["value"] and edge["value"] in labels
        assert "startArrow=ERmandOne;" in edge["style"]
        assert f'endArrow=ERzeroTo{"One" if optional_one else "Many"};' in edge["style"]
        print(f"{parent}.{referenced_column} [1] --{edge['value']}-- "
              f"{child}.{column} [0..{'1' if optional_one else 'N'}]")
    assert unique[("userprofiles", "PRIMARY")] == {"user_id"}
    assert sum(edge.attrib["marker-end"] == "url(#optional-one)" for edge in svg_edges) == 2
    assert all(edge.attrib["marker-start"] == "url(#exact)" for edge in svg_edges)
    assert all(check[-1] == "YES" for check in snapshot["checks"])
    print("PASS mechanics: labelled mandatory FKs, derived cardinalities, enforced CHECKs, "
          "removed base attributes, and derived View columns")


with mysql.connector.connect(
    host=credentials.get("host", "127.0.0.1"), port=credentials.getint("port", 3306),
    user=credentials["user"], password=credentials["password"], database=args.schema,
    time_zone="+00:00",
) as connection, connection.cursor(buffered=True) as cursor:
    live = metadata(cursor, args.compare_schema)
    fresh = metadata(cursor, args.schema)
    for kind in live:
        assert live[kind] and live[kind] == fresh[kind], f"Live vs packaged DDL drift: {kind}"
    print(f"PASS {args.compare_schema} matches packaged DDL instantiated in {args.schema}:")
    print(", ".join(f"{kind}={len(records)}" for kind, records in live.items()))
    verify_diagrams(live)
