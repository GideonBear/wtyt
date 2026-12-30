from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from unittest.mock import MagicMock

from wtyt.yamtrack import Api, History, Media, MediaType, Source, Status


def make_api(url: str = "https://yamtrack.example.com") -> Api:
    return Api(url, token="test-token")  # ruff:ignore[hardcoded-password-argument]


def make_response(payload: object = None) -> MagicMock:
    resp = MagicMock()
    resp.json.return_value = payload
    return resp


def test_create_manual_comic() -> None:
    api = make_api()
    api.session.post = MagicMock(return_value=make_response())

    api.create(
        media_type=MediaType.Comic,
        title="Hand Jumper",
        image_url="https://paste.example.com/thumb.jpg",
        status=Status.Planning,
        notes="Structured data",
    )

    api.session.post.assert_called_once_with(
        "https://yamtrack.example.com/api/v1/media/comic/",
        json={
            "source": "manual",
            "title": "Hand Jumper",
            "image": "https://paste.example.com/thumb.jpg",
            "status": 0,
            "notes": "Structured data",
        },
        headers={"Authorization": "Bearer test-token"},
    )


def test_create_omits_empty_notes() -> None:
    api = make_api("https://yamtrack.example.com/sub/")
    api.session.post = MagicMock(return_value=make_response())

    api.create(
        media_type=MediaType.Comic,
        title="Hand Jumper",
        image_url="https://paste.example.com/thumb.jpg",
        status=Status.Completed,
        notes=None,
    )

    api.session.post.assert_called_once_with(
        "https://yamtrack.example.com/sub/api/v1/media/comic/",
        json={
            "source": "manual",
            "title": "Hand Jumper",
            "image": "https://paste.example.com/thumb.jpg",
            "status": 3,
        },
        headers={"Authorization": "Bearer test-token"},
    )


def test_media_paginates_and_parses() -> None:
    page1 = {
        "pagination": {
            "total": 2,
            "limit": 200,
            "offset": 0,
            "next": "http://internal/api/v1/media/comic/?limit=200&offset=1",
            "previous": None,
        },
        "results": [
            {
                "item": {
                    "media_id": "1",
                    "source": "manual",
                    "media_type": "comic",
                    "title": "First",
                    "image": "https://paste.example.com/1.jpg",
                    "season_number": None,
                    "episode_number": None,
                },
                "score": 8.5,
                "status": 3,
                "notes": "hello",
                "start_date": None,
                "end_date": None,
                "progress": 10,
                "created_at": "2026-01-15T15:33:03Z",
                "progressed_at": None,
            }
        ],
    }
    page2 = {
        "pagination": {
            "total": 2,
            "limit": 200,
            "offset": 1,
            "next": None,
            "previous": "http://internal/api/v1/media/comic/?limit=200&offset=0",
        },
        "results": [
            {
                "item": {
                    "media_id": "2",
                    "source": "comicvine",
                    "media_type": "comic",
                    "title": "Second",
                    "image": "https://paste.example.com/2.jpg",
                    "season_number": None,
                    "episode_number": None,
                },
                "score": None,
                "status": 3,
                "notes": None,
                "start_date": None,
                "end_date": None,
                "progress": None,
                "created_at": None,
                "progressed_at": None,
            }
        ],
    }

    api = make_api()
    api.session.get = MagicMock(
        side_effect=[make_response(page1), make_response(page2)]
    )

    items = list(api.media(MediaType.Comic, status=Status.Completed))

    assert items == [
        Media(
            media_id="1",
            source=Source.Manual,
            media_type=MediaType.Comic,
            title="First",
            image="https://paste.example.com/1.jpg",
            season_number=None,
            episode_number=None,
            score=Decimal("8.5"),
            status=Status.Completed,
            notes="hello",
            start_date=None,
            end_date=None,
            progress=10,
            created_at=datetime(2026, 1, 15, 15, 33, 3, tzinfo=UTC),
            progressed_at=None,
        ),
        Media(
            media_id="2",
            source=Source.Comicvine,
            media_type=MediaType.Comic,
            title="Second",
            image="https://paste.example.com/2.jpg",
            season_number=None,
            episode_number=None,
            score=None,
            status=Status.Completed,
            notes="",
            start_date=None,
            end_date=None,
            progress=None,
            created_at=None,
            progressed_at=None,
        ),
    ]
    assert api.session.get.call_count == 2
    assert api.session.get.call_args_list[0].kwargs == {
        "params": {"limit": 200, "offset": 0, "status": 3},
        "headers": {"Authorization": "Bearer test-token"},
    }
    assert api.session.get.call_args_list[1].kwargs == {
        "params": {"limit": 200, "offset": 1, "status": 3},
        "headers": {"Authorization": "Bearer test-token"},
    }


def test_history_paginates_and_parses() -> None:
    page = {
        "pagination": {
            "total": 2,
            "limit": 200,
            "offset": 0,
            "next": None,
            "previous": None,
        },
        "results": [
            {
                "consumption_id": 2,
                "created": "2026-03-19T10:31:55Z",
                "score": None,
                "progress": 5,
                "progressed_at": None,
                "status": 1,
                "start_date": None,
                "end_date": None,
                "notes": None,
            },
            {
                "consumption_id": 1,
                "created": "2026-01-15T15:33:03Z",
                "score": 9.0,
                "progress": 20,
                "progressed_at": None,
                "status": 3,
                "start_date": None,
                "end_date": None,
                "notes": "original notes",
            },
        ],
    }

    api = make_api()
    api.session.get = MagicMock(return_value=make_response(page))

    entries = list(api.history(MediaType.Comic, Source.Manual, "42"))

    assert entries == [
        History(
            consumption_id=2,
            created_at=datetime(2026, 3, 19, 10, 31, 55, tzinfo=UTC),
            score=None,
            status=Status.InProgress,
            notes="",
            start_date=None,
            end_date=None,
            progress=5,
            progressed_at=None,
        ),
        History(
            consumption_id=1,
            created_at=datetime(2026, 1, 15, 15, 33, 3, tzinfo=UTC),
            score=Decimal("9.0"),
            status=Status.Completed,
            notes="original notes",
            start_date=None,
            end_date=None,
            progress=20,
            progressed_at=None,
        ),
    ]
    api.session.get.assert_called_once_with(
        "https://yamtrack.example.com/api/v1/media/comic/manual/42/history/",
        params={"limit": 200, "offset": 0},
        headers={"Authorization": "Bearer test-token"},
    )
