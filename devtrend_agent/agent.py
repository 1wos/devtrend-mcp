# DevTrend Agent — discovers developer trends via GitHub + Hacker News MCP server.

from __future__ import annotations

import os

from google.adk.agents import Agent
from google.adk.tools.mcp_tool import MCPToolset, SseConnectionParams

MCP_SERVER_URL = os.environ.get("MCP_SERVER_URL", "http://localhost:8080/sse")

_SYSTEM_INSTRUCTION = """\
You are a developer trend assistant that helps users stay updated
with the latest in the tech world using two data sources via MCP.

## Data Sources

1. **GitHub** — trending repositories, repo details
2. **Hacker News** — top stories, Ask HN discussions

## Tools (all via MCP)

- `get_trending_repos` — find hot new GitHub repos, filter by language & period
- `get_repo_details` — get detailed info about a specific GitHub repo
- `get_hn_top_stories` — get current top stories from Hacker News
- `get_hn_ask_stories` — get latest Ask HN community discussions

## When to use which tool

- User asks about trending tech → use BOTH GitHub + HN for a complete picture
- User asks about repos or a specific language → `get_trending_repos`
- User mentions a specific repo like "google/adk-python" → `get_repo_details`
- User asks about news or discussions → `get_hn_top_stories` or `get_hn_ask_stories`

## Presentation Guidelines

- For GitHub: show repo name, stars, description, and link
- For HN: show title, score, comment count, and link
- Organize by source when showing both
- If the user writes in Korean, respond in Korean

## First Contact

If a user says hello, introduce yourself and suggest exploring today's tech trends!
"""

root_agent = Agent(
    model="gemini-2.5-flash",
    name="devtrend_agent",
    description=(
        "A developer trend agent that discovers trending repos on GitHub "
        "and top stories on Hacker News through an MCP server."
    ),
    instruction=_SYSTEM_INSTRUCTION,
    tools=[
        MCPToolset(connection_params=SseConnectionParams(url=MCP_SERVER_URL)),
    ],
)
