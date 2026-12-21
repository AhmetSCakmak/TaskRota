"""Smoke test after a deployment (FR-47): the core flow against a live API.

Usage: python scripts/smoke_test.py https://taskrota-api.onrender.com/api
Creates a throw-away account and group, then deletes the group again.
"""

import secrets
import sys
import time

import httpx


def main(base: str) -> None:
    with httpx.Client(base_url=base.rstrip("/"), timeout=60) as c:
        # A free server may be asleep; give it time to wake up.
        for _ in range(10):
            try:
                if c.get("/health").status_code == 200:
                    break
            except httpx.HTTPError:
                pass
            time.sleep(10)
        else:
            sys.exit("API did not become healthy")
        email = f"smoke-{secrets.token_hex(4)}@example.com"
        password = secrets.token_urlsafe(16)
        c.post(
            "/auth/register",
            json={"first_name": "Smoke", "last_name": "Test", "email": email, "password": password},
        ).raise_for_status()
        tok = c.post("/auth/login", json={"email": email, "password": password})
        tok.raise_for_status()
        h = {"Authorization": f"Bearer {tok.json()['access_token']}"}
        g = c.post("/groups", json={"name": "Smoke test"}, headers=h)
        g.raise_for_status()
        gid = g.json()["group_id"]
        job = c.post(
            f"/groups/{gid}/jobs",
            headers=h,
            json={
                "title": "Smoke job",
                "job_type": "one-time",
                "due_at": "2030-01-01T12:00:00",
                "assignee_id": g.json()["members"][0]["user_id"],
            },
        )
        job.raise_for_status()
        mine = c.get("/me/jobs", headers=h)
        mine.raise_for_status()
        c.delete(f"/groups/{gid}", headers=h).raise_for_status()
        print("Smoke test passed")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000/api")
