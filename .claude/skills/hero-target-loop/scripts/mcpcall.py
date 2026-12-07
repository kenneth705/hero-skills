"""Call a Blender Lab MCP tool through the real MCP server (stdio), for sessions where the
`blender` MCP tools are not loaded natively.

Usage (run with the MCP venv's python):
  mcpcall.py list
  mcpcall.py <tool> '<json args>'
  mcpcall.py execute_blender_code --file script.py      # sends the file as {"code": ...}
Images returned by tools are saved to --out-dir (default ./mcp_out) and their paths printed.
"""
import asyncio, base64, json, os, sys, time

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVER = os.path.join(os.path.dirname(sys.executable), "blender-mcp")


async def main(argv):
    out_dir = "mcp_out"
    if "--out-dir" in argv:
        i = argv.index("--out-dir"); out_dir = argv[i + 1]; del argv[i:i + 2]
    params = StdioServerParameters(command=SERVER, args=[], env={
        **os.environ, "BLENDER_PATH": "/Applications/Blender.app/Contents/MacOS/Blender"})
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            if argv[0] == "list":
                for t in (await s.list_tools()).tools:
                    print(t.name, "::", json.dumps(t.inputSchema.get("properties", {}))[:200])
                return
            tool = argv[0]
            if len(argv) > 2 and argv[1] == "--file":
                args = {"code": open(argv[2]).read()}
                if len(argv) > 3:
                    args.update(json.loads(argv[3]))
            else:
                args = json.loads(argv[1]) if len(argv) > 1 else {}
            res = await s.call_tool(tool, args)
            for c in res.content:
                if c.type == "text":
                    print(c.text)
                elif c.type == "image":
                    os.makedirs(out_dir, exist_ok=True)
                    p = os.path.join(out_dir, "%s_%d.png" % (tool, int(time.time() * 1000)))
                    open(p, "wb").write(base64.b64decode(c.data))
                    print("IMAGE:", p)
            if res.isError:
                sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1:]))
