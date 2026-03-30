# DevTrend Agent

> Gen AI Academy APAC Edition — Cohort 1, Track 2: Connect AI Agents to Real-World Data

A developer trend agent that discovers trending repos on **GitHub** and top stories on **Hacker News** through a unified **MCP server**, built with **Google ADK** and **Gemini 2.5 Flash**, deployed on **Google Cloud Run**.

## Architecture

```
User → ADK Agent (Gemini 2.5 Flash) → MCP Server → GitHub API
                                                  → Hacker News API
```

- **Agent** (Cloud Run) — understands user queries, routes to MCP tools
- **MCP Server** (Cloud Run) — connects to GitHub + HN APIs, provides structured data

## MCP Tools

| Tool | Source | Description | Example |
|------|--------|-------------|---------|
| `get_trending_repos` | GitHub | Trending repos by language & period | `"Show me trending Python repos"` |
| `get_repo_details` | GitHub | Detailed info for a specific repo | `"Tell me about google/adk-python"` |
| `get_hn_top_stories` | Hacker News | Current top stories with scores | `"What's hot on Hacker News?"` |
| `get_hn_ask_stories` | Hacker News | Ask HN community discussions | `"What are devs discussing?"` |

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Agent Framework | Google ADK |
| LLM | Gemini 2.5 Flash |
| MCP Server | FastMCP (Python) |
| Data Sources | GitHub REST API + Hacker News API |
| Deployment | Google Cloud Run (2 services) |

## Example Conversations

**User**: `"What's trending in tech today?"`
> Fetches both GitHub trending repos AND Hacker News top stories.

**User**: `"이번 주 Python 트렌딩 레포 보여줘"`
> GitHub trending filtered by Python, weekly.

**User**: `"What are people discussing on Hacker News?"`
> HN top stories with scores and comment counts.

**User**: `"Tell me about google/adk-python"`
> Detailed GitHub repo info.
