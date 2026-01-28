"""List all available API definitions."""
from typing import TypedDict


class Input(TypedDict):
    """No input required."""
    pass


class Output(TypedDict):
    """List of available API names."""
    apis: list[str]


# Registry of known APIs
APIS = {
    "github": {
        "name": "github",
        "base_url": "https://api.github.com",
        "description": "GitHub REST API",
    },
    "jsonplaceholder": {
        "name": "jsonplaceholder",
        "base_url": "https://jsonplaceholder.typicode.com",
        "description": "Fake REST API for testing",
    },
    "httpbin": {
        "name": "httpbin",
        "base_url": "https://httpbin.org",
        "description": "HTTP testing service",
    },
}


def list_apis(input: Input = None) -> Output:
    """List all available API names."""
    return {"apis": list(APIS.keys())}


# Usage:
# from servers.api.list_apis import list_apis
# result = list_apis()
