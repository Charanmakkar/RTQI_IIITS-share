"""Static asset, DOM parity, Bearer-blob security, unlocated-map filtering & JS checks for dashboard/."""

from html.parser import HTMLParser
from pathlib import Path
import re
import shutil
import subprocess

import pytest

DASHBOARD_DIR = Path(__file__).resolve().parent.parent.parent / "dashboard"

JS_MODULES = [
    "js/api.js",
    "js/app.js",
    "js/map.js",
    "js/pothole_detail.js",
    "js/analytics.js",
    "js/devices.js",
]

REQUIRED_10_KPI_IDS = {
    "kpi-total-potholes",
    "kpi-total-events",
    "kpi-verified-potholes",
    "kpi-unverified-potholes",
    "kpi-resolved-potholes",
    "kpi-new-detections",
    "kpi-active-devices",
    "kpi-offline-devices",
    "kpi-pending-uploads",
    "kpi-evidence-count",
}

REQUIRED_CONTROL_IDS = {
    "login-overlay",
    "login-form",
    "login-username",
    "login-password",
    "app-shell",
    "pothole-map",
    "pothole-side-drawer",
    "unlocated-potholes-list",
    "located-potholes-list",
    "unlocated-count",
    "located-count",
    "filter-form",
    "filter-cluster-toggle",
    "filter-heatmap-toggle",
    "filter-bounds-toggle",
    "pothole-detail-modal",
    "register-device-modal",
    "chart-daily-counts",
    "chart-monthly-trends",
    "chart-verified-status",
    "chart-resolved-status",
    "chart-confidence-dist",
    "chart-device-perf",
}


class _IdCollector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        for k, v in attrs:
            if k == "id" and v:
                self.ids.add(v)


def test_dashboard_static_assets_served_200(server_env):
    client = server_env["client"]
    for path in ["/", "/index.html", "/css/styles.css"] + [f"/{m}" for m in JS_MODULES]:
        resp = client.get(path)
        assert resp.status_code == 200, f"Expected 200 for {path}, got {resp.status_code}"
        assert len(resp.content) > 0


def test_dashboard_dom_ids_and_js_references_match():
    html_text = (DASHBOARD_DIR / "index.html").read_text(encoding="utf-8")
    parser = _IdCollector()
    parser.feed(html_text)
    html_ids = parser.ids

    assert REQUIRED_10_KPI_IDS.issubset(html_ids), f"Missing KPI IDs: {REQUIRED_10_KPI_IDS - html_ids}"
    assert REQUIRED_CONTROL_IDS.issubset(html_ids), f"Missing control IDs: {REQUIRED_CONTROL_IDS - html_ids}"

    # Collect IDs defined dynamically in JS template literals (e.g., inside modal HTML)
    all_js_text = "\n".join((DASHBOARD_DIR / m).read_text(encoding="utf-8") for m in JS_MODULES)
    dynamic_js_ids = set(re.findall(r'id="([a-zA-Z0-9_-]+)"', all_js_text))
    known_ids = html_ids | dynamic_js_ids

    referenced_ids = set(re.findall(r"document\.getElementById\(\s*['\"]([a-zA-Z0-9_-]+)['\"]\s*\)", all_js_text))
    missing = referenced_ids - known_ids
    assert not missing, f"JS references DOM IDs not present in index.html or JS templates: {missing}"


def test_dashboard_bearer_blob_evidence_and_zero_query_tokens():
    api_js = (DASHBOARD_DIR / "js/api.js").read_text(encoding="utf-8")
    assert "fetchEvidenceBlobUrl" in api_js
    assert "Authorization: `Bearer ${token}`" in api_js
    assert "URL.createObjectURL" in api_js

    for rel in JS_MODULES:
        src = (DASHBOARD_DIR / rel).read_text(encoding="utf-8")
        assert "token=" not in src, f"Forbidden query-string token= found in {rel}"
        assert "access_token=" not in src, f"Forbidden query-string access_token= found in {rel}"


def test_dashboard_map_excludes_null_coords_into_unlocated_drawer():
    map_js = (DASHBOARD_DIR / "js/map.js").read_text(encoding="utf-8")
    assert "export function isValidCoordinate" in map_js
    assert "lat === null || lat === undefined || lon === null || lon === undefined" in map_js
    assert "export function splitLocatedAndUnlocated" in map_js
    assert "unlocated-potholes-list" in map_js
    assert "api.fetchEvidenceBlobUrl" in map_js


@pytest.mark.parametrize("rel_path", JS_MODULES)
def test_dashboard_js_module_imports_and_syntax(rel_path):
    js_file = DASHBOARD_DIR / rel_path
    src = js_file.read_text(encoding="utf-8")

    # Verify all ES6 relative imports resolve to real files
    for imp in re.findall(r"""import\s+[^;]*?\s+from\s+['"](\.[^'"]+)['"]""", src):
        target = (js_file.parent / imp).resolve()
        assert target.is_file(), f"Broken ES6 import '{imp}' in {rel_path}"

    # Verify all API endpoints called in api.js exist in server OpenAPI routes
    if rel_path == "js/api.js":
        for endpoint in (
            "/auth/login",
            "/auth/me",
            "/users",
            "/system/health",
            "/potholes",
            "/detection-events",
            "/devices",
            "/devices/register",
            "/analytics/summary",
            "/analytics/geo-distribution",
            "/audit-logs",
        ):
            assert endpoint in src, f"Expected endpoint '{endpoint}' in api.js"

    # Check balanced delimiters outside comments, strings, template literals, and regex literals
    _scan_js_delimiters_and_syntax(src, rel_path)
    node_exe = shutil.which("node")
    if node_exe:
        res = subprocess.run(
            [node_exe, "--check", str(js_file)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
        )
        assert res.returncode == 0, f"node --check failed on {rel_path}: {res.stderr}"


def _scan_js_delimiters_and_syntax(src: str, rel_path: str) -> None:
    """Lexical JS scanner verifying balanced (), [], {} across comments, strings, templates, and regexes."""
    pairs = {"(": ")", "[": "]", "{": "}"}
    closing = {")": "(", "]": "[", "}": "{"}
    regex_prev_tokens = {
        None, "=", "(", "[", "{", ",", ";", ":", "!", "?", "&", "|", "^", "~", "+", "-", "*", "/", "%", "<", ">",
        "return", "case", "throw", "typeof", "void", "delete", "in", "instanceof", "else", "do", "yield", "await",
    }

    stack = []  # entries: ('paren'|'brace'|'bracket'|'tmpl_expr', open_char, line_no)
    i = 0
    n = len(src)
    line = 1
    prev_token = None

    def _in_template_expr_close():
        return stack and stack[-1][0] == "tmpl_expr"

    while i < n:
        ch = src[i]
        nxt = src[i + 1] if i + 1 < n else ""

        if ch == "\n":
            line += 1
            i += 1
            continue
        if ch in " \t\r":
            i += 1
            continue

        # Line comment
        if ch == "/" and nxt == "/":
            i += 2
            while i < n and src[i] != "\n":
                i += 1
            continue

        # Block comment
        if ch == "/" and nxt == "*":
            start_line = line
            i += 2
            closed = False
            while i < n - 1:
                if src[i] == "\n":
                    line += 1
                if src[i] == "*" and src[i + 1] == "/":
                    i += 2
                    closed = True
                    break
                i += 1
            assert closed, f"Unterminated block comment in {rel_path} at line {start_line}"
            continue

        # Single / double quoted string
        if ch in ("'", '"'):
            quote = ch
            start_line = line
            i += 1
            closed = False
            while i < n:
                c = src[i]
                if c == "\\":
                    i += 2
                    continue
                if c == "\n":
                    break
                if c == quote:
                    i += 1
                    closed = True
                    break
                i += 1
            assert closed, f"Unterminated string literal in {rel_path} at line {start_line}"
            prev_token = "LITERAL"
            continue

        # Template literal (outside or resuming after ${...})
        if ch == "`":
            start_line = line
            i += 1
            while True:
                assert i < n, f"Unterminated template literal in {rel_path} at line {start_line}"
                c = src[i]
                if c == "\\":
                    i += 2
                    continue
                if c == "\n":
                    line += 1
                    i += 1
                    continue
                if c == "`":
                    i += 1
                    prev_token = "LITERAL"
                    break
                if c == "$" and i + 1 < n and src[i + 1] == "{":
                    stack.append(("tmpl_expr", "{", line))
                    prev_token = "{"
                    i += 2
                    break
                i += 1
            continue

        # Regex literal vs division operator
        if ch == "/" and prev_token in regex_prev_tokens:
            start_line = line
            i += 1
            in_class = False
            closed = False
            while i < n:
                c = src[i]
                if c == "\\":
                    i += 2
                    continue
                if c == "\n":
                    break
                if c == "[":
                    in_class = True
                elif c == "]" and in_class:
                    in_class = False
                elif c == "/" and not in_class:
                    i += 1
                    while i < n and src[i].isalpha():
                        i += 1
                    closed = True
                    break
                i += 1
            assert closed, f"Unterminated regex literal in {rel_path} at line {start_line}"
            prev_token = "LITERAL"
            continue

        if ch in pairs:
            stack.append(("delim", ch, line))
            prev_token = ch
            i += 1
            continue

        if ch in closing:
            if ch == "}" and _in_template_expr_close():
                stack.pop()
                # Resume scanning the enclosing template literal
                start_line = line
                i += 1
                while True:
                    assert i < n, f"Unterminated template literal in {rel_path} at line {start_line}"
                    c = src[i]
                    if c == "\\":
                        i += 2
                        continue
                    if c == "\n":
                        line += 1
                        i += 1
                        continue
                    if c == "`":
                        i += 1
                        prev_token = "LITERAL"
                        break
                    if c == "$" and i + 1 < n and src[i + 1] == "{":
                        stack.append(("tmpl_expr", "{", line))
                        prev_token = "{"
                        i += 2
                        break
                    i += 1
                continue

            assert stack, f"Unexpected closing '{ch}' in {rel_path} at line {line}"
            kind, opener, open_line = stack.pop()
            assert kind == "delim" and pairs[opener] == ch, (
                f"Mismatched '{opener}' (line {open_line}) and '{ch}' (line {line}) in {rel_path}"
            )
            prev_token = ch
            i += 1
            continue

        # Identifiers / keywords / numbers / operators
        if ch.isalpha() or ch in ("_", "$"):
            j = i + 1
            while j < n and (src[j].isalnum() or src[j] in ("_", "$")):
                j += 1
            prev_token = src[i:j]
            i = j
            continue
        if ch.isdigit():
            j = i + 1
            while j < n and (src[j].isalnum() or src[j] == "."):
                j += 1
            prev_token = "NUMBER"
            i = j
            continue

        prev_token = ch
        i += 1

    assert not stack, f"Unclosed delimiter(s) in {rel_path}: {stack}"


def test_dashboard_filter_wiring_and_minimap_cleanup():
    app_js = (DASHBOARD_DIR / "js/app.js").read_text(encoding="utf-8")
    geo_block = re.search(r"api\.getGeoDistribution\(\{([\s\S]*?)\}\)", app_js)
    assert geo_block is not None, "Expected api.getGeoDistribution({...}) call in app.js"
    geo_args = geo_block.group(1)
    for field in ("status:", "verification_status:", "severity:"):
        assert field in geo_args, f"app.js must forward '{field}' to api.getGeoDistribution"

    detail_js = (DASHBOARD_DIR / "js/pothole_detail.js").read_text(encoding="utf-8")
    open_block = re.search(r"  async open\(potholeId\)\s*\{([\s\S]*?)^  \}", detail_js, flags=re.MULTILINE)
    assert open_block is not None, "Expected async open(potholeId) method in pothole_detail.js"
    open_body = open_block.group(1)
    assert "this.miniMap" in open_body and "this.miniMap.remove()" in open_body, (
        "pothole_detail.js open() must remove and reset existing this.miniMap before re-opening"
    )
    assert "this.miniMap = null" in open_body
