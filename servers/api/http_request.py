"""Make an HTTP request to an API endpoint."""
from typing import TypedDict
import httpx


class Input(TypedDict, total=False):
    """HTTP request parameters."""
    method: str          # HTTP method: GET, POST, PUT, DELETE (required)
    url: str             # Full URL (required)
    headers: dict        # Request headers (optional)
    body: dict | None    # Request body for POST/PUT (optional)
    params: dict         # Query parameters (optional)
    timeout: int         # Timeout in seconds (optional, default: 30)


class Output(TypedDict):
    """HTTP response."""
    status: int          # HTTP status code
    headers: dict        # Response headers
    body: str | dict     # Response body (parsed as JSON if possible)


def http_request(input: Input) -> Output:
    """Make an HTTP request and return response."""
    method = input.get("method", "GET").upper()
    url = input["url"]
    headers = input.get("headers", {})
    body = input.get("body")
    params = input.get("params", {})
    timeout = input.get("timeout", 30)

    with httpx.Client(timeout=timeout) as client:
        response = client.request(
            method=method,
            url=url,
            headers=headers,
            json=body if body else None,
            params=params,
        )

    # Try to parse JSON response
    try:
        body_content = response.json()
    except Exception:
        body_content = response.text

    return {
        "status": response.status_code,
        "headers": dict(response.headers),
        "body": body_content,
    }


# Usage:
# from servers.api.http_request import http_request
# result = http_request({"method": "GET", "url": "https://api.github.com"})
