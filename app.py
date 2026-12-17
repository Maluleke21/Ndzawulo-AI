"""Single-user local notebook. Never bind to a public interface."""

import json
import os
import sqlite3
from contextlib import closing
from datetime import date
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from engine import analyse

app = FastAPI()
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
)


@app.middleware("http")
async def local_only(request: Request, next_handler):
    if request.headers.get("sec-fetch-site") == "cross-site":
        return Response(status_code=403)
    if request.method in ("POST", "PUT") and (
        request.headers.get("content-type") != "application/json"
        or request.headers.get("origin", str(request.base_url).rstrip("/"))
        != str(request.base_url).rstrip("/")
    ):
        return Response(status_code=403)
    response = await next_handler(request)
    response.headers["Cache-Control"] = "no-store"
    return response


class Input(BaseModel):
    raw: str = Field(max_length=12000)
    base: date


class Task(BaseModel):
    title: str = Field(min_length=1)
    source: str
    priority: Literal["Normal", "High"]
    due: date | Literal[""]
    owner: str
    done: bool


class Note(Input):
    tasks: list[Task]
    summary: str


class Notebook(BaseModel):
    revision: int
    notes: list[Note]


def connect():
    db = sqlite3.connect(os.getenv("ND_DB", "notebook.sqlite3"))
    with db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS workspace(id INTEGER PRIMARY KEY, revision INTEGER, notes TEXT)"
        )
        db.execute("INSERT OR IGNORE INTO workspace VALUES (1,0,'[]')")
    return db


@app.get("/")
def home():
    return FileResponse("index.html")


@app.get("/guest.js")
def guest_script():
    return FileResponse("guest.js", media_type="text/javascript")


@app.get("/app.js")
def script():
    return FileResponse("app.js", media_type="text/javascript")


@app.post("/guest/analyse")
@app.post("/analyse")
def extract(item: Input):
    if not any(c.isalnum() for c in item.raw):
        raise HTTPException(422, "Enter text.")
    try:
        return analyse(item.raw, item.base)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@app.get("/notebook")
def read():
    with closing(connect()) as db:
        revision, notes = db.execute(
            "SELECT revision,notes FROM workspace WHERE id=1"
        ).fetchone()
        return dict(revision=revision, notes=json.loads(notes))


@app.put("/notebook")
def save(book: Notebook):
    with closing(connect()) as db, db:
        result = db.execute(
            "UPDATE workspace SET notes=?,revision=revision+1 WHERE id=1 AND revision=?",
            (json.dumps(book.model_dump(mode="json")["notes"]), book.revision),
        )
        if not result.rowcount:
            raise HTTPException(409, "Newer edits exist. Reload before editing.")
    return dict(revision=book.revision + 1)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
