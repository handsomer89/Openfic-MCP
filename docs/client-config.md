# Client configuration

Start OpenFic locally before connecting this MCP server. The defaults expect its API at
`http://127.0.0.1:8000/api/v1`.

## Codex

Add an MCP server whose command is the absolute `uv` executable or a stable wrapper, with this
working directory:

```json
{
  "mcpServers": {
    "openfic": {
      "command": "uv",
      "args": ["run", "--directory", "D:\\program\\openfic-mcp", "openfic-mcp"]
    }
  }
}
```

If your host supports a working-directory field, set it to `D:\\program\\openfic-mcp` and use
`["run", "openfic-mcp"]` instead. Keep `OPENFIC_MCP_TRANSPORT=stdio`.

## Claude Desktop

In Claude Desktop's MCP configuration, add:

```json
{
  "mcpServers": {
    "openfic": {
      "command": "uv",
      "args": ["run", "--directory", "D:\\program\\openfic-mcp", "openfic-mcp"]
    }
  }
}
```

Restart Claude Desktop after saving. MCP diagnostic output should be viewed in the client logs;
never configure it to write logs to stdout.

## Generic stdio clients

Run `openfic-mcp` as a child process. Send JSON-RPC/MCP messages on stdin and read responses from
stdout. Environment variables can be passed by the host, or stored in the server's local `.env`.

## Optional local HTTP transport

HTTP transport is not required for normal use. If enabled, bind only to `127.0.0.1` and leave
`OPENFIC_ALLOW_NON_LOOPBACK=false`. Do not expose this unauthenticated server on a LAN or public
network.
