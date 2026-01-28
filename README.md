# MCP Code Sandbox: Tools-as-Files Pattern

A modular MCP server with Docker-based Python execution following [Anthropic's tools-as-files pattern](https://www.anthropic.com/engineering/code-execution-with-mcp).

## Architecture

```
/workspaces/research/
├── mcp-code-sandbox/          # MCP Server + Docker Sandbox
│   ├── src/
│   │   ├── server.py          # 3 MCP tools: execute_code, list_tools, read_tool
│   │   └── sandbox.py         # Docker container management
│   ├── docker/
│   │   ├── Dockerfile         # Python 3.12 + dependencies
│   │   ├── requirements.txt   # Aggregated from servers/*/requirements.txt
│   │   └── executor.py        # In-container code executor
│   └── build.py               # Aggregates requirements + builds Docker
│
├── servers/                   # Tool definitions (mounted into Docker)
│   ├── __init__.py            # list_tools(), read_tool() registry
│   └── api/                   # API tools category
│       ├── requirements.txt   # httpx>=0.26.0
│       ├── http_request.py    # http_request() - make HTTP requests
│       ├── list_apis.py       # list_apis() - list available APIs
│       └── list_api.py        # list_api() - get API schema
│
└── agent/                     # Strands agent
    └── agent.py               # Agent that uses MCP server
```

## Flow

```
┌─────────────────────────────────────────────────────────────────┐
│                         LLM / Agent                             │
└─────────────────────────────────────────────────────────────────┘
                              │
         1. list_tools()      │      2. read_tool("api/http_request")
         ─────────────────────┼──────────────────────────────────────
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      MCP Server (server.py)                     │
│  Tools: execute_code | list_tools | read_tool                   │
└─────────────────────────────────────────────────────────────────┘
                              │
                              │ 3. execute_code(code)
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Docker Sandbox (sandbox.py)                  │
│  - Network enabled (for HTTP requests)                          │
│  - Memory: 512MB | CPU: 1 | Read-only FS                        │
│  - /servers mounted read-only                                   │
│  - PYTHONPATH=/ (so 'from servers.api import ...' works)        │
└─────────────────────────────────────────────────────────────────┘
                              │
                              │ Executes Python code
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      executor.py (in Docker)                    │
│  from servers.api.http_request import http_request              │
│  result = http_request({"method": "GET", "url": "..."})         │
└─────────────────────────────────────────────────────────────────┘
```

## Tool File Pattern

Each tool file exports a function matching the file name:

```python
# servers/api/http_request.py

class Input(TypedDict):
    method: str
    url: str
    headers: dict
    ...

class Output(TypedDict):
    status: int
    headers: dict
    body: str | dict

def http_request(input: Input) -> Output:
    """Make HTTP request and return response."""
    ...

# Usage: from servers.api.http_request import http_request
```

## Example Workflow

### 1. Discover Tools
```
LLM: list_tools()

Result:
api/
  └── http_request
  └── list_api
  └── list_apis
```

### 2. Read Tool Schema
```
LLM: read_tool("api/http_request")

Result:
"""Make an HTTP request..."""
class Input(TypedDict):
    method: str
    url: str
    ...
def http_request(input: Input) -> Output:
    ...
```

### 3. Execute Code
```
LLM: execute_code(code="""
from servers.api.http_request import http_request

result = http_request({
    "method": "GET",
    "url": "https://api.github.com"
})
print(f"Status: {result['status']}")
""")

Result:
{
    "success": true,
    "output": "Status: 200",
    "result": null
}
```

## Adding New Tools

### 1. Create a new category
```bash
mkdir servers/database
```

### 2. Add requirements.txt
```bash
echo "sqlalchemy>=2.0.0" > servers/database/requirements.txt
```

### 3. Create tool files
```python
# servers/database/query.py
from typing import TypedDict

class Input(TypedDict):
    sql: str
    params: dict

class Output(TypedDict):
    rows: list
    columns: list

def query(input: Input) -> Output:
    """Execute SQL query."""
    ...
```

### 4. Rebuild Docker
```bash
python mcp-code-sandbox/build.py
```

## Running

### Build Docker Image
```bash
python mcp-code-sandbox/build.py
```

### Run Agent
```bash
# Set MODEL_ID in agent/agent.py first
python -m agent.agent
```

### Test Prompts
```
You: What tools are available?
You: Make a GET request to https://httpbin.org/get
You: Get info about the GitHub API
```

## MCP Tools

| Tool | Description |
|------|-------------|
| `execute_code(code, timeout)` | Run Python in Docker sandbox |
| `list_tools(server?)` | List available tool schemas |
| `read_tool(path)` | Read tool file to see interface |

## Security

- Docker container with limited resources
- Read-only filesystem (except /tmp)
- No privilege escalation
- Network enabled (required for HTTP tools)
- Tools mounted read-only at /servers

## Based On

[Anthropic's "Code execution with MCP"](https://www.anthropic.com/engineering/code-execution-with-mcp) - Tools as files, not tokens in context.
