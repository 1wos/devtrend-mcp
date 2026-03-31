# MCP Server — GitHub + Hacker News developer trend data provider.

from __future__ import annotations

import json
import logging
import os
import time
from datetime import datetime, timedelta
from typing import Any

import requests
from fastmcp import FastMCP

logger = logging.getLogger(__name__)

mcp = FastMCP("devtrend-mcp-server")

GITHUB_API = "https://api.github.com"
HN_API = "https://hacker-news.firebaseio.com/v0"
REQUEST_TIMEOUT = 10

PERIOD_DAYS = {"daily": 1, "weekly": 7, "monthly": 30}
VALID_PERIODS = frozenset(PERIOD_DAYS.keys())

# Reusable sessions with optional GitHub token for higher rate limits.
_gh_session = requests.Session()
_gh_token = os.environ.get("GITHUB_TOKEN", "")
_gh_headers: dict[str, str] = {
    "Accept": "application/vnd.github.v3+json",
    "User-Agent": "DevTrend-MCP/1.0",
}
if _gh_token:
    _gh_headers["Authorization"] = f"Bearer {_gh_token}"
_gh_session.headers.update(_gh_headers)

_hn_session = requests.Session()
_hn_session.headers.update({"User-Agent": "DevTrend-MCP/1.0"})


def _gh_request(endpoint: str, params: dict[str, Any] | None = None) -> Any:
    # GitHub API GET with retry on rate limit.
    url = f"{GITHUB_API}/{endpoint.lstrip('/')}"
    for attempt in range(5):
        resp = _gh_session.get(url, params=params, timeout=REQUEST_TIMEOUT)
        if resp.status_code == 429:
            wait = 3 * (attempt + 1)
            logger.warning("GitHub rate limited (attempt %d), retry in %ds", attempt + 1, wait)
            time.sleep(wait)
            continue
        resp.raise_for_status()
        return resp.json()
    resp.raise_for_status()
    return resp.json()


def _hn_request(endpoint: str) -> Any:
    # Hacker News API GET.
    resp = _hn_session.get(f"{HN_API}/{endpoint}", timeout=REQUEST_TIMEOUT)
    resp.raise_for_status()
    return resp.json()


def _error(action: str, exc: Exception) -> str:
    logger.exception("API error during %s", action)
    return json.dumps({"status": "error", "message": f"Failed to {action}: {type(exc).__name__}"})


# ── GitHub Tools ────────────────────────────────────────────────────


@mcp.tool()
def get_trending_repos(language: str = "", period: str = "weekly") -> str:
    """Get trending GitHub repositories.

    Args:
        language: Programming language filter (e.g. 'python', 'rust', 'typescript').
            Leave empty for all languages.
        period: Time period — 'daily', 'weekly', or 'monthly'. Default is 'weekly'.

    Returns:
        JSON string with trending repositories sorted by stars.
    """
    try:
        period = period.strip().lower() if period else "weekly"
        if period not in VALID_PERIODS:
            period = "weekly"

        days = PERIOD_DAYS[period]
        since = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")

        query = f"created:>{since} stars:>10"
        lang = language.strip().lower() if language else ""
        if lang:
            query += f" language:{lang}"

        data = _gh_request("search/repositories", params={
            "q": query, "sort": "stars", "order": "desc", "per_page": 10,
        })

        repos = [
            {
                "name": r.get("full_name"),
                "description": r.get("description", ""),
                "stars": r.get("stargazers_count", 0),
                "forks": r.get("forks_count", 0),
                "language": r.get("language", "N/A"),
                "url": r.get("html_url"),
                "topics": r.get("topics", [])[:5],
            }
            for r in data.get("items", [])
        ]

        return json.dumps({
            "status": "success", "source": "github",
            "period": period, "language": lang or "all",
            "count": len(repos), "repositories": repos,
        })
    except requests.RequestException as exc:
        return _error("fetch trending repos", exc)


@mcp.tool()
def get_repo_details(owner: str = "", repo: str = "") -> str:
    """Get detailed information about a specific GitHub repository.

    Args:
        owner: Repository owner (e.g. 'google', 'facebook').
        repo: Repository name (e.g. 'adk-python', 'react').

    Returns:
        JSON string with detailed repository information.
    """
    if not owner or not repo:
        return json.dumps({"status": "error", "message": "owner and repo must not be empty."})

    owner, repo = owner.strip(), repo.strip()

    try:
        r = _gh_request(f"repos/{owner}/{repo}")

        return json.dumps({
            "status": "success", "source": "github",
            "repository": {
                "name": r.get("full_name"),
                "description": r.get("description", ""),
                "stars": r.get("stargazers_count", 0),
                "forks": r.get("forks_count", 0),
                "open_issues": r.get("open_issues_count", 0),
                "language": r.get("language", "N/A"),
                "license": (r.get("license") or {}).get("name", "N/A"),
                "topics": r.get("topics", []),
                "url": r.get("html_url"),
            },
        })
    except requests.RequestException as exc:
        return _error(f"fetch repo '{owner}/{repo}'", exc)


# ── Hacker News Tools ───────────────────────────────────────────────


@mcp.tool()
def get_hn_top_stories(limit: int = 10) -> str:
    """Get top stories from Hacker News right now.

    Args:
        limit: Number of stories to return (1-20, default 10).

    Returns:
        JSON string with top Hacker News stories including title, score, and URL.
    """
    try:
        limit = max(1, min(limit, 20))
        ids = _hn_request("topstories.json")[:limit]

        stories = []
        for sid in ids:
            item = _hn_request(f"item/{sid}.json")
            if item:
                stories.append({
                    "title": item.get("title", ""),
                    "score": item.get("score", 0),
                    "author": item.get("by", ""),
                    "url": item.get("url", f"https://news.ycombinator.com/item?id={sid}"),
                    "comments": item.get("descendants", 0),
                    "hn_link": f"https://news.ycombinator.com/item?id={sid}",
                })

        return json.dumps({
            "status": "success", "source": "hackernews",
            "type": "top", "count": len(stories), "stories": stories,
        })
    except requests.RequestException as exc:
        return _error("fetch HN top stories", exc)


@mcp.tool()
def get_hn_ask_stories(limit: int = 10) -> str:
    """Get latest Ask HN stories (community questions and discussions).

    Args:
        limit: Number of stories to return (1-15, default 10).

    Returns:
        JSON string with Ask HN stories.
    """
    try:
        limit = max(1, min(limit, 15))
        ids = _hn_request("askstories.json")[:limit]

        stories = []
        for sid in ids:
            item = _hn_request(f"item/{sid}.json")
            if item:
                stories.append({
                    "title": item.get("title", ""),
                    "score": item.get("score", 0),
                    "author": item.get("by", ""),
                    "comments": item.get("descendants", 0),
                    "text": (item.get("text", "") or "")[:200],
                    "hn_link": f"https://news.ycombinator.com/item?id={sid}",
                })

        return json.dumps({
            "status": "success", "source": "hackernews",
            "type": "ask", "count": len(stories), "stories": stories,
        })
    except requests.RequestException as exc:
        return _error("fetch HN ask stories", exc)


if __name__ == "__main__":
    mcp.run(transport="sse", port=int(os.environ.get("PORT", 8080)))
