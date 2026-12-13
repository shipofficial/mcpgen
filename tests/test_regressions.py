"""Regression tests for bugs found by the live Printful run (Dec 14, 2026).
Run: cd /workspace/dfy-mcp && PYTHONPATH=generator python -m pytest -q generator/tests"""
import json, importlib.util, os, sys, types as _t
from pathlib import Path
import pytest
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "generator"))
from mcpgen.spec import normalize_spec
from mcpgen.build import build_manifest


def _spec():
    return {"openapi": "3.0.3", "info": {"title": "t", "version": "1"}, "servers": [{"url": "https://api.example.com"}],
            "components": {"parameters": {"ProductId": {"in": "path", "name": "id", "required": True, "schema": {"type": "integer"}, "description": "Product ID."}}},
            "paths": {"/products/{id}": {"get": {"operationId": "getProduct", "summary": "Get a product by id",
                                                 "parameters": [{"$ref": "#/components/parameters/ProductId"}], "responses": {"200": {"description": "ok"}}}},
                      "/variants/{variant_id}": {"get": {"operationId": "getVariant", "summary": "Get a variant",
                                                 "parameters": [{"in": "path", "name": "variant_id", "required": True, "schema": {"type": "integer", "format": "int64"}}],
                                                 "responses": {"200": {"description": "ok"}}}},
                      "/legacy/:code": {"get": {"operationId": "getLegacy", "summary": "colon style path", "responses": {"200": {"description": "ok"}}}}}}


def test_ref_path_param_keeps_integer_type():
    s = _spec(); normalize_spec(s)
    ps = s["paths"]["/products/{id}"]["get"]["parameters"]
    assert len(ps) == 1, "a $ref'd path param must not get a synthesized string duplicate"
    m = build_manifest(s, {}, {"name": "t-mcp", "tool_prefix": "t"})
    by = {t["http"]["path"]: t for t in m["tools"]}
    assert by["/products/{id}"]["inputSchema"]["properties"]["id"]["type"] == "integer"
    assert by["/products/{id}"]["inputSchema"]["properties"]["id"].get("description") == "Product ID."
    assert by["/variants/{variant_id}"]["inputSchema"]["properties"]["variant_id"]["type"] == "integer"
    assert by["/legacy/{code}"]["inputSchema"]["properties"]["code"]["type"] == "string"  # synthesized only when truly missing


def _runtime():
    """Load the runtime template with a tiny manifest, without a package."""
    import importlib.resources
    src = (ROOT / "generator/mcpgen/runtime_template/server.py").read_text()
    pkg = _t.ModuleType("rt_pkg"); pkg.__path__ = []
    mod = _t.ModuleType("rt_pkg.server"); mod.__package__ = "rt_pkg"
    man = {"server": {"name": "t-mcp", "display_name": "T", "version": "0", "env_prefix": "T", "base_url": "https://x"}, "auth": [], "tools": []}
    src = src.replace('MANIFEST: dict = json.loads(resources.files(__package__).joinpath("tools.json").read_text(encoding="utf-8"))', "MANIFEST: dict = " + repr(man))
    exec(compile(src, "server.py", "exec"), mod.__dict__)
    return mod


TOOL = {"inputSchema": {"type": "object", "properties": {"category_id": {"type": "integer"}, "offset": {"type": "integer"}, "limit": {"type": "integer"}}}}


@pytest.mark.parametrize("n,strlen", [(5000, 20), (300, 3000), (1, 200000)])
def test_truncation_is_valid_json_and_marked(n, strlen):
    rt = _runtime()
    body = {"code": 200, "paging": {"total": n, "offset": 0, "limit": n}, "result": [{"id": i, "description": "x" * strlen} for i in range(n)]}
    out = rt.fit_body(body, TOOL, 25000)
    assert len(out) <= 25000
    j = json.loads(out)  # must parse
    assert j["truncated"]["original_chars"] > 25000
    assert "offset" in j["truncated"]["hint"] and "limit" in j["truncated"]["hint"]
    assert j["truncated"]["upstream_pagination"]["paging"]["total"] == n


def test_small_body_untouched():
    rt = _runtime()
    body = {"result": [1, 2, 3]}
    assert json.loads(rt.fit_body(body, TOOL, 25000)) == body


def test_numeric_string_coerced_for_integer_param():
    rt = _runtime()
    assert rt.coerce_args({"category_id": "24", "x": "7"}, TOOL["inputSchema"]) == {"category_id": 24, "x": "7"}
