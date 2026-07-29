import os

import requests
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

app = FastAPI(title="API Gateway", version="1.0.0")

USERS_URL = os.getenv("USERS_URL", "http://127.0.0.1:8003")
NOTIFICATIONS_URL = os.getenv("NOTIFICATIONS_URL", "http://127.0.0.1:8004")
STATS_URL = os.getenv("STATS_URL", "http://127.0.0.1:8005")
MESSAGES_URL = os.getenv("MESSAGES_URL", "http://127.0.0.1:8006")
AUTHORIZER_URL = os.getenv("AUTHORIZER_URL", "http://127.0.0.1:8007")


class MessagePayload(BaseModel):
    message: str


class NotificationPayload(BaseModel):
    message: str


def require_key(api_key: str | None) -> str:
    if not api_key:
        raise HTTPException(status_code=403, detail="Clé API requise")
    try:
        response = requests.get(f"{AUTHORIZER_URL}/apiKey/{api_key}", timeout=5)
    except requests.RequestException as exc:
        raise HTTPException(status_code=503, detail="Service d'autorisation indisponible") from exc
    if response.status_code != 200:
        raise HTTPException(status_code=403, detail="Clé API invalide")
    return api_key


def forward_json(method: str, url: str, **kwargs):
    try:
        response = requests.request(method, url, timeout=5, **kwargs)
    except requests.RequestException as exc:
        raise HTTPException(status_code=503, detail="Service distant indisponible") from exc
    try:
        body = response.json()
    except ValueError:
        body = {"detail": response.text}
    if response.status_code >= 400:
        raise HTTPException(status_code=response.status_code, detail=body)
    return body


@app.get("/health")
def health():
    return {"status": "ok", "service": "api-gateway"}


@app.get("/users/{user_id}")
def get_user(user_id: int, authorization: str | None = Header(default=None)):
    api_key = require_key(authorization)
    return forward_json("GET", f"{USERS_URL}/users/{user_id}", headers={"Authorization": api_key})


@app.post("/notifications/{user_id}")
def send_notification(user_id: int, payload: NotificationPayload, authorization: str | None = Header(default=None)):
    api_key = require_key(authorization)
    return forward_json(
        "POST",
        f"{NOTIFICATIONS_URL}/notifications/{user_id}",
        headers={"Authorization": api_key},
        json=payload.model_dump(),
    )


@app.get("/stats")
def get_stats():
    return forward_json("GET", f"{STATS_URL}/stats")


@app.post("/messages")
def create_message(payload: MessagePayload, authorization: str | None = Header(default=None)):
    api_key = require_key(authorization)
    return forward_json(
        "POST",
        f"{MESSAGES_URL}/messages",
        headers={"Authorization": api_key},
        json=payload.model_dump(),
    )
