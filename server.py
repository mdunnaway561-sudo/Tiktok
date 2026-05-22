from mcp.server.fastmcp import FastMCP
import httpx
import os

mcp = FastMCP("discord-bot")

DISCORD_API = "https://discord.com/api/v10"


def _headers():
    token = os.environ.get("DISCORD_BOT_TOKEN")
    if not token:
        raise RuntimeError("DISCORD_BOT_TOKEN environment variable not set")
    return {
        "Authorization": f"Bot {token}",
        "Content-Type": "application/json",
    }


@mcp.tool()
async def fetch_messages(channel_id: str, limit: int = 50) -> list:
    """Fetch recent messages from a Discord channel, newest first."""
    async with httpx.AsyncClient() as client:
        r = await client.get(
            f"{DISCORD_API}/channels/{channel_id}/messages",
            headers=_headers(),
            params={"limit": min(limit, 100)},
        )
        r.raise_for_status()
        return r.json()


@mcp.tool()
async def send_message(channel_id: str, content: str) -> dict:
    """Send a message to a Discord channel."""
    async with httpx.AsyncClient() as client:
        r = await client.post(
            f"{DISCORD_API}/channels/{channel_id}/messages",
            headers=_headers(),
            json={"content": content},
        )
        r.raise_for_status()
        return r.json()


@mcp.tool()
async def reply_to_message(channel_id: str, message_id: str, content: str) -> dict:
    """Reply to a specific Discord message (creates a quoted reply)."""
    async with httpx.AsyncClient() as client:
        r = await client.post(
            f"{DISCORD_API}/channels/{channel_id}/messages",
            headers=_headers(),
            json={
                "content": content,
                "message_reference": {"message_id": message_id},
            },
        )
        r.raise_for_status()
        return r.json()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    mcp.run(transport="streamable-http", host="0.0.0.0", port=port)
