"""Locust load testing configuration for Z2 API.

Usage:
    locust -f loadtests/locustfile.py --host http://localhost:8000 --headless -u 100 -r 10 --run-time 1m

Options:
    -u: number of concurrent users
    -r: spawn rate (users/second)
    --run-time: test duration
    --csv: export results to CSV (e.g., --csv=loadtest_results)
"""

import random
import string

from locust import HttpUser, between, task


def random_string(length: int = 10) -> str:
    """Generate a random alphanumeric string."""
    return "".join(random.choices(string.ascii_letters + string.digits, k=length))


class Z2APIUser(HttpUser):
    """Simulates a realistic API user performing auth and note operations."""

    wait_time = between(0.5, 3.0)  # Think time between requests (0.5-3s)

    def on_start(self) -> None:
        """Register a new user and authenticate on test start."""
        username = f"user_{random_string(8)}"
        email = f"{username}@example.com"
        password = "Testpass123"

        # Register
        with self.client.post(
            "/auth/register",
            json={"username": username, "email": email, "password": password},
            catch_response=True,
        ) as response:
            if response.status_code == 201:
                self.token = response.json()["access_token"]
            elif response.status_code == 409:
                # Username already exists; try login instead
                with self.client.post(
                    "/auth/login",
                    data={"username": username, "password": password},
                    catch_response=True,
                ) as login_response:
                    self.token = login_response.json()["access_token"]
            else:
                # Couldn't get a token; try logging in with a known user
                self.token = None

        # If registration failed, fall back to demo user
        if self.token is None:
            with self.client.post(
                "/auth/login",
                data={"username": "testuser", "password": "Testpass1"},
                catch_response=True,
            ) as login_response:
                if login_response.status_code == 200:
                    self.token = login_response.json()["access_token"]

        self.headers = {"Authorization": f"Bearer {self.token}"} if self.token else {}
        self.note_ids: list[str] = []

    @task(3)
    def list_notes(self) -> None:
        """Most common operation: list notes."""
        with self.client.get("/notes/", headers=self.headers, catch_response=True) as response:
            if response.status_code == 401:
                response.failure("Unauthorized - token invalid/expired")

    @task(2)
    def create_note(self) -> None:
        """Create a new note."""
        note_data = {
            "title": f"Load test note {random_string(5)}",
            "content": f"Content {random_string(50)}",
        }
        with self.client.post("/notes/", json=note_data, headers=self.headers, catch_response=True) as response:
            if response.status_code == 201:
                self.note_ids.append(response.json()["id"])
            elif response.status_code == 401:
                response.failure("Unauthorized - token invalid/expired")

    @task(2)
    def get_note(self) -> None:
        """Get a specific note if available."""
        if self.note_ids:
            note_id = random.choice(self.note_ids)
            with self.client.get(f"/notes/{note_id}", headers=self.headers, catch_response=True) as response:
                if response.status_code == 404:
                    # Note was deleted; remove from local list
                    self.note_ids.remove(note_id)
                elif response.status_code == 401:
                    response.failure("Unauthorized - token invalid/expired")

    @task(1)
    def update_note(self) -> None:
        """Update a note if available."""
        if self.note_ids:
            note_id = random.choice(self.note_ids)
            update_data = {"title": f"Updated {random_string(5)}"}
            with self.client.put(
                f"/notes/{note_id}", json=update_data, headers=self.headers, catch_response=True
            ) as response:
                if response.status_code == 404:
                    self.note_ids.remove(note_id)
                elif response.status_code == 401:
                    response.failure("Unauthorized - token invalid/expired")

    @task(1)
    def delete_note(self) -> None:
        """Delete a note if available and clean up local list."""
        if self.note_ids:
            note_id = self.note_ids.pop(0)
            with self.client.delete(f"/notes/{note_id}", headers=self.headers, catch_response=True) as response:
                if response.status_code not in {204, 404} and response.status_code != 401:
                    response.failure(f"Unexpected status: {response.status_code}")

    @task(1)
    def health_check(self) -> None:
        """Health check endpoint - no auth needed."""
        self.client.get("/health")

    @task(1)
    def register_new_user(self) -> None:
        """Register a new user (stress test registration flow)."""
        username = f"new_{random_string(8)}"
        self.client.post(
            "/auth/register",
            json={
                "username": username,
                "email": f"{username}@example.com",
                "password": "Testpass123",
            },
        )

    @task(1)
    def login(self) -> None:
        """Login endpoint."""
        self.client.post(
            "/auth/login",
            data={"username": "testuser", "password": "Testpass1"},
        )