import base64
import os
import urllib.error
import urllib.request


def main() -> int:
    base_url = os.getenv("DGQS_API_URL", "http://localhost:8000/api/v1")
    username = os.getenv("DGQS_BASIC_AUTH_USERNAME", "admin")
    password = os.getenv("DGQS_BASIC_AUTH_PASSWORD", "change-me")
    token = base64.b64encode(f"{username}:{password}".encode()).decode()
    headers = {"Authorization": f"Basic {token}"}

    endpoints = [
        "/quality/runs",
        "/quality/rules",
        "/pii/findings",
        "/compliance/posture",
        "/gdpr/dsar",
        "/catalog/assets",
    ]

    for endpoint in endpoints:
        request = urllib.request.Request(
            url=f"{base_url}{endpoint}",
            headers=headers,
            method="GET",
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                if response.status != 200:
                    print(f"[FAIL] {endpoint} -> {response.status}")
                    return 1
        except urllib.error.HTTPError as exc:
            print(f"[FAIL] {endpoint} -> {exc.code}")
            return 1
        except urllib.error.URLError as exc:
            print(f"[FAIL] {endpoint} -> {exc.reason}")
            return 1

        print(f"[OK] {endpoint}")

    print("Smoke tests passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
