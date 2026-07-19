"""
Weekly ingestion job. For each church:
  1. List recent uploads from their channel's uploads playlist (cheap: 1 API unit/call).
  2. Filter to videos published in the lookback window (default 4 weeks for backfill,
     otherwise since last run).
  3. Pull the raw caption transcript for each video via youtube-transcript-api
     (no API quota cost -- separate free endpoint).
  4. Store the RAW, UNMODIFIED transcript + metadata as one JSON file per video
     under data/raw/<church_slug>/<video_id>.json. Nothing here touches topic
     extraction -- this is the untouched archive layer.

Safe to re-run: skips videos already saved.
"""
import json
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone

from googleapiclient.discovery import build
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import TranscriptsDisabled, NoTranscriptFound

BASE_DIR = os.path.dirname(__file__)
CHURCHES_PATH = os.path.join(BASE_DIR, "churches.json")
RAW_DIR = os.path.join(BASE_DIR, "..", "data", "raw")

LOOKBACK_DAYS = int(os.environ.get("LOOKBACK_DAYS", "28"))  # 4 weeks default for backfill


def slugify(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def get_uploads_playlist_id(youtube, channel_id):
    resp = youtube.channels().list(part="contentDetails", id=channel_id).execute()
    items = resp.get("items", [])
    if not items:
        return None
    return items[0]["contentDetails"]["relatedPlaylists"]["uploads"]


def list_recent_videos(youtube, uploads_playlist_id, cutoff):
    videos = []
    page_token = None
    while True:
        resp = youtube.playlistItems().list(
            part="snippet,contentDetails",
            playlistId=uploads_playlist_id,
            maxResults=50,
            pageToken=page_token,
        ).execute()
        stop = False
        for item in resp.get("items", []):
            published = datetime.fromisoformat(
                item["contentDetails"]["videoPublishedAt"].replace("Z", "+00:00")
            )
            if published < cutoff:
                stop = True
                continue
            videos.append({
                "video_id": item["contentDetails"]["videoId"],
                "title": item["snippet"]["title"],
                "published_at": item["contentDetails"]["videoPublishedAt"],
            })
        page_token = resp.get("nextPageToken")
        if stop or not page_token:
            break
    return videos


def fetch_transcript(video_id):
    try:
        segments = YouTubeTranscriptApi.get_transcript(video_id)
    except (TranscriptsDisabled, NoTranscriptFound):
        return None
    except Exception as e:
        print(f"  transcript error for {video_id}: {e}", file=sys.stderr)
        return None
    return segments


def main():
    api_key = os.environ.get("YOUTUBE_API_KEY")
    if not api_key:
        print("YOUTUBE_API_KEY not set", file=sys.stderr)
        sys.exit(1)

    youtube = build("youtube", "v3", developerKey=api_key)
    cutoff = datetime.now(timezone.utc) - timedelta(days=LOOKBACK_DAYS)

    with open(CHURCHES_PATH) as f:
        churches = json.load(f)

    for church in churches:
        if not church.get("channel_id"):
            print(f"SKIP {church['name']}: no channel_id resolved yet")
            continue

        slug = slugify(church["name"])
        church_dir = os.path.join(RAW_DIR, slug)
        os.makedirs(church_dir, exist_ok=True)

        try:
            uploads_id = get_uploads_playlist_id(youtube, church["channel_id"])
        except Exception as e:
            print(f"ERROR {church['name']}: {e}", file=sys.stderr)
            continue
        if not uploads_id:
            print(f"WARNING {church['name']}: could not resolve uploads playlist")
            continue

        videos = list_recent_videos(youtube, uploads_id, cutoff)
        print(f"{church['name']}: {len(videos)} videos in lookback window")

        for video in videos:
            out_path = os.path.join(church_dir, f"{video['video_id']}.json")
            if os.path.exists(out_path):
                continue  # already captured, never overwrite raw archive

            transcript = fetch_transcript(video["video_id"])
            record = {
                "church": church["name"],
                "city": church["city"],
                "denomination": church["denomination"],
                "video_id": video["video_id"],
                "title": video["title"],
                "published_at": video["published_at"],
                "fetched_at": datetime.now(timezone.utc).isoformat(),
                "transcript_available": transcript is not None,
                "transcript_raw": transcript,  # untouched, as returned by the API
            }
            with open(out_path, "w") as f:
                json.dump(record, f, indent=2)
            print(f"  saved {video['video_id']} (transcript={'yes' if transcript else 'no'})")
            time.sleep(0.5)  # be polite


if __name__ == "__main__":
    main()
