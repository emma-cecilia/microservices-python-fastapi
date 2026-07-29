import random

from fastapi import FastAPI

app = FastAPI(title="Statistics API", version="1.0.0")


@app.get("/health")
def health():
    return {"status": "ok", "service": "stats"}


@app.get("/stats")
def get_stats():
    return {
        "total_users": random.randint(50, 500),
        "total_messages": random.randint(1000, 10000),
        "active_users": random.randint(10, 200),
    }
