"""Get schema/details for a specific API."""
from typing import TypedDict


class Endpoint(TypedDict):
    """API endpoint definition."""
    method: str          # HTTP method: GET, POST, PUT, DELETE
    path: str            # URL path (e.g., "/users/{username}")
    description: str     # What this endpoint does
    params: dict         # Parameters: {"username": "string", "page": "int"}


class Auth(TypedDict, total=False):
    """Authentication configuration."""
    type: str            # "bearer", "basic", "api_key"
    header: str          # Header name (e.g., "Authorization")
    prefix: str          # Token prefix (e.g., "Bearer")


class Input(TypedDict):
    """Input: API name to look up."""
    name: str            # API name (e.g., "github")


class Output(TypedDict):
    """Output: Full API schema."""
    name: str            # API name
    base_url: str        # Base URL (e.g., "https://api.github.com")
    endpoints: list[Endpoint]  # Available endpoints
    auth: Auth | None    # Authentication config


# API definitions with endpoints
API_SCHEMAS = {
    "github": {
        "name": "github",
        "base_url": "https://api.github.com",
        "endpoints": [
            {"method": "GET", "path": "/users/{username}", "description": "Get user info", "params": {"username": "string"}},
            {"method": "GET", "path": "/repos/{owner}/{repo}", "description": "Get repository info", "params": {"owner": "string", "repo": "string"}},
            {"method": "GET", "path": "/search/repositories", "description": "Search repositories", "params": {"q": "string"}},
        ],
        "auth": {"type": "bearer", "header": "Authorization", "prefix": "token"},
    },
    "jsonplaceholder": {
        "name": "jsonplaceholder",
        "base_url": "https://jsonplaceholder.typicode.com",
        "endpoints": [
            {"method": "GET", "path": "/posts", "description": "Get all posts", "params": {}},
            {"method": "GET", "path": "/posts/{id}", "description": "Get post by ID", "params": {"id": "int"}},
            {"method": "POST", "path": "/posts", "description": "Create a post", "params": {"title": "string", "body": "string", "userId": "int"}},
        ],
        "auth": None,
    },
    "httpbin": {
        "name": "httpbin",
        "base_url": "https://httpbin.org",
        "endpoints": [
            {"method": "GET", "path": "/get", "description": "Returns GET data", "params": {}},
            {"method": "POST", "path": "/post", "description": "Returns POST data", "params": {}},
            {"method": "GET", "path": "/ip", "description": "Returns origin IP", "params": {}},
            {"method": "GET", "path": "/headers", "description": "Returns request headers", "params": {}},
        ],
        "auth": None,
    },
}


def list_api(input: Input) -> Output:
    """Get API schema by name."""
    name = input["name"]
    if name not in API_SCHEMAS:
        raise ValueError(f"Unknown API: {name}. Available: {list(API_SCHEMAS.keys())}")
    return API_SCHEMAS[name]


# Usage:
# from servers.api.list_api import list_api
# result = list_api({"name": "github"})
