"""Fill a local, empty TaskRota with demo data through the API.

Usage (API running on :8000):  .venv/bin/python scripts/seed_demo.py
Demo accounts: elif@example.com, mert@example.com, ayse@example.com, burak@example.com
Password for all of them: demo-pass-123   (local test data only)
"""

import sys
from datetime import date, timedelta

import httpx

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000/api"
PASSWORD = "demo-pass-123"
PEOPLE = [("Elif", "Kaya"), ("Mert", "Yılmaz"), ("Ayşe", "Demir"), ("Burak", "Şahin")]


def login(c: httpx.Client, first: str, last: str) -> dict:
    email = f"{first.lower().replace('ş', 's').replace('ı', 'i')}@example.com"
    c.post(
        "/auth/register",
        json={"first_name": first, "last_name": last, "email": email, "password": PASSWORD},
    )
    tok = c.post("/auth/login", json={"email": email, "password": PASSWORD}).json()
    return {"Authorization": f"Bearer {tok['access_token']}"}


def main() -> None:
    with httpx.Client(base_url=BASE, timeout=30) as c:
        heads = [login(c, first, last) for first, last in PEOPLE]
        elif_ = heads[0]
        g = c.post("/groups", json={"name": "Kadıköy Flat"}, headers=elif_).json()
        for h in heads[1:]:
            c.post("/groups/join", json={"invite_code": g["invite_code"]}, headers=h)
        gid = g["group_id"]
        today = date.today()
        monday = today - timedelta(days=today.weekday())
        jobs = [
            ("Take out the bins", "Waste", 2, monday, "20:00"),
            ("Water the plants", "Other", 1, monday + timedelta(days=1), "20:00"),
            ("Clean the kitchen", "Kitchen", 3, monday + timedelta(days=3), "20:00"),
            ("Vacuum the hallway", "Cleaning", 3, monday + timedelta(days=4), "20:00"),
            ("Clean the bathroom", "Cleaning", 4, monday + timedelta(days=5), "12:00"),
        ]
        for title, cat, effort, start, at in jobs:
            c.post(
                f"/groups/{gid}/jobs",
                headers=elif_,
                json={
                    "title": title,
                    "category": cat,
                    "effort_rating": effort,
                    "job_type": "recurring",
                    "frequency": "weekly",
                    "start_date": (start + timedelta(weeks=1)).isoformat()
                    if start < today
                    else start.isoformat(),
                    "due_time": at,
                },
            )
        c.post(
            f"/groups/{gid}/jobs",
            headers=elif_,
            json={
                "title": "Buy light bulbs",
                "category": "Shopping",
                "effort_rating": 1,
                "job_type": "one-time",
                "due_at": f"{(today + timedelta(days=2)).isoformat()}T18:00:00",
            },
        )
        print(f"Seeded group {gid} with invite code {g['invite_code']}")


if __name__ == "__main__":
    main()
