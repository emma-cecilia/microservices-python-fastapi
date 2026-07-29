import os
import uuid

import pymysql
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Authorizer API", version="1.0.0")

DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
MASTER_KEY = os.getenv("MASTER_KEY", "change-me-before-use")
DB_NAME = "api_keys_db"


class ScopesUpdate(BaseModel):
    scopes: str


class CreditsUpdate(BaseModel):
    credits: int


class DatabaseManager:
    def connect(self, use_database: bool = True):
        args = {
            "host": DB_HOST,
            "user": DB_USER,
            "password": DB_PASSWORD,
            "cursorclass": pymysql.cursors.DictCursor,
        }
        if use_database:
            args["database"] = DB_NAME
        return pymysql.connect(**args)

    def initialize(self) -> None:
        connection = self.connect(use_database=False)
        try:
            with connection.cursor() as cursor:
                cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}`")
            connection.commit()
        finally:
            connection.close()

        connection = self.connect()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS api_keys (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        `key` VARCHAR(36) UNIQUE NOT NULL,
                        credit INT NOT NULL DEFAULT 50,
                        scopes TEXT NOT NULL
                    )
                    """
                )
            connection.commit()
        finally:
            connection.close()


db = DatabaseManager()


@app.on_event("startup")
def startup() -> None:
    db.initialize()


@app.get("/health")
def health():
    return {"status": "ok", "service": "authorizer"}


@app.post("/apiKey/create")
def create_api_key(scopes: str):
    api_key = str(uuid.uuid4())
    connection = db.connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "INSERT INTO api_keys (`key`, credit, scopes) VALUES (%s, %s, %s)",
                (api_key, 50, scopes),
            )
        connection.commit()
        return {"key": api_key, "remainingCredits": 50, "scopes": scopes}
    finally:
        connection.close()


@app.get("/apiKey/list")
def list_api_keys(authorization: str | None = Header(default=None)):
    if authorization != MASTER_KEY:
        raise HTTPException(status_code=403, detail="Clé maître invalide")

    connection = db.connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT `key`, credit, scopes FROM api_keys")
            return cursor.fetchall()
    finally:
        connection.close()


@app.get("/apiKey/{key}")
def get_api_key(key: str):
    connection = db.connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT credit, scopes FROM api_keys WHERE `key`=%s", (key,))
            result = cursor.fetchone()
            if not result:
                raise HTTPException(status_code=404, detail="Clé API non trouvée")
            return {"key": key, "remainingCredits": result["credit"], "scopes": result["scopes"]}
    finally:
        connection.close()


@app.post("/apiKey/consume/{key}")
def consume_credit(key: str):
    connection = db.connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT credit FROM api_keys WHERE `key`=%s", (key,))
            result = cursor.fetchone()
            if not result:
                raise HTTPException(status_code=403, detail="Clé API invalide")
            if result["credit"] <= 0:
                raise HTTPException(status_code=401, detail="Crédits insuffisants")
            new_credit = result["credit"] - 1
            cursor.execute("UPDATE api_keys SET credit=%s WHERE `key`=%s", (new_credit, key))
        connection.commit()
        return {"message": "Crédit consommé", "remainingCredits": new_credit}
    finally:
        connection.close()


@app.put("/apiKey/{key}/setScopes")
def set_scopes(key: str, payload: ScopesUpdate):
    connection = db.connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute("UPDATE api_keys SET scopes=%s WHERE `key`=%s", (payload.scopes, key))
            if cursor.rowcount == 0:
                raise HTTPException(status_code=404, detail="Clé API non trouvée")
        connection.commit()
        return {"message": "Scopes mis à jour", "new_scopes": payload.scopes}
    finally:
        connection.close()


@app.put("/apiKey/{key}/setCredits")
def set_credits(key: str, payload: CreditsUpdate):
    if payload.credits < 0:
        raise HTTPException(status_code=400, detail="Le nombre de crédits doit être positif")
    connection = db.connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute("UPDATE api_keys SET credit=%s WHERE `key`=%s", (payload.credits, key))
            if cursor.rowcount == 0:
                raise HTTPException(status_code=404, detail="Clé API non trouvée")
        connection.commit()
        return {"message": "Crédits mis à jour", "new_credits": payload.credits}
    finally:
        connection.close()
