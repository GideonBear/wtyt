from __future__ import annotations

import json

from wtyt import config, rustypaste, yamtrack
from wtyt.notes import parse_notes
from wtyt.yamtrack import MediaType, Source, Status


ytapi = yamtrack.Api(config.yamtrack_url)


def main() -> int:
    urls = [
        note_data["rss"]
        for x in ytapi.export()
        if x.source == Source.Manual
        and x.media_type == MediaType.Comic
        and x.status == Status.Completed
        and (note_data := parse_notes(x.notes)) is not None
    ]
    contents = json.dumps({"urls": urls})

    rustypaste.put("comics-rss.txt", contents)

    return 0
