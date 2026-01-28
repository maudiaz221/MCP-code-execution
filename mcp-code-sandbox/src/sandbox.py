"""
Docker sandbox management for secure Python code execution.
"""
import subprocess
import json
import logging
from pathlib import Path
from dataclasses import dataclass
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class ExecutionResult:
    """Result of code execution in sandbox."""
    success: bool
    output: str
    error: str
    result: Any
    variables: dict
    exit_code: int
    timed_out: bool = False


class DockerSandbox:
    """Manages Docker container execution for Python code."""

    IMAGE_NAME = "mcp-code-sandbox:latest"

    # Security flags (network enabled for HTTP requests)
    SECURITY_FLAGS = [
        "--memory", "512m",             # Memory limit
        "--cpus", "1",                  # CPU limit
        "--read-only",                  # Read-only filesystem
        "--cap-drop", "ALL",            # Drop all capabilities
        "--security-opt", "no-new-privileges",  # Prevent privilege escalation
    ]

    def __init__(self):
        """Initialize sandbox."""
        # Path to servers directory (sibling to mcp-code-sandbox)
        self.servers_dir = Path(__file__).parent.parent.parent / "servers"

    def _check_image_exists(self) -> bool:
        """Check if Docker image exists."""
        result = subprocess.run(
            ["docker", "images", "-q", self.IMAGE_NAME],
            capture_output=True,
            text=True
        )
        return bool(result.stdout.strip())

    def _build_image(self) -> tuple[bool, str]:
        """Build the Docker image from Dockerfile."""
        docker_dir = Path(__file__).parent.parent / "docker"
        logger.info(f"Building Docker image from {docker_dir}")
        result = subprocess.run(
            ["docker", "build", "-t", self.IMAGE_NAME, str(docker_dir)],
            capture_output=True,
            text=True
        )
        if result.returncode != 0:
            return False, result.stderr
        return True, ""

    def ensure_image(self) -> tuple[bool, str]:
        """Ensure Docker image exists, building if necessary."""
        if self._check_image_exists():
            return True, ""
        return self._build_image()

    def execute(self, code: str, timeout: int = 30) -> ExecutionResult:
        """
        Execute Python code in Docker sandbox.

        Args:
            code: Python code to execute
            timeout: Maximum execution time in seconds

        Returns:
            ExecutionResult with output, errors, and result
        """
        # Ensure image exists
        image_ok, error_msg = self.ensure_image()
        if not image_ok:
            return ExecutionResult(
                success=False,
                output="",
                error=f"Failed to build Docker image: {error_msg}",
                result=None,
                variables={},
                exit_code=-1
            )

        # Prepare input JSON
        input_json = json.dumps({"code": code, "timeout": timeout})

        # Build Docker command
        cmd = [
            "docker", "run",
            "--rm",                     # Remove container after exit
            "-i",                       # Interactive (for stdin)
            *self.SECURITY_FLAGS,
            "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m",  # Writable tmp
            "-v", f"{self.servers_dir.absolute()}:/servers:ro",  # Mount servers read-only
            "-e", "PYTHONPATH=/",  # So 'from servers.api import ...' works
            self.IMAGE_NAME
        ]

        try:
            # Run container with timeout
            result = subprocess.run(
                cmd,
                input=input_json,
                capture_output=True,
                text=True,
                timeout=timeout + 5  # Extra buffer for container overhead
            )

            # Parse output JSON
            if result.stdout:
                try:
                    output_data = json.loads(result.stdout)
                    return ExecutionResult(
                        success=output_data.get("success", False),
                        output=output_data.get("output", ""),
                        error=output_data.get("error", ""),
                        result=output_data.get("result"),
                        variables=output_data.get("variables", {}),
                        exit_code=result.returncode
                    )
                except json.JSONDecodeError as e:
                    return ExecutionResult(
                        success=False,
                        output=result.stdout,
                        error=f"Failed to parse container output as JSON: {e}\nstderr: {result.stderr}",
                        result=None,
                        variables={},
                        exit_code=result.returncode
                    )
            else:
                return ExecutionResult(
                    success=False,
                    output="",
                    error=result.stderr or "No output from container",
                    result=None,
                    variables={},
                    exit_code=result.returncode
                )

        except subprocess.TimeoutExpired:
            # Kill any running containers with our image
            subprocess.run(
                ["docker", "ps", "-q", "--filter", f"ancestor={self.IMAGE_NAME}"],
                capture_output=True,
                text=True
            )
            return ExecutionResult(
                success=False,
                output="",
                error=f"Execution timed out after {timeout} seconds",
                result=None,
                variables={},
                exit_code=-1,
                timed_out=True
            )
        except FileNotFoundError:
            return ExecutionResult(
                success=False,
                output="",
                error="Docker not found. Please ensure Docker is installed and running.",
                result=None,
                variables={},
                exit_code=-1
            )
        except Exception as e:
            return ExecutionResult(
                success=False,
                output="",
                error=f"Sandbox error: {type(e).__name__}: {e}",
                result=None,
                variables={},
                exit_code=-1
            )
