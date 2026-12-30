"""Compare the RTQI Altium source with its KiCad conversion.

Run with Python 3 and the olefile and sexpdata packages. The optional --netlist
argument takes a KiCad XML netlist from `kicad-cli sch export netlist --format
kicadxml`, for comparing schematic and PCB pin groupings independently of net names.
"""

import argparse
from collections import Counter, defaultdict
from math import cos, radians, sin
import json
from pathlib import Path
import re
from statistics import median
from struct import unpack_from
from xml.etree import ElementTree

import olefile
from sexpdata import loads


ALTIUM_UNIT_MM = 0.00000254
COPPER_LAYERS = {1: "F.Cu", 2: "In1.Cu", 3: "In2.Cu", 32: "B.Cu"}
SILK_LAYERS = {33: "F.SilkS", 34: "B.SilkS"}
ALTIUM_LAYER_NAMES = {"TOP": 1, "MID1": 2, "MID2": 3, "BOTTOM": 32}
NO_INDEX = 65535
SCHEMATIC_UNIT_MM = 0.254
SCHEMATIC_Y_ORIGIN_MM = 297.18
# Altium stores coordinates in 2.54 nm steps. KiCad normalizes coordinates to 10 nm.
GEOMETRY_TOLERANCE_MM = 0.000011


def u32(data, offset):
    return unpack_from("<I", data, offset)[0]


def read_stream(ole, name):
    return ole.openstream(name).read()


def blocks(data, subrecords=1, typed=False):
    offset = 0
    while offset < len(data):
        if typed:
            offset += 1
        records = []
        for _ in range(subrecords):
            length = u32(data, offset) & 0xFFFFFF
            start = offset + 4
            offset = start + length
            if offset > len(data):
                raise ValueError("Altium stream contains a truncated subrecord")
            records.append(data[start:offset])
        yield records


def properties(data):
    return dict(part.split("=", 1) for part in data.decode("latin1").strip("\0").split("|") if "=" in part)


def property_stream(ole, stream):
    return [properties(record) for (record,) in blocks(read_stream(ole, stream))]


def mil_to_mm(value):
    return float(value.removesuffix("mil")) * 0.0254


def path_point(x, y):
    return x * ALTIUM_UNIT_MM, -y * ALTIUM_UNIT_MM


def rounded(values):
    return tuple(round(value, 6) for value in values)


def item_list(expression, key):
    return [item for item in expression if isinstance(item, list) and str(item[0]) == key]


def detail(expression, key):
    items = item_list(expression, key)
    return items[0][1:] if items else []


def field(expression, key, default=""):
    values = detail(expression, key)
    return values[0] if values else default


def property_value(expression, key):
    return next((item[2] for item in item_list(expression, "property") if item[1] == key), "")


def numeric_difference(original, converted):
    if isinstance(original, tuple) and isinstance(converted, tuple) and len(original) == len(converted):
        return max((numeric_difference(a, b) for a, b in zip(original, converted)), default=0.0)
    if isinstance(original, (float, int)) and isinstance(converted, (float, int)):
        return abs(original - converted)
    return 0.0 if original == converted else float("inf")


def counter_difference(source, target, tolerance=0.0):
    source = Counter(source)
    target = Counter(target)
    missing = list((source - target).elements())
    extra = list((target - source).elements())
    matched_within_tolerance = []
    if tolerance:
        unmatched = []
        for row in missing:
            delta, index = min(((numeric_difference(row, candidate), i) for i, candidate in enumerate(extra)),
                               default=(float("inf"), -1))
            if delta > tolerance:
                unmatched.append(row)
            else:
                matched_within_tolerance.append(round(delta, 9))
                extra.pop(index)
        missing = unmatched
    return {
        "source": source.total(),
        "converted": target.total(),
        "identical": (source & target).total(),
        "within_tolerance": len(matched_within_tolerance),
        "largest_tolerated_delta": max(matched_within_tolerance, default=0.0),
        "missing": missing,
        "extra": extra,
    }


def source_outline(board):
    vertices = []
    for index in range(len(board)):
        x = board.get(f"VX{index}")
        if x is None:
            break
        if board[f"KIND{index}"] != "0":
            raise ValueError("The RTQI outline audit expects straight edges")
        vertices.append((mil_to_mm(x), -mil_to_mm(board[f"VY{index}"])))
    return closed_edges(vertices)


def closed_edges(points):
    return [tuple(sorted((first, second))) for first, second in zip(points, points[1:] + points[:1]) if first != second]


def normalized_pin(pin):
    return pin.replace("/", "_")


def extract_source(pcb_path, sch_path):
    with olefile.OleFileIO(pcb_path) as pcb:
        components = property_stream(pcb, "Components6/Data")
        component_names = [component["SOURCEDESIGNATOR"] for component in components]
        net_names = [net["NAME"] for net in property_stream(pcb, "Nets6/Data")]
        board = property_stream(pcb, "Board6/Data")[0]
        header_counts = {
            stream[0]: u32(read_stream(pcb, stream), 0)
            for stream in pcb.listdir() if len(stream) == 2 and stream[1] == "Header" and pcb.get_size(stream) == 4
        }
        tracks = []
        keepout_edges = []
        free_silk_strokes = defaultdict(list)
        for (record,) in blocks(read_stream(pcb, "Tracks6/Data"), typed=True):
            layer, _, flags, net, polygon, component = unpack_from("<BBBHHH", record)
            x1, y1, x2, y2, width = unpack_from("<iiiii", record, 13)
            ends = tuple(sorted((path_point(x1, y1), path_point(x2, y2))))
            if layer in COPPER_LAYERS and net != NO_INDEX and polygon == component == NO_INDEX and flags != 2:
                tracks.append((COPPER_LAYERS[layer], net_names[net], ends, width * ALTIUM_UNIT_MM))
            elif layer == 56 and flags == 2 and polygon == component == NO_INDEX:
                keepout_edges.append((ends, width * ALTIUM_UNIT_MM))
            elif layer in SILK_LAYERS and net == polygon == component == NO_INDEX:
                free_silk_strokes[SILK_LAYERS[layer]].append((ends, width * ALTIUM_UNIT_MM))
        pads = []
        for label, _, _, _, record, extended in blocks(read_stream(pcb, "Pads6/Data"), 6, typed=True):
            pin = label[1:].decode("latin1")
            layer, _, _, net, _, component = unpack_from("<BBBHHH", record)
            x, y, top_x, top_y, _, _, _, _, diameter = unpack_from("<iiiiiiiii", record, 13)
            plated = bool(record[60])
            width = diameter * ALTIUM_UNIT_MM
            length = width
            if diameter and len(extended) >= 596 and extended[262] == 2:
                length = unpack_from("<i", extended, 263)[0] * ALTIUM_UNIT_MM
            reference = "" if component == NO_INDEX else component_names[component]
            pads.append({
                "reference": reference,
                "number": normalized_pin(pin) if plated or not diameter else "",
                "source_number": pin,
                "net": "" if net == NO_INDEX else net_names[net],
                "position": path_point(x, y),
                "drill": rounded(sorted((width, length))) if diameter else (),
                "type": "through" if diameter and plated else "nonplated" if diameter else COPPER_LAYERS.get(layer),
                "size": rounded(sorted((top_x * ALTIUM_UNIT_MM, top_y * ALTIUM_UNIT_MM))),
            })
        vias = []
        for (record,) in blocks(read_stream(pcb, "Vias6/Data"), typed=True):
            net = unpack_from("<H", record, 3)[0]
            x, y, diameter, drill, first, last = unpack_from("<iiiiBB", record, 13)
            vias.append((net_names[net], path_point(x, y), diameter * ALTIUM_UNIT_MM,
                         drill * ALTIUM_UNIT_MM, (COPPER_LAYERS[first], COPPER_LAYERS[last])))
        zones = []
        for zone in property_stream(pcb, "Polygons6/Data"):
            vertices = []
            for index in range(len(zone)):
                if f"VX{index}" not in zone:
                    break
                if zone[f"KIND{index}"] != "0":
                    raise ValueError("The RTQI zone audit expects straight outline edges")
                vertices.append((mil_to_mm(zone[f"VX{index}"]), -mil_to_mm(zone[f"VY{index}"])))
            zones.append((COPPER_LAYERS[ALTIUM_LAYER_NAMES[zone["LAYER"]]], net_names[int(zone["NET"])], closed_edges(vertices)))
        stackup = []
        for index in COPPER_LAYERS:
            stackup.append((COPPER_LAYERS[index], mil_to_mm(board[f"LAYER{index}COPTHICK"])))
            if index != 32:
                stackup.append((f"dielectric {len(stackup) // 2 + 1}", mil_to_mm(board[f"LAYER{index}DIELHEIGHT"])))

    with olefile.OleFileIO(sch_path) as schematic:
        sch_records = property_stream(schematic, "FileHeader")
    sch_counts = Counter(record.get("RECORD", "header") for record in sch_records)
    sch_refs = [entry["Text"] for entry in sch_records if entry.get("RECORD") == "34"]
    return {
        "components": {c["SOURCEDESIGNATOR"]: (mil_to_mm(c["X"]), -mil_to_mm(c["Y"]),
                        float(c["ROTATION"]) % 360, COPPER_LAYERS[ALTIUM_LAYER_NAMES[c["LAYER"]]]) for c in components},
        "nets": net_names,
        "outline": source_outline(board),
        "tracks": tracks,
        "pads": pads,
        "vias": vias,
        "zones": zones,
        "keepout_edges": keepout_edges,
        "stackup": stackup,
        "free_silk_strokes": free_silk_strokes,
        "stream_counts": header_counts,
        "schematic_record_counts": sch_counts,
        "schematic_references": sch_refs,
        "schematic_records": sch_records,
    }


def target_pads(footprints):
    for footprint in footprints:
        reference = property_value(footprint, "Reference")
        x, y, *rotation = detail(footprint, "at")
        angle = radians(rotation[0] if rotation else 0)
        for pad in item_list(footprint, "pad"):
            dx, dy, *_ = detail(pad, "at")
            position = x + dx * cos(angle) + dy * sin(angle), y - dx * sin(angle) + dy * cos(angle)
            drill = [value for value in detail(pad, "drill") if isinstance(value, (float, int))]
            if len(drill) == 1:
                drill *= 2
            pad_type = str(pad[2])
            if pad_type == "thru_hole":
                pad_type = "through"
            elif pad_type == "np_thru_hole":
                pad_type = "nonplated"
            else:
                pad_type = next((layer for layer in detail(pad, "layers") if layer in COPPER_LAYERS.values()), pad_type)
            yield {"reference": reference, "number": pad[1], "net": field(pad, "net"), "position": position,
                   "drill": rounded(sorted(drill)), "type": pad_type, "size": rounded(sorted(detail(pad, "size"))),
                   "uuid": field(pad, "uuid")}


def check_schematic_nets(xml_path, source_pads, converted_pads):
    def group_pads(pads):
        groups = defaultdict(set)
        for pad in pads:
            if pad["net"] and pad["number"] and pad["reference"]:
                groups[pad["net"]].add((pad["reference"], pad["number"]))
        return groups

    source = group_pads(source_pads)
    converted = group_pads(converted_pads)
    all_source_nodes = {node for nodes in source.values() for node in nodes}
    unassigned_source_nodes = {(pad["reference"], pad["number"]) for pad in source_pads
                               if pad["reference"] and pad["number"]} - all_source_nodes
    schematic = {}
    unexpected_pins = {}
    for net in ElementTree.parse(xml_path).findall("./nets/net"):
        nodes = {(node.attrib["ref"], normalized_pin(node.attrib["pin"])) for node in net.findall("node")}
        common_nodes = nodes & all_source_nodes
        if common_nodes:
            schematic[net.attrib["name"]] = common_nodes
        assigned_source_nc = nodes & unassigned_source_nodes
        if assigned_source_nc and not net.attrib["name"].startswith("unconnected-("):
            unexpected_pins[net.attrib["name"]] = sorted(assigned_source_nc)
    target_groups = Counter(frozenset(nodes) for nodes in schematic.values())
    changed = {name: sorted(nodes) for name, nodes in source.items() if frozenset(nodes) not in target_groups}
    source_groups = {frozenset(nodes) for nodes in source.values()}
    different_target = {name: sorted(nodes) for name, nodes in schematic.items()
                        if frozenset(nodes) not in source_groups}
    schematic_by_membership = {frozenset(nodes): name for name, nodes in schematic.items()}
    names = {name: schematic_by_membership[frozenset(nodes)] for name, nodes in sorted(source.items())
             if frozenset(nodes) in schematic_by_membership}
    return {"original_pcb_named_nets": len(source), "converted_pcb_named_nets": len(converted),
            "schematic_nets_with_original_pcb_pins": len(schematic), "matched_source_groups": len(source) - len(changed),
            "verified_source_to_kicad_net_names": names, "source_groups_missing_or_changed": changed,
            "extra_or_changed_schematic_groups": different_target,
            "nets_unexpectedly_using_originally_unassigned_pcb_pads": unexpected_pins}


def classify_schematic_parity(path, xml_path, equivalent_names, source_pads, converted_pads):
    parity = json.loads(path.read_text(encoding="utf-8-sig"))["schematic_parity"]
    schematic_nodes_by_net = {
        net.attrib["name"]: {(node.attrib["ref"], normalized_pin(node.attrib["pin"])) for node in net.findall("node")}
        for net in ElementTree.parse(xml_path).findall("./nets/net")
    }
    source_unassigned = {(pad["reference"], pad["number"]) for pad in source_pads if not pad["net"]}
    converted_by_uuid = {pad["uuid"]: pad for pad in converted_pads}
    counts = Counter()
    warnings = []
    names_pattern = re.compile(r"^Pad net \((.*)\) doesn't match net given by schematic \((.*)\)$")
    no_net_pattern = re.compile(r"^Pad missing net given by schematic \((unconnected-\(.*\))\)$")
    for item in parity:
        if item["type"] != "net_conflict":
            continue
        names = names_pattern.fullmatch(item["description"])
        no_net = no_net_pattern.fullmatch(item["description"])
        classification = "unverified_pin_or_net_difference"
        if names:
            original, converted = names.groups()
            if equivalent_names.get(original) == converted:
                classification = "root_sheet_prefix" if converted == "/" + original else "equivalent_automatic_net_name"
        elif no_net and len(item["items"]) == 1:
            pad = converted_by_uuid.get(item["items"][0]["uuid"])
            if pad and not pad["net"]:
                identity = pad["reference"], pad["number"]
                if identity in source_unassigned and schematic_nodes_by_net.get(no_net[1]) == {identity}:
                    classification = "isolated_schematic_pin_and_unassigned_source_pad"
        counts[classification] += 1
        warnings.append({"classification": classification, "description": item["description"], "pads": item["items"]})
    return {"diagnostic_counts": Counter(item["type"] for item in parity), "net_conflict_classes": dict(counts),
            "individual_net_conflict_classification": warnings}


def schematic_position(x, y):
    return rounded((float(x) * SCHEMATIC_UNIT_MM, SCHEMATIC_Y_ORIGIN_MM - float(y) * SCHEMATIC_UNIT_MM))


def wire_coverage(segments):
    lines = defaultdict(list)
    for (x1, y1), (x2, y2) in segments:
        if x1 == x2 and y1 != y2:
            lines[("vertical", x1)].append(tuple(sorted((y1, y2))))
        elif y1 == y2 and x1 != x2:
            lines[("horizontal", y1)].append(tuple(sorted((x1, x2))))
        elif (x1, y1) != (x2, y2):
            raise ValueError("The RTQI schematic audit expects straight orthogonal wire geometry")
    spans = []
    for line, intervals in lines.items():
        start, end = sorted(intervals)[0]
        for following_start, following_end in sorted(intervals)[1:]:
            if following_start > end:
                spans.append((line, start, end))
                start = following_start
            end = max(end, following_end)
        spans.append((line, start, end))
    return spans


def compare_schematic_graphics(records, schematic):
    source_objects = defaultdict(list)
    for record in records:
        source_objects[record.get("RECORD")].append(record)
    checks = {}
    for code, native in (("22", "no_connect"), ("25", "label"), ("29", "junction"), ("17", "power_port")):
        source_annotations = []
        for record in source_objects[code]:
            position = schematic_position(record["Location.X"], record["Location.Y"])
            text = record.get("Text", "") if native in {"label", "power_port"} else ""
            source_annotations.append((position, text))
        if native == "power_port":
            converted_annotations = [(rounded(detail(item, "at")[:2]), property_value(item, "Value"))
                                     for item in item_list(schematic, "symbol")
                                     if property_value(item, "Reference").startswith("#PWR")]
        else:
            converted_annotations = [(rounded(detail(item, "at")[:2]), item[1] if native == "label" else "")
                                     for item in item_list(schematic, native)]
        checks[native] = counter_difference(source_annotations, converted_annotations)

    source_segments = []
    for record in source_objects["27"]:
        points = [schematic_position(record[f"X{i}"], record[f"Y{i}"])
                  for i in range(1, int(record["LocationCount"]) + 1)]
        source_segments.extend(tuple(sorted((first, second))) for first, second in zip(points, points[1:]))
    converted_segments = [tuple(sorted(rounded(point[1:]) for point in detail(item, "pts")))
                          for item in item_list(schematic, "wire")]
    checks["wire_segments"] = counter_difference(source_segments, converted_segments)
    checks["wire_geometry_union"] = counter_difference(wire_coverage(source_segments), wire_coverage(converted_segments))
    return checks


def compare(source, pcb_path, sch_path, xml_path, drc_path):
    pcb = loads(pcb_path.read_text(encoding="utf-8"))
    footprints = item_list(pcb, "footprint")
    components = {property_value(fp, "Reference"): fp for fp in footprints if property_value(fp, "Reference")}
    refs = source["components"].keys() & components.keys()
    def translation(axis):
        return median(detail(components[ref], "at")[axis] - source["components"][ref][axis] for ref in refs)

    offset = translation(0), translation(1)
    def shifted(point):
        return rounded((point[0] - offset[0], point[1] - offset[1]))

    def original_edge(edge):
        return tuple(sorted(rounded(point) for point in edge))

    def converted_edge(item):
        return tuple(sorted(shifted(detail(item, key)) for key in ("start", "end")))

    def original_placement(ref, item):
        x, y, angle, side = item
        return ref, rounded((x, y)), round(angle, 4), side

    def converted_placement(ref, item):
        x, y, *angle = detail(item, "at")
        return ref, shifted((x, y)), round((angle[0] if angle else 0) % 360, 4), field(item, "layer")

    segments = item_list(pcb, "segment")
    vias = item_list(pcb, "via")
    pads = list(target_pads(footprints))
    def pad_row(pad, point):
        return pad["reference"], pad["number"], pad["net"], point, pad["type"], pad["drill"]

    zones = item_list(pcb, "zone")
    copper_zones = [zone for zone in zones if field(zone, "net")]
    keepouts = [zone for zone in zones if detail(zone, "keepout")]
    zone_outlines = []
    for zone in copper_zones:
        polygon = item_list(zone, "polygon")[0]
        vertices = [shifted(point[1:]) for point in item_list(detail(polygon, "pts"), "xy")]
        zone_outlines.append((field(zone, "layer"), field(zone, "net"), tuple(sorted(closed_edges(vertices)))))
    stackup = item_list(detail(pcb, "setup"), "stackup")
    stackup_layers = item_list(stackup[0], "layer") if stackup else []
    target_stackup = [(layer[1], field(layer, "thickness")) for layer in stackup_layers
                      if layer[1] in COPPER_LAYERS.values() or layer[1].startswith("dielectric ")]
    silk_comparisons = {}
    for layer, strokes in source["free_silk_strokes"].items():
        lines = [item for item in item_list(pcb, "gr_line") if field(item, "layer") == layer]
        distinct_strokes = set(strokes)
        silk_comparisons[layer] = counter_difference(
            ((original_edge(edge), round(width, 6)) for edge, width in distinct_strokes),
            ((converted_edge(item), round(field(detail(item, "stroke"), "width"), 6)) for item in lines),
            tolerance=GEOMETRY_TOLERANCE_MM)
        silk_comparisons[layer]["duplicate_source_strokes"] = len(strokes) - len(distinct_strokes)

    result = {
        "coordinate_translation_mm_after_Y_inversion": rounded(offset),
        "source_pcb_stream_counts": source["stream_counts"],
        "source_schematic_record_counts": source["schematic_record_counts"],
        "copper_layers": [layer[1] for layer in detail(pcb, "layers") if layer[1].endswith(".Cu")],
        "placements_by_reference_side_angle_and_center": counter_difference(
            (original_placement(ref, item) for ref, item in source["components"].items()),
            (converted_placement(ref, item) for ref, item in components.items()),
            tolerance=GEOMETRY_TOLERANCE_MM),
        "straight_outline_edges": counter_difference(
            (original_edge(edge) for edge in source["outline"]),
            (converted_edge(item) for item in item_list(pcb, "gr_line") if field(item, "layer") == "Edge.Cuts")),
        "routed_segments_by_net_layer_width_and_endpoints": counter_difference(
            ((layer, net, original_edge(edge), round(width, 4)) for layer, net, edge, width in source["tracks"]),
            ((field(item, "layer"), field(item, "net"), converted_edge(item), round(field(item, "width"), 4))
             for item in segments), tolerance=GEOMETRY_TOLERANCE_MM),
        "vias_by_net_position_diameter_drill_and_layer_pair": counter_difference(
            ((net, rounded(point), round(diameter, 4), round(drill, 4), layers)
             for net, point, diameter, drill, layers in source["vias"]),
            ((field(item, "net"), shifted(detail(item, "at")), round(field(item, "size"), 4),
              round(field(item, "drill"), 4), tuple(detail(item, "layers"))) for item in vias),
            tolerance=GEOMETRY_TOLERANCE_MM),
        "pads_by_reference_pin_net_position_type_and_drill": counter_difference(
            (pad_row(pad, rounded(pad["position"])) for pad in source["pads"]),
            (pad_row(pad, shifted(pad["position"])) for pad in pads), tolerance=GEOMETRY_TOLERANCE_MM),
        "drill_features_by_center_size_and_type": counter_difference(
            ([(rounded(pad["position"]), pad["drill"], pad["type"]) for pad in source["pads"] if pad["drill"]]
             + [(rounded(point), (round(drill, 6),) * 2, "through") for _, point, _, drill, _ in source["vias"]]),
            ([(shifted(pad["position"]), pad["drill"], pad["type"]) for pad in pads if pad["drill"]]
             + [(shifted(detail(item, "at")), (round(field(item, "drill"), 6),) * 2, "through") for item in vias]),
            tolerance=GEOMETRY_TOLERANCE_MM),
        "copper_zone_outline_net_and_layer": counter_difference(
            ((layer, net, tuple(sorted(original_edge(edge) for edge in outline))) for layer, net, outline in source["zones"]),
            zone_outlines),
        "copper_zone_count": len(copper_zones),
        "copper_zones_with_stored_fill": sum(bool(detail(zone, "filled_polygon")) for zone in copper_zones),
        "keepout_count": {"source_tracks": len(source["keepout_edges"]), "converted_rule_areas": len(keepouts)},
        "free_board_silkscreen_strokes": silk_comparisons,
        "stackup_copper_and_dielectric_thickness_mm": counter_difference(
            ((name, round(thickness, 6)) for name, thickness in source["stackup"]),
            ((name, round(thickness, 6)) for name, thickness in target_stackup)),
        "board_model_instances": sum(len(item_list(fp, "model")) for fp in footprints),
        "board_footprint_count": len(footprints),
        "pcb_net_names": counter_difference(set(source["nets"]),
                           {item["net"] for item in pads if item["net"]} | {field(zone, "net") for zone in copper_zones}
                           | {field(item, "net") for item in segments + vias}),
    }
    if sch_path:
        schematic = loads(sch_path.read_text(encoding="utf-8"))
        sch_refs = [property_value(sym, "Reference") for sym in item_list(schematic, "symbol")]
        result["schematic_component_units_by_reference"] = counter_difference(
            source["schematic_references"], (ref for ref in sch_refs if ref and not ref.startswith("#")))
        result["schematic_wire_and_annotation_geometry"] = compare_schematic_graphics(source["schematic_records"], schematic)
    if xml_path:
        result["schematic_net_groups_vs_pcb_source"] = check_schematic_nets(xml_path, source["pads"], pads)
        if drc_path:
            result["native_schematic_parity_classification"] = classify_schematic_parity(
                drc_path, xml_path, result["schematic_net_groups_vs_pcb_source"]["verified_source_to_kicad_net_names"],
                source["pads"], pads)
    return result


def main():
    converted_dir = Path(__file__).resolve().parents[1]
    source_dir = converted_dir.parent / "Jetson_HAT"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-pcb", type=Path, default=source_dir / "RTQI_Jetson_HAT.PcbDoc")
    parser.add_argument("--source-schematic", type=Path, default=source_dir / "RTQI_Jetson_HAT.SchDoc")
    parser.add_argument("--board", type=Path, default=converted_dir / "RTQI_Jetson_HAT.kicad_pcb")
    parser.add_argument("--schematic", type=Path, default=converted_dir / "RTQI_Jetson_HAT.kicad_sch")
    parser.add_argument("--netlist", type=Path)
    parser.add_argument("--drc", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = compare(extract_source(args.source_pcb, args.source_schematic), args.board, args.schematic,
                     args.netlist, args.drc)
    data = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(data, encoding="utf-8")
    else:
        print(data)


if __name__ == "__main__":
    main()
