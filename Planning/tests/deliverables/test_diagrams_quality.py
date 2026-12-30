"""Quality & integrity checks for all 8 architecture diagrams (.mmd, .drawio, .png)."""

from pathlib import Path
import xml.etree.ElementTree as ET

from PIL import Image
import pytest

DIAGRAMS_DIR = Path(__file__).resolve().parent.parent.parent / "diagrams"

EXPECTED_DIAGRAMS = [
    "01_overall_system_architecture",
    "02_physical_hardware_block",
    "03_pin_connection_diagram",
    "04_software_module_diagram",
    "05_data_flow_diagram",
    "06_database_er_diagram",
    "07_deployment_architecture",
    "08_sequence_diagram",
]


@pytest.mark.parametrize("stem", EXPECTED_DIAGRAMS)
def test_diagram_mmd_drawio_and_png_valid(stem):
    mmd_path = DIAGRAMS_DIR / f"{stem}.mmd"
    drawio_path = DIAGRAMS_DIR / f"{stem}.drawio"
    png_path = DIAGRAMS_DIR / "rendered" / f"{stem}.png"

    assert mmd_path.is_file(), f"Missing Mermaid source: {mmd_path}"
    mmd_text = mmd_path.read_text(encoding="utf-8").strip()
    assert len(mmd_text) > 50, f"Mermaid file too small: {mmd_path}"

    assert drawio_path.is_file(), f"Missing draw.io source: {drawio_path}"
    tree = ET.parse(drawio_path)
    root = tree.getroot()
    assert root.tag == "mxfile", f"Expected <mxfile> root in {drawio_path}, got <{root.tag}>"
    assert root.find(".//mxGraphModel") is not None, f"Missing <mxGraphModel> in {drawio_path}"

    assert png_path.is_file(), f"Missing rendered PNG: {png_path}"
    assert png_path.stat().st_size > 10_000, f"Rendered PNG suspiciously small: {png_path}"
    with Image.open(png_path) as img:
        assert img.format == "PNG"
        width, height = img.size
        assert width > 800 and height > 500, f"PNG {png_path} dimensions too small: {width}x{height}"
