"""
Lightweight MVP topic extraction. Reads the untouched raw transcript archive
(data/raw/<church_slug>/<video_id>.json) and produces a single aggregated
dataset (data/processed/topics.json) that the dashboard builder consumes.

Deliberately simple for Phase 1: word frequency (stopword-filtered) and
scripture-citation counts, per church and overall. No ML models, no
external calls -- keeps this step fast and free to run in CI every week.
Nothing here ever modifies the raw files.
"""
import json
import os
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone

BASE_DIR = os.path.dirname(__file__)
RAW_DIR = os.path.join(BASE_DIR, "..", "data", "raw")
OUT_PATH = os.path.join(BASE_DIR, "..", "data", "processed", "topics.json")

STOPWORDS = set("""
a about above after again against all am an and any are aren't as at be
because been before being below between both but by can't cannot could
couldn't did didn't do does doesn't doing don't down during each few for
from further had hadn't has hasn't have haven't having he he'd he'll he's
her here here's hers herself him himself his how how's i i'd i'll i'm i've
if in into is isn't it it's its itself just let's me more most mustn't my
myself no nor not now of off on once only or other ought our ours ourselves
out over own same shan't she she'd she'll she's should shouldn't so some
such than that that's the their theirs them themselves then there there's
these they they'd they'll they're they've this those through to too under
until up very was wasn't we we'd we'll we're we've were weren't what what's
when when's where where's which while who who's whom why why's will with
won't would wouldn't you you'd you'll you're you've your yours yourself
yourselves it's im youre thats gonna gotta going know just really like
things thing lot okay yeah amen god's um uh oh so
""".split())

SCRIPTURE_PATTERN = re.compile(
    r"\b([1-3]?\s?[A-Z][a-zA-Z]+)\s(\d{1,3}):(\d{1,3})(?:-(\d{1,3}))?\b"
)

WORD_PATTERN = re.compile(r"[a-zA-Z']+")


def slugify(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def word_freq(text, top_n=200):
    words = [w.lower() for w in WORD_PATTERN.findall(text)]
    words = [w for w in words if w not in STOPWORDS and len(w) > 2]
    return Counter(words).most_common(top_n)


def scripture_citations(text):
    return Counter(
        f"{m.group(1).strip()} {m.group(2)}:{m.group(3)}" + (f"-{m.group(4)}" if m.group(4) else "")
        for m in SCRIPTURE_PATTERN.finditer(text)
    )


def main():
    if not os.path.isdir(RAW_DIR):
        print("No raw data yet -- nothing to process")
        return

    overall_words = Counter()
    overall_scripture = Counter()
    by_church_words = defaultdict(Counter)
    by_church_scripture = defaultdict(Counter)
    church_meta = {}
    video_index = []

    for church_slug in sorted(os.listdir(RAW_DIR)):
        church_dir = os.path.join(RAW_DIR, church_slug)
        if not os.path.isdir(church_dir):
            continue
        for fname in sorted(os.listdir(church_dir)):
            if not fname.endswith(".json"):
                continue
            with open(os.path.join(church_dir, fname)) as f:
                record = json.load(f)

            church_meta[church_slug] = {
                "name": record["church"],
                "city": record.get("city", ""),
                "denomination": record.get("denomination", ""),
            }

            if not record.get("transcript_raw"):
                continue

            text = " ".join(seg.get("text", "") for seg in record["transcript_raw"])

            wf = word_freq(text)
            sc = scripture_citations(text)

            overall_words.update(dict(wf))
            overall_scripture.update(sc)
            by_church_words[church_slug].update(dict(wf))
            by_church_scripture[church_slug].update(sc)

            video_index.append({
                "church_slug": church_slug,
                "church": record["church"],
                "video_id": record["video_id"],
                "title": record["title"],
                "published_at": record["published_at"],
                "top_words": [w for w, _ in word_freq(text, top_n=15)],
                "scripture_refs": list(sc.keys()),
            })

    output = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "churches": church_meta,
        "word_freq_overall": overall_words.most_common(150),
        "word_freq_by_church": {k: v.most_common(75) for k, v in by_church_words.items()},
        "scripture_overall": overall_scripture.most_common(50),
        "scripture_by_church": {k: v.most_common(25) for k, v in by_church_scripture.items()},
        "videos": video_index,
    }

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w") as f:
        json.dump(output, f, indent=2)
    print(f"Wrote {OUT_PATH}: {len(video_index)} videos, {len(church_meta)} churches")


if __name__ == "__main__":
    main()
