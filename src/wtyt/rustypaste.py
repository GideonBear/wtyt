from __future__ import annotations

import functools
import subprocess
from http import HTTPStatus

import requests

from wtyt import config


@functools.cache
def _auth() -> str:
    return (
        subprocess
        .run(("rbw", "get", "rustypaste"), stdout=subprocess.PIPE, check=True)
        .stdout.decode()
        .strip()
    )


def put(filename: str, contents: str | bytes) -> str:
    auth = _auth()
    r = requests.delete(
        f"{config.rustypaste_url}/{filename}", headers={"Authorization": auth}
    )
    if r.status_code != HTTPStatus.NOT_FOUND:
        r.raise_for_status()
    r = requests.post(
        config.rustypaste_url,
        headers={"Authorization": auth, "filename": filename},
        files={"file": contents},
    )
    r.raise_for_status()
    return r.text.strip()
