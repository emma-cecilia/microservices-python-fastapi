from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Notifications API", version="1.0.0")
notifications: dict[int, str] = {}


class NotificationPayload(BaseModel):
    message: str


@app.get("/health")
def health():
    return {"status": "ok", "service": "notifications"}


@app.post("/notifications/{user_id}")
def send_notification(user_id: int, payload: NotificationPayload, authorization: str | None = Header(default=None)):
    if not authorization:
        raise HTTPException(status_code=403, detail="Clé API requise")
    notifications[user_id] = payload.message
    return {"message": f"Notification enregistrée pour l'utilisateur {user_id}"}
