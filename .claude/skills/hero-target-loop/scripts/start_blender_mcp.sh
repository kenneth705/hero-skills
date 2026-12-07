#!/bin/zsh
# Open a GUI Blender with the Blender Lab MCP bridge on a port of your own.
#   start_blender_mcp.sh [port] [file.blend]      (default port 9877)
# 9876 is the default bridge port and may belong to another session: do not use it for agent work.
PORT=${1:-9877}; [ $# -gt 0 ] && shift
B=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
exec "$B" "$@" --python-expr "
import bpy
def _go():
    p = bpy.context.preferences.addons['bl_ext.user_default.mcp'].preferences
    try: bpy.ops.blmcp.server_stop()
    except Exception: pass
    p.port = $PORT
    bpy.ops.blmcp.server_start()
    return None
bpy.app.timers.register(_go, first_interval=3.0)
"
