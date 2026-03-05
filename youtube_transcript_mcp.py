#!/usr/bin/env python3
"""
YouTube Transcript MCP Server

Can be used as:
  - CLI tool:  python youtube_transcript_mcp.py <youtube_url>
  - MCP server: python youtube_transcript_mcp.py --mcp
"""

import sys
import re
from urllib.parse import urlparse, parse_qs


def extract_video_id(url: str) -> str | None:
    """Extract YouTube video ID from various URL formats."""
    patterns = [
        r"(?:v=|/v/|youtu\.be/|/embed/|/shorts/)([A-Za-z0-9_-]{11})",
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return None


def get_transcript(video_id: str) -> str:
    """Fetch transcript for a YouTube video ID and return as plain text."""
    from youtube_transcript_api import YouTubeTranscriptApi, NoTranscriptFound, TranscriptsDisabled

    api = YouTubeTranscriptApi()
    transcript_list = api.list(video_id)

    # Prefer manually created transcripts, fall back to auto-generated
    try:
        transcript = transcript_list.find_manually_created_transcript(["en"])
    except NoTranscriptFound:
        try:
            transcript = transcript_list.find_generated_transcript(["en"])
        except NoTranscriptFound:
            # Take whatever is available and translate to English
            transcript = next(iter(transcript_list))
            if transcript.language_code != "en":
                transcript = transcript.translate("en")

    entries = transcript.fetch()
    lines = [entry.text for entry in entries]
    return " ".join(lines)


def run_cli(url: str) -> None:
    video_id = extract_video_id(url)
    if not video_id:
        print(f"Error: Could not extract a video ID from: {url}", file=sys.stderr)
        sys.exit(1)

    print(f"Fetching transcript for video ID: {video_id}", file=sys.stderr)
    try:
        text = get_transcript(video_id)
        print(text)
    except Exception as exc:
        print(f"Error fetching transcript: {exc}", file=sys.stderr)
        sys.exit(1)


def run_mcp_server() -> None:
    """Start an MCP server exposing a get_youtube_transcript tool."""
    from mcp.server.fastmcp import FastMCP

    mcp = FastMCP("youtube-transcript")

    @mcp.tool()
    def get_youtube_transcript(url: str) -> str:
        """Fetch and return the transcript of a YouTube video.

        Args:
            url: Full YouTube video URL (e.g. https://www.youtube.com/watch?v=...)
        """
        video_id = extract_video_id(url)
        if not video_id:
            raise ValueError(f"Could not extract a video ID from: {url}")
        return get_transcript(video_id)

    mcp.run()


if __name__ == "__main__":
    args = sys.argv[1:]

    if not args:
        print("Usage:", file=sys.stderr)
        print("  CLI:        python youtube_transcript_mcp.py <youtube_url>", file=sys.stderr)
        print("  MCP server: python youtube_transcript_mcp.py --mcp", file=sys.stderr)
        sys.exit(1)

    if args[0] == "--mcp":
        run_mcp_server()
    else:
        run_cli(args[0])
