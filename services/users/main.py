import os

import pymysql
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Users API", version="1.0.0")

DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = "db_users"


class UserPayload(BaseModel):
    name: str
    email: str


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
                CREATE TABLE IF NOT EXISTS users (
                    id INT PRIMARY KEY AUTO_INCREMENT,
                    name VARCHAR(255) NOT NULL,
                    email VARCHAR(255) NOT NULL
                )
                """
            )
        connection.commit()
    finally:
        connection.close()


@app.on_event("startup")
def startup() -> None:
    initialize()


@app.get("/health")
def health():
    return {"status": "ok", "service": "users"}


@app.post("/users/add")
def add_user(payload: UserPayload):
    connection = connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute("INSERT INTO users (name, email) VALUES (%s, %s)", (payload.name, payload.email))
        connection.commit()
        return {"message": "Utilisateur ajouté"}
    finally:
        connection.close()


@app.get("/users/{user_id}")
def get_user(user_id: int, authorization: str | None = Header(default=None)):
    if not authorization:
        raise HTTPException(status_code=403, detail="Clé API requise")
    connection = connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT * FROM users WHERE id=%s", (user_id,))
            user = cursor.fetchone()
            if not user:
                raise HTTPException(status_code=404, detail="Utilisateur non trouvé")
            return user
    finally:
        connection.close()


@app.put("/users/{user_id}")
def update_user(user_id: int, payload: UserPayload):
    connection = connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute("UPDATE users SET name=%s, email=%s WHERE id=%s", (payload.name, payload.email, user_id))
            if cursor.rowcount == 0:
                raise HTTPException(status_code=404, detail="Utilisateur non trouvé")
        connection.commit()
        return {"message": "Utilisateur mis à jour"}
    finally:
        connection.close()
