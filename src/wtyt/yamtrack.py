from __future__ import annotations

import functools
import subprocess
import urllib.parse
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import TYPE_CHECKING, Self, TypedDict

from requests import Session


if TYPE_CHECKING:
    from collections.abc import Iterator


MAX_RESULT_LIMIT = 200


@functools.cache
def _auth() -> str:
    return (
        subprocess
        .run(("rbw", "get", "Yamtrack API token"), stdout=subprocess.PIPE, check=True)
        .stdout.decode()
        .strip()
    )


class MediaType(Enum):
    Tv = "tv"
    Season = "season"
    Episode = "episode"
    Movie = "movie"
    Anime = "anime"
    Manga = "manga"
    Game = "game"
    Book = "book"
    Comic = "comic"
    Boardgame = "boardgame"


class Status(Enum):
    Planning = 0
    InProgress = 1
    Paused = 2
    Completed = 3
    Dropped = 4


class Source(Enum):
    Tmdb = "tmdb"
    Mal = "mal"
    Anilist = "anilist"
    Mangaupdates = "mangaupdates"
    Igdb = "igdb"
    Openlibrary = "openlibrary"
    Hardcover = "hardcover"
    Comicvine = "comicvine"
    Bgg = "bgg"
    Manual = "manual"


class ItemJson(TypedDict):
    media_id: str
    source: str
    media_type: str
    title: str
    image: str
    season_number: int | None
    episode_number: int | None


class MediaJson(TypedDict):
    item: ItemJson
    score: float | None
    status: int | None
    notes: str | None
    start_date: str | None
    end_date: str | None
    progress: int | None
    created_at: str | None
    progressed_at: str | None


class PaginationJson(TypedDict):
    total: int
    limit: int
    offset: int
    next: str | None
    previous: str | None


class PaginatedMediaJson(TypedDict):
    pagination: PaginationJson
    results: list[MediaJson]


class HistoryJson(TypedDict):
    consumption_id: int
    created: str | None
    score: float | None
    progress: int | None
    progressed_at: str | None
    status: int | None
    start_date: str | None
    end_date: str | None
    notes: str | None


class PaginatedHistoryJson(TypedDict):
    pagination: PaginationJson
    results: list[HistoryJson]


class Api:
    def __init__(self, url: str, token: str | None = None) -> None:
        self.url = url.rstrip("/") + "/"
        self._token = token
        self.session = Session()

    def _headers(self) -> dict[str, str]:
        token = _auth() if self._token is None else self._token
        return {"Authorization": f"Bearer {token}"}

    def create(
        self,
        media_type: MediaType,
        title: str,
        image_url: str,
        status: Status,
        notes: str | None = None,
    ) -> None:
        url = urllib.parse.urljoin(self.url, f"api/v1/media/{media_type.value}/")
        data: dict[str, str | int] = {
            "source": Source.Manual.value,
            "title": title,
            "image": image_url,
            "status": status.value,
        }
        if notes:
            data["notes"] = notes
        r = self.session.post(url, json=data, headers=self._headers())
        r.raise_for_status()

    def media(
        self,
        media_type: MediaType | None = None,
        *,
        status: Status | None = None,
    ) -> Iterator[Media]:
        path = (
            "api/v1/media/"
            if media_type is None
            else f"api/v1/media/{media_type.value}/"
        )
        url = urllib.parse.urljoin(self.url, path)
        offset = 0
        while True:
            params: dict[str, int] = {"limit": MAX_RESULT_LIMIT, "offset": offset}
            if status is not None:
                params["status"] = status.value
            r = self.session.get(url, params=params, headers=self._headers())
            r.raise_for_status()
            data: PaginatedMediaJson = r.json()
            results = data["results"]
            for entry in results:
                yield Media.from_json(entry)
            offset += len(results)
            if not results or offset >= data["pagination"]["total"]:
                break

    def history(
        self,
        media_type: MediaType,
        source: Source,
        media_id: str,
    ) -> Iterator[History]:
        url = urllib.parse.urljoin(
            self.url,
            f"api/v1/media/{media_type.value}/{source.value}/{media_id}/history/",
        )
        offset = 0
        while True:
            params = {"limit": MAX_RESULT_LIMIT, "offset": offset}
            r = self.session.get(url, params=params, headers=self._headers())
            r.raise_for_status()
            data: PaginatedHistoryJson = r.json()
            results = data["results"]
            for entry in results:
                yield History.from_json(entry)
            offset += len(results)
            if not results or offset >= data["pagination"]["total"]:
                break


@dataclass
class Media:
    media_id: str
    source: Source
    media_type: MediaType
    title: str
    image: str
    season_number: int | None
    episode_number: int | None
    score: Decimal | None
    status: Status | None
    notes: str
    start_date: datetime | None
    end_date: datetime | None
    progress: int | None
    created_at: datetime | None
    progressed_at: datetime | None

    @classmethod
    def from_json(cls, data: MediaJson) -> Self:
        item = data["item"]
        score = data["score"]
        status = data["status"]
        start_date = data["start_date"]
        end_date = data["end_date"]
        created_at = data["created_at"]
        progressed_at = data["progressed_at"]
        return cls(
            media_id=item["media_id"],
            source=Source(item["source"]),
            media_type=MediaType(item["media_type"]),
            title=item["title"],
            image=item["image"],
            season_number=item.get("season_number"),
            episode_number=item.get("episode_number"),
            score=Decimal(str(score)) if score is not None else None,
            status=Status(status) if status is not None else None,
            notes=data["notes"] or "",
            start_date=datetime.fromisoformat(start_date) if start_date else None,
            end_date=datetime.fromisoformat(end_date) if end_date else None,
            progress=data["progress"],
            created_at=datetime.fromisoformat(created_at) if created_at else None,
            progressed_at=datetime.fromisoformat(progressed_at)
            if progressed_at
            else None,
        )


@dataclass
class History:
    consumption_id: int
    created_at: datetime | None
    score: Decimal | None
    status: Status | None
    notes: str
    start_date: datetime | None
    end_date: datetime | None
    progress: int | None
    progressed_at: datetime | None

    @classmethod
    def from_json(cls, data: HistoryJson) -> Self:
        score = data["score"]
        status = data["status"]
        start_date = data["start_date"]
        end_date = data["end_date"]
        created_at = data["created"]
        progressed_at = data["progressed_at"]
        return cls(
            consumption_id=data["consumption_id"],
            created_at=datetime.fromisoformat(created_at) if created_at else None,
            score=Decimal(str(score)) if score is not None else None,
            status=Status(status) if status is not None else None,
            notes=data["notes"] or "",
            start_date=datetime.fromisoformat(start_date) if start_date else None,
            end_date=datetime.fromisoformat(end_date) if end_date else None,
            progress=data["progress"],
            progressed_at=datetime.fromisoformat(progressed_at)
            if progressed_at
            else None,
        )
