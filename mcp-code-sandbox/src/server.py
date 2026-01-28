"""
MCP server for Docker-based Python code execution sandbox.
"""
import time
import logging
from typing import Optional
from pathlib import Path

from mcp.server.fastmcp import FastMCP

from .sandbox import DockerSandbox

# Configure logging to stderr (important for MCP stdio transport)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger(__name__)

# Initialize FastMCP server
mcp = FastMCP(
    name="code-sandbox",
)

# Initialize sandbox (singleton)
_sandbox: Optional[DockerSandbox] = None

# Path to sibling servers directory
SERVERS_PATH = Path(__file__).parent.parent.parent / "servers"


def get_sandbox() -> DockerSandbox:
    """Get or create the sandbox instance."""
    global _sandbox
    if _sandbox is None:
        _sandbox = DockerSandbox()
    return _sandbox


@mcp.tool()
def execute_code(code: str, timeout: int = 30) -> dict:
    """
    Execute Python code in a secure Docker sandbox.

    The code runs in an isolated container with:
    - No network access
    - Limited memory (512MB) and CPU (1 core)
    - Read-only filesystem
    - pandas, numpy, and httpx available

    Set a 'result' variable to return a value.

    Args:
        code: Python code to execute
        timeout: Maximum execution time in seconds (default: 30, max: 300)

    Returns:
        Dictionary with success, output, error, result, variables, execution_time
    """
    timeout = max(1, min(timeout, 300))

    sandbox = get_sandbox()
    start_time = time.time()
    result = sandbox.execute(code, timeout)
    execution_time = time.time() - start_time

    return {
        "success": result.success,
        "output": result.output,
        "error": result.error,
        "result": result.result,
        "variables": result.variables,
        "execution_time": round(execution_time, 3),
        "timed_out": result.timed_out
    }


@mcp.tool()
def list_tools(server: str = None) -> dict:
    """
    List available tool schemas from the servers directory.

    The servers directory contains tool definitions organized by category.
    Each category is a subdirectory containing Python files with TypedDict
    Input/Output schemas that describe how to use each tool.

    Args:
        server: Optional category name to filter (e.g., "api")

    Returns:
        Dictionary with file tree of available tools
    """
    try:
        import sys
        if str(SERVERS_PATH.parent) not in sys.path:
            sys.path.insert(0, str(SERVERS_PATH.parent))

        from servers import list_tools as list_tools_func

        tree = list_tools_func(server)
        return {
            "success": True,
            "tools": tree,
            "error": None
        }
    except Exception as e:
        return {
            "success": False,
            "tools": "",
            "error": str(e)
        }


@mcp.tool()
def read_tool(path: str) -> dict:
    """
    Read a tool schema file to see its interface.

    Tool schemas are Python files containing TypedDict classes that define
    the Input and Output types for each tool. Read these to understand
    how to use a tool before calling execute_code.

    Args:
        path: Path to tool file (e.g., "api/list_apis.py" or "api/list_apis")

    Returns:
        Dictionary with tool source code showing Input/Output schemas
    """
    try:
        import sys
        if str(SERVERS_PATH.parent) not in sys.path:
            sys.path.insert(0, str(SERVERS_PATH.parent))

        from servers import read_tool as read_tool_func

        source = read_tool_func(path)
        return {
            "success": True,
            "source": source,
            "path": path,
            "error": None
        }
    except FileNotFoundError as e:
        return {
            "success": False,
            "source": None,
            "path": path,
            "error": str(e)
        }
    except Exception as e:
        return {
            "success": False,
            "source": None,
            "path": path,
            "error": str(e)
        }


def main():
    """Run the MCP server."""
    logger.info("Starting MCP Code Sandbox server")
    mcp.run()


if __name__ == "__main__":
    main()
