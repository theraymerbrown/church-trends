"""
One-time (then cached) resolution of each church's YouTube channel ID.
Runs on GitHub Actions where youtube.com/googleapis.com are reachable.
Writes resolved channel_id values back into churches.json so this only
does real API work for entries that are still null.
"""
import json
import os
import sys
from googleapiclient.discovery import build

CHURCHES_PATH = os.path.join(os.path.dirname(__file__), "churches.json")


def main():
    api_key = os.environ.get("YOUTUBE_API_KEY")
    if not api_key:
        print("YOUTUBE_API_KEY not set", file=sys.stderr)
        sys.exit(1)

    youtube = build("youtube", "v3", developerKey=api_key)

    with open(CHURCHES_PATH) as f:
        churches = json.load(f)

    changed = False
    for church in churches:
        if church.get("channel_id"):
            continue
        resp = youtube.search().list(
            part="snippet",
            q=church["search_query"],
            type="channel",
            maxResults=1,
        ).execute()
        items = resp.get("items", [])
        if not items:
            print(f"WARNING: no channel found for {church['name']}", file=sys.stderr)
            continue
        channel_id = items[0]["snippet"]["channelId"]
        found_title = items[0]["snippet"]["title"]
        church["channel_id"] = channel_id
        church["resolved_channel_title"] = found_title
        changed = True
        print(f"Resolved {church['name']} -> {found_title} ({channel_id})")

    if changed:
        with open(CHURCHES_PATH, "w") as f:
            json.dump(churches, f, indent=2)
        print("churches.json updated")
    else:
        print("No changes needed")


if __name__ == "__main__":
    main()
