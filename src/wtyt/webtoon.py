from __future__ import annotations

import html
import mimetypes
import urllib.parse
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING, Self, TypedDict

import requests

# TODO(GideonBear): contribute upstream  # ruff:ignore[line-contains-todo]
from webtoon_api import WebtoonApi  # type: ignore[import-not-found]


if TYPE_CHECKING:
    # TODO(GideonBear): contribute upstream  # ruff:ignore[line-contains-todo]
    from webtoon_api.webtoon_api import WebtoonApiCall  # type: ignore[import-not-found]


wtapi = WebtoonApi()


@dataclass
class ComicId(ABC):
    no: int

    @property
    @abstractmethod
    def method(self) -> WebtoonApiCall: ...

    @classmethod
    def from_link(cls, link: str) -> ComicId:
        typ: type[ComicId] = (
            Canvas if link.split("/", maxsplit=5)[4] == "canvas" else Original
        )
        return typ(int(link.rsplit("=", 1)[1]))

    @property
    def slug(self) -> str:
        return f"{type(self).__name__.lower()}-{self.no}"


class Original(ComicId):
    method = wtapi.titleInfo


class Canvas(ComicId):
    method = wtapi.challengeTitleInfo


class TitleInfo(TypedDict):
    title: str
    thumbnail: str
    linkUrl: str


@dataclass
class Comic:
    no: ComicId
    _data: TitleInfo

    @classmethod
    def get(cls, no: ComicId) -> Self:
        data = no.method(
            titleNo=no.no,
            serviceZone="GLOBAL",
            language="en",
            platform="APP_ANDROID",
        )
        return cls(no, data["titleInfo"])

    @property
    def title(self) -> str:
        return html.unescape(self._data["title"])

    def thumb(self) -> tuple[bytes, str]:
        with requests.get(
            urllib.parse.urljoin(
                "https://webtoon-phinf.pstatic.net", self._data["thumbnail"]
            ),
            headers={
                "Referer": "http://m.webtoons.com/",
                "User-Agent": "nApps (Android 13; linewebtoon; 2.12.2)",
            },
        ) as r:
            r.raise_for_status()
            content_type = r.headers["Content-Type"].split(";")[0]
            ext = mimetypes.guess_extension(content_type)
            if ext is None:
                msg = f"Unknown thumbnail Content-Type: {content_type}"
                raise ValueError(msg)
            return r.content, ext

    @property
    def link(self) -> str:
        return self._data["linkUrl"]

    @property
    def rss(self) -> str:
        a, b = self.link.rsplit("/", maxsplit=1)
        _, b = b.split("?")
        if isinstance(self.no, Canvas):
            a = a.replace("canvas", "challenge", count=1)
        return f"{a}/rss?{b}"
