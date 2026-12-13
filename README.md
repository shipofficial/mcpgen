# mcpgen

Toolchain behind [ShipOfficial](https://shipofficial.dev): turn an OpenAPI spec into a curated, production-grade
[Model Context Protocol](https://modelcontextprotocol.io) server, then test it against a local mock API.

| Part | Path | Entry point |
|---|---|---|
| Generator | `mcpgen/` | `mcpgen inspect <spec> [--scaffold curation.yaml]`, `mcpgen generate --spec <file-or-url> --curation c.yaml --out DIR` |
| Runtime template (copied into every server) | `mcpgen/runtime_template/` | manifest-driven MCP server: stdio + Streamable HTTP |
| Mock-API harness + scorecard | `harness/run.py`, `harness/mockapi.py` | `python harness/run.py --server-dir DIR --spec SPEC --out REPORTS` |
| Spec-diff monitor | `monitor/specdiff.py` | `python monitor/specdiff.py check --vendor V --url URL --manifest tools.json --out DIR` |

## Install
```bash
pip install "mcpgen @ git+https://github.com/shipofficial/mcpgen"
```
(PyPI publication is not set up yet.)

## Example
```bash
mcpgen generate --spec examples/printful/spec/openapi.json --curation examples/printful/curation.yaml --out /tmp/printful-mcp
PYTHONPATH=. python harness/run.py --server-dir /tmp/printful-mcp --spec examples/printful/spec/openapi.json --out /tmp/printful-reports
```
`examples/` holds the curation files and pinned spec snapshots for the ShipOfficial demo servers: [billbee-mcp](https://github.com/shipofficial/billbee-mcp), [increase-mcp](https://github.com/shipofficial/increase-mcp), [column-mcp](https://github.com/shipofficial/column-mcp), [together-mcp](https://github.com/shipofficial/together-mcp), [sevdesk-mcp](https://github.com/shipofficial/sevdesk-mcp), [flutterwave-mcp](https://github.com/shipofficial/flutterwave-mcp), [printful-mcp](https://github.com/shipofficial/printful-mcp), [postmark-mcp](https://github.com/shipofficial/postmark-mcp).

## Safety model
Generated servers are read-only by default. `<PREFIX>_ENABLE_WRITES=1` exposes write tools; destructive tools additionally need
`<PREFIX>_ENABLE_DESTRUCTIVE=1`. Every tool carries MCP safety annotations.

## Tests
```bash
pip install -e . "mcp>=2.3,<3" uvicorn starlette anyio pytest pyyaml
python tests/run_examples.py
```
CI regenerates every example server and runs the full harness on each.

License: MIT.
