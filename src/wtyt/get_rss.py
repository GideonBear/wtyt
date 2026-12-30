from __future__ import annotations

import json

import requests

from wtyt import config, rustypaste, yamtrack
from wtyt.notes import comic_notes
from wtyt.yamtrack import MediaType, Source, Status


ytapi = yamtrack.Api(config.yamtrack_url)


def fetch_error(url: str) -> str | None:
    try:
        r = requests.get(url)
    except requests.RequestException as e:
        return str(e)
    return None if r.ok else f"HTTP {r.status_code}"


def main() -> int:
    urls = []
    feeds = set()
    for x in ytapi.media(MediaType.Comic):
        if (
            x.source != Source.Manual
            or (note_data := comic_notes(ytapi, x, (Status.Completed,))) is None
        ):
            continue
        url = note_data["rss"]
        feeds.add(url)
        err = fetch_error(url)
        ignored = url in config.ignored_feeds
        if err is None:
            urls.append(url)
            if ignored:
                print(f"WARNING: {url} works again, remove it from ignored_feeds")
        elif not ignored:
            print(
                f"WARNING: skipping {url} ({err}),"
                " add it to ignored_feeds to silence this"
            )
    for url in config.ignored_feeds:
        if url not in feeds:
            print(
                f"WARNING: {url} is no longer in Yamtrack, remove it from ignored_feeds"
            )
    contents = json.dumps({"urls": urls})

    rustypaste.put("comics-rss.txt", contents)

    return 0
