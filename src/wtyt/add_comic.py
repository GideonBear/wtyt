from __future__ import annotations

import argparse
from argparse import ArgumentParser

from wtyt import config, rustypaste, yamtrack
from wtyt.notes import make_notes
from wtyt.webtoon import Comic, ComicId
from wtyt.yamtrack import MediaType, Status


ytapi = yamtrack.Api(config.yamtrack_url)


class Args(argparse.Namespace):
    link: str
    # status: Status


def parse_args() -> Args:
    parser = ArgumentParser()
    parser.add_argument("link", type=str)
    parser.add_argument("--image", action="store_true")
    # group = parser.add_mutually_exclusive_group(required=True)
    # group.add_argument(
    #     "-c", "--completed", action="store_const", dest="status",
    #     const=Status.Completed
    # )
    # group.add_argument(
    #     "-i",
    #     "--in-progress",
    #     action="store_const",
    #     dest="status",
    #     const=Status.InProgress,
    # )
    # group.add_argument(
    #     "-p", "--planning", action="store_const", dest="status", const=Status.Planning
    # )
    # group.add_argument(
    #     "-a", "--paused", action="store_const", dest="status", const=Status.Paused
    # )
    # group.add_argument(
    #     "-d", "--dropped", action="store_const", dest="status", const=Status.Dropped
    # )
    return parser.parse_args(namespace=Args())


def main() -> int:
    args = parse_args()

    comic = Comic.get(ComicId.from_link(args.link))

    thumb, ext = comic.thumb()
    image_url = rustypaste.put(f"wtyt-thumb-{comic.no.slug}{ext}", thumb)
    if args.image:
        print(image_url)
        return 0

    ytapi.create(
        media_type=MediaType.Comic,
        title=comic.title,
        image_url=image_url,
        status=Status.Planning,
        notes=make_notes({"link": comic.link, "rss": comic.rss}),
    )

    return 0
