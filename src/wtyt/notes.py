from __future__ import annotations

from typing import TYPE_CHECKING


if TYPE_CHECKING:
    from collections.abc import Collection

    from wtyt.yamtrack import Api, Media, Status


HEADER = "Structured data follows. If you want to add a note, add it above this line."


def make_notes(data: dict[str, str]) -> str:
    for key in data:
        if ":" in key:
            msg = f"Bad key '{key}' for make_notes. Avoid colons."
            raise ValueError(msg)
    return "\n".join([HEADER] + [f"{k}: {v}" for k, v in data.items()])


def parse_notes(notes: str) -> dict[str, str] | None:
    data = {}
    lines = iter(notes.splitlines())
    for line in lines:
        if line == HEADER:
            break
    else:
        return None

    for line in lines:
        k, v = line.split(": ", maxsplit=1)
        data[k] = v

    return data


def comic_notes(
    api: Api, media: Media, statuses: Collection[Status] | None = None
) -> dict[str, str] | None:
    note_data = parse_notes(media.notes)
    if (not statuses or media.status in statuses) and note_data is not None:
        return note_data
    entries = list(api.history(media.media_type, media.source, media.media_id))
    if statuses and not any(h.status in statuses for h in entries):
        return None
    if note_data is not None:
        return note_data
    return next((d for h in entries if (d := parse_notes(h.notes)) is not None), None)
