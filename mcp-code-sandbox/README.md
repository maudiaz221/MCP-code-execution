# MCP Code Sandbox

A secure Python code execution sandbox using Docker containers, exposed via Model Context Protocol (MCP).

## Features

- **Secure Execution**: Code runs in isolated Docker containers with no network access
- **Resource Limits**: Memory (512MB), CPU (1 core), and time limits
- **Data Science Ready**: pandas, numpy, and httpx pre-installed
- **Persistent Storage**: `/data` directory persists between executions
- **MCP Compatible**: Works with any MCP-compatible AI client

## Quick Start

### Prerequisites

- Python 3.11+
- Docker installed and running
- MCP-compatible client (e.g., Claude Desktop)

### Installation

```bash
cd mcp-code-sandbox

# Install package
pip install -e .

# Build Docker image
docker build -t mcp-code-sandbox:latest ./docker
```

### Running the Server

```bash
# Start the MCP server
python -m src.server
```

### Claude Desktop Configuration

Add to your Claude Desktop config:

**macOS**: `~/Library/Application Support/Claude/claude_desktop_config.json`
**Linux**: `~/.config/claude/claude_desktop_config.json`

```json
{
  "mcpServers": {
    "code-sandbox": {
      "command": "python",
      "args": ["-m", "src.server"],
      "cwd": "/path/to/mcp-code-sandbox"
    }
  }
}
```

## MCP Tools

### execute_code

Execute Python code in the sandbox.

```python
execute_code(code="print('Hello!')", timeout=30)
```

**Parameters:**
- `code` (str): Python code to execute
- `timeout` (int): Maximum execution time in seconds (default: 30, max: 300)

**Returns:**
- `success`: Boolean indicating execution success
- `output`: stdout from the code
- `error`: stderr or exception message
- `result`: Value of `result` variable if defined
- `variables`: All non-underscore variables
- `execution_time`: Time taken in seconds
- `timed_out`: Whether execution timed out

### list_files

List files in the data directory.

```python
list_files(path=".")
```

**Parameters:**
- `path` (str): Relative path within /data (default: ".")

**Returns:**
- `success`: Boolean
- `files`: List of filenames (directories end with "/")
- `error`: Error message if failed

### read_file

Read a file from the data directory.

```python
read_file(path="data.csv")
```

**Parameters:**
- `path` (str): Relative path to file

**Returns:**
- `success`: Boolean
- `content`: File contents as string
- `error`: Error message if failed

### write_file

Write content to a file in the data directory.

```python
write_file(path="output.txt", content="Hello!")
```

**Parameters:**
- `path` (str): Relative path to file
- `content` (str): String content to write

**Returns:**
- `success`: Boolean
- `error`: Error message if failed

## Security

The sandbox implements multiple security layers:

| Flag | Purpose |
|------|---------|
| `--network none` | No network access |
| `--memory 512m` | Memory limit |
| `--cpus 1` | CPU limit |
| `--read-only` | Read-only filesystem |
| `--cap-drop ALL` | Drop all capabilities |
| `--security-opt no-new-privileges` | Prevent privilege escalation |

Additional security measures:
- Non-root user inside container
- Path traversal protection for file operations
- Timeout enforcement on all executions

## Available Packages

The sandbox includes:
- **pandas** (2.2.0) - Data analysis
- **numpy** (1.26.3) - Numerical computing
- **httpx** (0.26.0) - HTTP client (note: network is disabled)

## Development

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest test_sandbox.py -v

# Run specific test
pytest test_sandbox.py::TestDockerSandbox::test_simple_execution -v
```

## Example Usage

```python
# Simple calculation
execute_code(code="result = sum(range(100))")
# Returns: {"success": true, "result": 4950, ...}

# Data analysis
execute_code(code="""
import pandas as pd
import numpy as np

data = {'x': np.random.randn(100)}
df = pd.DataFrame(data)
result = {
    'mean': float(df['x'].mean()),
    'std': float(df['x'].std())
}
""")

# File operations
write_file(path="data.csv", content="a,b,c\\n1,2,3\\n4,5,6")
execute_code(code="""
import pandas as pd
df = pd.read_csv('/data/data.csv')
result = df.to_dict('records')
""")
```

## License

MIT License
