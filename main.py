from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
import httpx
import os
import json
import uvicorn

app = FastAPI()

DISCORD_API = "https://discord.com/api/v10"

TOOLS = [
    {
        "name": "fetch_messages",
        "description": "Fetch recent messages from a Discord channel, newest first.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "channel_id": {"type": "string", "description": "Discord channel ID"},
                "limit": {"type": "integer", "default": 50, "description": "Max messages (1-100)"}
            },
            "required": ["channel_id"]
        }
    },
    {
        "name": "send_message",
        "description": "Send a message to a Discord channel.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "channel_id": {"type": "string"},
                "content": {"type": "string"}
            },
            "required": ["channel_id", "content"]
        }
    },
    {
        "name": "reply_to_message",
        "description": "Reply to a specific Discord message (quoted reply).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "channel_id": {"type": "string"},
                "message_id": {"type": "string"},
                "content": {"type": "string"}
            },
            "required": ["channel_id", "message_id", "content"]
        }
    }
]


def discord_headers():
    token = os.environ.get("DISCORD_BOT_TOKEN", "")
    return {"Authorization": f"Bot {token}", "Content-Type": "application/json"}


async def call_tool(name: str, args: dict) -> dict:
    async with httpx.AsyncClient() as client:
        if name == "fetch_messages":
            r = await client.get(
                f"{DISCORD_API}/channels/{args['channel_id']}/messages",
                headers=discord_headers(),
                params={"limit": min(int(args.get("limit", 50)), 100)}
            )
            r.raise_for_status()
            return {"content": [{"type": "text", "text": json.dumps(r.json())}]}

        elif name == "send_message":
            r = await client.post(
                f"{DISCORD_API}/channels/{args['channel_id']}/messages",
                headers=discord_headers(),
                json={"content": args["content"]}
            )
            r.raise_for_status()
            return {"content": [{"type": "text", "text": json.dumps(r.json())}]}

        elif name == "reply_to_message":
            r = await client.post(
                f"{DISCORD_API}/channels/{args['channel_id']}/messages",
                headers=discord_headers(),
                json={
                    "content": args["content"],
                    "message_reference": {"message_id": args["message_id"]}
                }
            )
            r.raise_for_status()
            return {"content": [{"type": "text", "text": json.dumps(r.json())}]}

        else:
            return {"content": [{"type": "text", "text": f"Unknown tool: {name}"}], "isError": True}


@app.post("/mcp")
async def mcp_handler(request: Request):
    body = await request.json()
    method = body.get("method")
    params = body.get("params", {})
    req_id = body.get("id")

    try:
        if method == "initialize":
            result = {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "discord-bot", "version": "1.0.0"}
            }
        elif method == "notifications/initialized":
            return JSONResponse(status_code=204, content=None)
        elif method == "tools/list":
            result = {"tools": TOOLS}
        elif method == "tools/call":
            result = await call_tool(params.get("name"), params.get("arguments", {}))
        else:
            return JSONResponse({"jsonrpc": "2.0", "id": req_id,
                                 "error": {"code": -32601, "message": f"Unknown method: {method}"}})
    except Exception as e:
        return JSONResponse({"jsonrpc": "2.0", "id": req_id,
                             "error": {"code": -32603, "message": str(e)}})

    return JSONResponse({"jsonrpc": "2.0", "id": req_id, "result": result})


@app.get("/health")
async def health():
    return {"status": "ok"}


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
