"""SecMatrix MCP server (Model Context Protocol over authenticated HTTP).

See views/mcp.py for the HTTP + OAuth layer, server.py for the JSON-RPC
protocol, tools.py for the exposed tool registry, and dispatch.py for the
reuse-the-API-view execution. Project docs: MCP.md.
"""

from . import server, tools, dispatch  # noqa: F401
