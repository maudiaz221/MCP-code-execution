"""
MCP Code Sandbox - Secure Python execution in Docker containers.
"""
__version__ = "0.1.0"

from .sandbox import DockerSandbox, ExecutionResult

__all__ = ["DockerSandbox", "ExecutionResult", "__version__"]
