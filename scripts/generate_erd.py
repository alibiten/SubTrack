"""Build the physical Draw.io and SVG ERDs from live INFORMATION_SCHEMA."""
from collections import defaultdict
from html import escape
from pathlib import Path
import sys
from textwrap import wrap
from xml.etree.ElementTree import Element, SubElement, indent, tostring

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.database import read

WIDTH = 2230
HEIGHT = 1180
BOX = 434
LAYOUT = {
    "Users": (48, 170), "UserProfiles": (48, 475), "Categories": (48, 833),
    "UserSubscriptions": (595, 120), "SubscriptionPlans": (595, 485), "Services": (595, 798),
    "Payments": (1150, 110), "SubscriptionStatusHistory": (1150, 505),
    "Notifications": (1150, 762), "PaymentReceipts": (1705, 110), "ReceiptSequence": (1705, 505),
}
# Parent and child fractions identify connection ports on metadata-sized boxes.
ROUTES = {
    ("Users", "UserProfiles"): ("has profile", "bottom", 0.55, "top", 0.55, "one"),
    ("Categories", "Services"): ("groups", "right", 0.44, "left", 0.43, "many"),
    ("Services", "SubscriptionPlans"): ("offers", "top", 0.52, "bottom", 0.52, "many"),
    ("Users", "UserSubscriptions"): ("tracks", "right", 0.21, "left", 0.26, "many"),
    ("SubscriptionPlans", "UserSubscriptions"): ("is selected in", "top", 0.52, "bottom", 0.52, "many"),
    ("UserSubscriptions", "Payments"): ("incurs", "right", 0.18, "left", 0.20, "many"),
    ("UserSubscriptions", "SubscriptionStatusHistory"): ("records", "right", 0.42, "left", 0.26, "many"),
    ("UserSubscriptions", "Notifications"): ("schedules", "right", 0.68, "left", 0.28, "many"),
    ("Payments", "PaymentReceipts"): ("has receipt", "right", 0.22, "left", 0.34, "one"),
}
SIDES = {"left": (0, 0.5), "right": (1, 0.5), "top": (0.5, 0), "bottom": (0.5, 1)}


def write(root, filename):
    indent(root)
    (ROOT / "docs" / "erd" / filename).write_text(tostring(root, encoding="unicode") + "\n", encoding="utf-8")


def svg_text(parent, value, x, y, **attributes):
    SubElement(parent, "text", x=str(x), y=str(y), attrib=attributes).text = value


def marker(defs, marker_id, paths, circle=None):
    mark = SubElement(defs, "marker", id=marker_id, markerUnits="userSpaceOnUse",
                     markerWidth="30", markerHeight="20", refX="0", refY="10",
                     orient="auto-start-reverse", overflow="visible")
    SubElement(mark, "path", d=paths, fill="none", stroke="#286078", attrib={"stroke-width": "1.8"})
    if circle:
        SubElement(mark, "circle", cx=str(circle), cy="10", r="3.8", fill="#f7fbf9",
                   stroke="#286078", attrib={"stroke-width": "1.7"})


cols = read("""SELECT TABLE_NAME,COLUMN_NAME,COLUMN_TYPE,IS_NULLABLE,COLUMN_DEFAULT,EXTRA,COLLATION_NAME
               FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA=DATABASE()
               AND TABLE_NAME IN (SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES
                                  WHERE TABLE_SCHEMA=DATABASE() AND TABLE_TYPE='BASE TABLE')
               ORDER BY TABLE_NAME,ORDINAL_POSITION""")
actual_names = {name.lower(): name for name in LAYOUT}
assert {row["TABLE_NAME"].lower() for row in cols} == actual_names.keys()
key_rows = read("""SELECT TABLE_NAME,CONSTRAINT_NAME,COLUMN_NAME,REFERENCED_TABLE_NAME
                   FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE WHERE TABLE_SCHEMA=DATABASE()
                   ORDER BY TABLE_NAME,CONSTRAINT_NAME,ORDINAL_POSITION""")
constraints = read("""SELECT tc.TABLE_NAME,cc.CHECK_CLAUSE FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS tc
                      JOIN INFORMATION_SCHEMA.CHECK_CONSTRAINTS cc
                        ON cc.CONSTRAINT_SCHEMA=tc.CONSTRAINT_SCHEMA AND cc.CONSTRAINT_NAME=tc.CONSTRAINT_NAME
                      WHERE tc.TABLE_SCHEMA=DATABASE() AND tc.CONSTRAINT_TYPE='CHECK'
                      ORDER BY tc.TABLE_NAME,tc.CONSTRAINT_NAME""")
foreign = read("""SELECT TABLE_NAME,REFERENCED_TABLE_NAME,DELETE_RULE
                  FROM INFORMATION_SCHEMA.REFERENTIAL_CONSTRAINTS WHERE CONSTRAINT_SCHEMA=DATABASE()""")
keys = defaultdict(list)
fks = defaultdict(set)
for row in key_rows:
    table = actual_names[row["TABLE_NAME"].lower()]
    if row["REFERENCED_TABLE_NAME"]:
        fks[table].add(row["COLUMN_NAME"])
    else:
        keys[(table, row["CONSTRAINT_NAME"])].append(row["COLUMN_NAME"])
relation_rules = {(actual_names[row["REFERENCED_TABLE_NAME"].lower()],
                   actual_names[row["TABLE_NAME"].lower()]): row["DELETE_RULE"] for row in foreign}
assert relation_rules.keys() == ROUTES.keys()

lines = defaultdict(list)
for row in cols:
    table = actual_names[row["TABLE_NAME"].lower()]
    col = row["COLUMN_NAME"]
    flags = []
    if col in keys[(table, "PRIMARY")]:
        flags.append("PK")
    if col in fks[table]:
        flags.append("FK")
    prefix = "/".join(flags) + "  " if flags else ""
    datatype = row["COLUMN_TYPE"]
    null = "NULL" if row["IS_NULLABLE"] == "YES" else "NOT NULL"
    extra = " AUTO_INCREMENT" if "auto_increment" in row["EXTRA"] else ""
    value = row["COLUMN_DEFAULT"]
    default = f" DEFAULT {value}" if value is not None else ""
    collation = row["COLLATION_NAME"]
    collate = f" COLLATE {collation}" if collation in ("ascii_bin", "utf8mb4_0900_bin") else ""
    lines[table] += wrap(f"{prefix}{col}  {datatype} {null}{extra}{default}{collate}", width=56,
                         subsequent_indent="    ")
for (table, key), fields in keys.items():
    if key != "PRIMARY":
        lines[table] += wrap(f"UNIQUE ({', '.join(fields)})", width=56, subsequent_indent="    ")
for row in constraints:
    table = actual_names[row["TABLE_NAME"].lower()]
    clause = row["CHECK_CLAUSE"].replace("`", "").replace("\\'", "'")
    for prefix in ("_ascii", "_utf8mb4", "_utf8mb3"):
        clause = clause.replace(prefix + "'", "'")
    clause = clause.replace(",", ", ")
    lines[table] += wrap("CHECK " + clause, width=56, subsequent_indent="    ", break_on_hyphens=False)

svg = Element("svg", xmlns="http://www.w3.org/2000/svg", width=str(WIDTH), height=str(HEIGHT),
              viewBox=f"0 0 {WIDTH} {HEIGHT}", role="img", attrib={"aria-labelledby": "erd-title"})
SubElement(svg, "title", id="erd-title").text = "SubTrack MySQL physical Crow's Foot ERD"
defs = SubElement(svg, "defs")
marker(defs, "exact", "M-9 3V17 M-15 3V17")
marker(defs, "optional-one", "M-10 3V17", -20)
marker(defs, "optional-many", "M-12 10L-1 3 M-12 10L-1 17", -21)
SubElement(svg, "rect", width="100%", height="100%", fill="#f7fbf9")
svg_text(svg, "SubTrack", 48, 61, fill="#133e4b", style="font:700 35px Arial")
svg_text(svg, "PHYSICAL CROW’S FOOT ERD  /  MYSQL 8.4  /  SQUAD 16", 48, 91,
         fill="#286078", style="font:700 15px Arial;letter-spacing:2px")
boxes = {table: (*LAYOUT[table], BOX, 50 + 16*len(lines[table])) for table in LAYOUT}

mx = Element("mxfile", host="app.diagrams.net")
diag = SubElement(mx, "diagram", id="physical", name="SubTrack physical ERD")
graph = SubElement(diag, "mxGraphModel", grid="1", page="1", pageWidth=str(WIDTH), pageHeight=str(HEIGHT))
cells = SubElement(graph, "root")
SubElement(cells, "mxCell", id="0")
SubElement(cells, "mxCell", id="1", parent="0")


def drawio_box(cell_id, value, x, y, width, height, style):
    cell = SubElement(cells, "mxCell", id=cell_id, value=value, style=style, vertex="1", parent="1")
    SubElement(cell, "mxGeometry", x=str(x), y=str(y), width=str(width), height=str(height),
               attrib={"as": "geometry"})


def port(table, side, fraction):
    x, y, w, h = boxes[table]
    rx, ry = SIDES[side]
    rx, ry = (fraction, ry) if side in ("top", "bottom") else (rx, fraction)
    return round(x + rx*w), round(y + ry*h), rx, ry


for i, ((parent, child), (verb, from_side, from_offset, to_side, to_offset, cardinality)) in enumerate(ROUTES.items()):
    x1, y1, rx1, ry1 = port(parent, from_side, from_offset)
    x2, y2, rx2, ry2 = port(child, to_side, to_offset)
    if from_side in ("left", "right"):
        mid = x1 + 37 + (i % 3)*12
        if parent == "UserSubscriptions":
            mid = x1 + {"Payments": 72, "SubscriptionStatusHistory": 54, "Notifications": 36}[child]
        points = [(x1, y1), (mid, y1), (mid, y2), (x2, y2)]
        lx, ly = ((x1+x2)//2, min(y1,y2)-12) if abs(y1-y2)<25 else ((mid+x2)//2, y2-12)
    else:
        mid = (y1+y2)//2
        points = [(x1, y1), (x1, mid), (x2, mid), (x2, y2)]
        lx, ly = x1+54, mid
    points = list(dict.fromkeys(points))
    end = "optional-one" if cardinality == "one" else "optional-many"
    SubElement(svg, "polyline", points=" ".join(f"{x},{y}" for x,y in points),
               fill="none", stroke="#286078", attrib={"stroke-width": "1.8",
               "marker-start": "url(#exact)", "marker-end": f"url(#{end})"})
    svg_text(svg, verb, lx, ly, fill="#133e4b", style="font:700 12px Arial", **{"text-anchor": "middle"})
    arrow = "ERzeroToOne" if cardinality == "one" else "ERzeroToMany"
    edge = SubElement(cells, "mxCell", id=f"fk{i}", value=verb, parent="1", source=parent,
                      target=child, edge="1", style=(
                        f"edgeStyle=orthogonalEdgeStyle;html=1;rounded=0;startArrow=ERmandOne;endArrow={arrow};"
                        f"strokeColor=#286078;labelBackgroundColor=#f7fbf9;exitX={rx1};exitY={ry1};"
                        f"entryX={rx2};entryY={ry2};"))
    geometry = SubElement(edge, "mxGeometry", relative="1", attrib={"as": "geometry"})
    array = SubElement(geometry, "Array", attrib={"as": "points"})
    for x, y in points[1:-1]:
        SubElement(array, "mxPoint", x=str(x), y=str(y))

for table, (x,y,w,h) in boxes.items():
    SubElement(svg, "rect", x=str(x), y=str(y), width=str(w), height=str(h), rx="7",
               fill="#ffffff", stroke="#90aeb0")
    SubElement(svg, "path", d=f"M{x+7} {y} H{x+w-7} Q{x+w} {y} {x+w} {y+7} V{y+33} H{x} V{y+7} Q{x} {y} {x+7} {y}Z",
               fill="#133e4b")
    svg_text(svg, table, x+14, y+22, fill="#ffffff", style="font:700 16px Arial")
    for j, line in enumerate(lines[table]):
        svg_text(svg, line, x+14, y+51+16*j, fill="#183640", style="font:12px Consolas, monospace",
                 **{"xml:space": "preserve"})
    html = (f'<div style="font-size:16px;font-weight:bold;background:#133e4b;color:white;padding:7px">{table}</div>'
            + '<div style="font-family:Consolas,monospace;font-size:12px;padding:8px;white-space:pre">'
            + "<br/>".join(escape(line).replace(" ", "&nbsp;") for line in lines[table]) + "</div>")
    drawio_box(table, html, x, y, w, h,
               "rounded=1;html=1;fillColor=#ffffff;strokeColor=#90aeb0;verticalAlign=top;align=left;spacing=0;")

notes = [
    "|| exactly one     ○| zero or one     ○< zero or many     /     PK primary key     /     FK foreign key",
    "All FKs RESTRICT deletion except Users → UserProfiles (CASCADE). Application registration creates one mandatory profile per user.",
    "Users ↔ SubscriptionPlans (M:N) resolves through UserSubscriptions. Application creates its first status atomically.",
    "ReceiptSequence is a singleton locked when issuing a receipt. There is no FK between the counter and the ledger.",
    "All tables use InnoDB. Schema defaults to utf8mb4. Stored application timestamps and spending windows use UTC.",
]
for i, note in enumerate(notes):
    svg_text(svg, note, 48, 1040+24*i, fill="#286078", style="font:15px Arial")
drawio_box("heading", "<b>SubTrack · Physical Crow’s Foot ERD · MySQL 8.4</b>", 48, 25, 1730, 66,
           "text;html=1;fontSize=25;align=left;fillColor=none;strokeColor=none;")
drawio_box("legend", "<br/>".join(escape(note) for note in notes), 48, 1015, 1900, 135,
           "text;html=1;fontSize=15;align=left;fillColor=none;strokeColor=none;")
write(svg, "SubTrack-physical.svg")
write(mx, "SubTrack-physical.drawio")
assert all(parent == "Users" and child == "UserProfiles" or rule == "RESTRICT"
           for (parent, child), rule in relation_rules.items())
assert relation_rules[("Users", "UserProfiles")] == "CASCADE"
print(f"Metadata validated: {len(boxes)} tables, {len(cols)} columns, {len(relation_rules)} FKs, "
      f"{sum(1 for _, name in keys if name != 'PRIMARY')} UNIQUE constraints, {len(constraints)} CHECK constraints.")
