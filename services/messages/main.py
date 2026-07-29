import os

import pymysql
import requests
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Messages API", version="1.0.0")

DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = "db_messages"
AUTHORIZER_URL = os.getenv("AUTHORIZER_URL", "http://127.0.0.1:8007")


class MessagePayload(BaseModel):
    message: str


def connect(use_database: bool = True):
    args = {
        "host": DB_HOST,
        "user": DB_USER,
        "password": DB_PASSWORD,
        "cursorclass": pymysql.cursors.DictCursor,
    }
    if use_database:
        args["database"] = DB_NAME
    return pymysql.connect(**args)


def initialize() -> None:
    connection = connect(False)
    try:
        with connection.cursor() as cursor:
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}`")
        connection.commit()
    finally:
        connection.close()

    connection = connect(True)
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS messages (
                    id INT PRIMARY KEY AUTO_INCREMENT,
                    message TEXT NOT NULL
                )
                """
            )
        connection.commit()
    finally:
        connection.close()


def require_key(api_key: str | None, consume: bool = True) -> None:
    if not api_key:
        raise HTTPException(status_code=403, detail="Clé API requise")
    try:
        response = requests.get(f"{AUTHORIZER_URL}/apiKey/{api_key}", timeout=5)
    except requests.RequestException as exc:
        raise HTTPException(status_code=503, detail="Service d'autorisation indisponible") from exc
    if response.status_code != 200:
        raise HTTPException(status_code=403, detail="Clé API invalide")
    if consume:
        response = requests.post(f"{AUTHORIZER_URL}/apiKey/consume/{api_key}", timeout=5)
        if response.status_code == 401:
            raise HTTPException(status_code=401, detail="Crédits insuffisants")
        if response.status_code != 200:
            raise HTTPException(status_code=403, detail="Clé API invalide")


@app.on_event("startup")
def startup() -> None:
    initialize()


@app.get("/health")
def health():
    return {"status": "ok", "service": "messages"}


@app.post("/messages")
def create_message(payload: MessagePayload, authorization: str | None = Header(default=None)):
    require_key(authorization)
    connection = connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute("INSERT INTO messages (message) VALUES (%s)", (payload.message,))
            message_id = cursor.lastrowid
        connection.commit()
        return {"message": "Message ajouté", "message_id": message_id}
    finally:
        connection.close()


@app.get("/messages")
def list_messages(authorization: str | None = Header(default=None)):
    require_key(authorization)
    connection = connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT * FROM messages ORDER BY id")
            return {"messages": cursor.fetchall()}
    finally:
        connection.close()


@app.get("/messages/{message_id}")
def get_message(message_id: int, authorization: str | None = Header(default=None)):
    require_key(authorization)
    connection = connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT * FROM messages WHERE id=%s", (message_id,))
            message = cursor.fetchone()
            if not message:
                raise HTTPException(status_code=404, detail="Message non trouvé")
            return message
    finally:
        connection.close()


@app.put("/messages/{message_id}")
def update_message(message_id: int, payload: MessagePayload, authorization: str | None = Header(default=None)):
    require_key(authorization)
    connection = connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute("UPDATE messages SET message=%s WHERE id=%s", (payload.message, message_id))
            if cursor.rowcount == 0:
                raise HTTPException(status_code=404, detail="Message non trouvé")
        connection.commit()
        return {"message": "Message mis à jour"}
    finally:
        connection.close()


@app.delete("/messages/{message_id}")
def delete_message(message_id: int, authorization: str | None = Header(default=None)):
    require_key(authorization)
    connection = connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute("DELETE FROM messages WHERE id=%s", (message_id,))
            if cursor.rowcount == 0:
                raise HTTPException(status_code=404, detail="Message non trouvé")
        connection.commit()
        return {"message": "Message supprimé"}
    finally:
        connection.close()
