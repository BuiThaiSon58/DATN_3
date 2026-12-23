"""Persistence for browser-scoped conversations and document references."""

from contextlib import closing
import hashlib
import json
from pathlib import Path
import re
import secrets
import sqlite3

from fastapi import HTTPException, Request, Response

from .documents.storage import storage_root


def browser_id(request: Request, response: Response) -> str:
    token = request.cookies.get("chatbot_browser", "")
    if not re.fullmatch("[a-f0-9]{64}", token):
        token = secrets.token_hex(32)
        response.set_cookie("chatbot_browser", token, httponly=True, samesite="lax",
                            secure=request.url.scheme == "https", max_age=365 * 86400)
    return hashlib.sha256(token.encode()).hexdigest()


class SQLiteRepository:
    def __init__(self, root: Path):
        root.mkdir(parents=True, exist_ok=True)
        self.path = root / "chatbot.sqlite3"
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS records (
                owner TEXT, id TEXT, revision INTEGER, data TEXT,
                PRIMARY KEY(owner, id))""")

    def list(self, owner: str, *, include_messages: bool = True) -> list[dict]:
        with closing(sqlite3.connect(self.path)) as db:
            query = ("SELECT data FROM records WHERE owner=?" if include_messages else
                     "SELECT json_remove(data, '$.messages', '$.tasks') FROM records WHERE owner=?")
            rows = db.execute(query, (owner,))
            return [json.loads(data) for (data,) in rows]

    def get(self, owner: str, key: str) -> dict | None:
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute("SELECT data FROM records WHERE owner=? AND id=?", (owner, key)).fetchone()
            return json.loads(row[0]) if row else None

    def put(self, owner: str, key: str, data: dict, revision: int | None = None) -> bool:
        payload = json.dumps(data, ensure_ascii=False)
        with closing(sqlite3.connect(self.path)) as db, db:
            if revision is None:
                result = db.execute("INSERT OR IGNORE INTO records VALUES (?,?,0,?)", (owner, key, payload))
            else:
                result = db.execute("""UPDATE records SET revision=revision+1, data=?
                    WHERE owner=? AND id=? AND revision=?""", (payload, owner, key, revision))
            return result.rowcount == 1

    def delete(self, owner: str, key: str) -> bool:
        with closing(sqlite3.connect(self.path)) as db, db:
            return db.execute("DELETE FROM records WHERE owner=? AND id=?", (owner, key)).rowcount == 1


class MongoRepository:
    def __init__(self, database):
        self.records = database.chatbot_records
        self.records.create_index([("owner", 1), ("id", 1)], unique=True)

    def list(self, owner: str, *, include_messages: bool = True) -> list[dict]:
        projection = None if include_messages else {"data.messages": 0, "data.tasks": 0}
        return [row["data"] for row in self.records.find({"owner": owner}, projection)]

    def get(self, owner: str, key: str) -> dict | None:
        row = self.records.find_one({"owner": owner, "id": key})
        return row["data"] if row else None

    def put(self, owner: str, key: str, data: dict, revision: int | None = None) -> bool:
        query = {"owner": owner, "id": key}
        if revision is None:
            return self.records.update_one(query, {"$setOnInsert": {"data": data, "revision": 0}},
                                           upsert=True).upserted_id is not None
        query["revision"] = revision
        result = self.records.update_one(query, {"$set": {"data": data}, "$inc": {"revision": 1}})
        return result.matched_count == 1

    def delete(self, owner: str, key: str) -> bool:
        return self.records.delete_one({"owner": owner, "id": key}).deleted_count == 1


def repository(request: Request) -> SQLiteRepository | MongoRepository:
    return getattr(request.app.state, "repository", None) or SQLiteRepository(storage_root())


def require_record(store, owner: str, key: str) -> dict:
    record = store.get(owner, key)
    if record is None:
        raise HTTPException(404, "Không tìm thấy dữ liệu trong trình duyệt này.")
    return record
