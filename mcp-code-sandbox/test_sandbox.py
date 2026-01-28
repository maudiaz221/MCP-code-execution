"""
Test suite for MCP Code Sandbox.
"""
import pytest
from pathlib import Path
import sys

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from src.sandbox import DockerSandbox, ExecutionResult


class TestDockerSandbox:
    """Tests for the DockerSandbox class."""

    @pytest.fixture
    def sandbox(self, tmp_path):
        """Create a sandbox with temporary data directory."""
        return DockerSandbox(data_dir=tmp_path)

    @pytest.fixture(autouse=True)
    def ensure_image(self, sandbox):
        """Ensure Docker image is built before tests."""
        success, error = sandbox.ensure_image()
        if not success:
            pytest.skip(f"Docker image could not be built: {error}")

    def test_simple_execution(self, sandbox):
        """Test basic code execution."""
        result = sandbox.execute("print('Hello, World!')")
        assert result.success
        assert "Hello, World!" in result.output
        assert not result.timed_out

    def test_math_execution(self, sandbox):
        """Test mathematical operations."""
        result = sandbox.execute("result = 2 + 2\nprint(result)")
        assert result.success
        assert "4" in result.output
        assert result.variables.get('result') == 4

    def test_result_variable(self, sandbox):
        """Test that result variable is captured."""
        result = sandbox.execute("result = {'key': 'value', 'num': 42}")
        assert result.success
        assert result.result == {'key': 'value', 'num': 42}

    def test_multiple_variables(self, sandbox):
        """Test that multiple variables are captured."""
        code = """
x = 10
y = 20
z = x + y
result = z
"""
        result = sandbox.execute(code)
        assert result.success
        assert result.variables.get('x') == 10
        assert result.variables.get('y') == 20
        assert result.variables.get('z') == 30
        assert result.result == 30

    def test_pandas_available(self, sandbox):
        """Test that pandas is available."""
        code = """
import pandas as pd
df = pd.DataFrame({'a': [1, 2, 3], 'b': [4, 5, 6]})
result = len(df)
print(f"DataFrame has {result} rows")
"""
        result = sandbox.execute(code)
        assert result.success, f"Error: {result.error}"
        assert "3 rows" in result.output
        assert result.result == 3

    def test_numpy_available(self, sandbox):
        """Test that numpy is available."""
        code = """
import numpy as np
arr = np.array([1, 2, 3, 4, 5])
result = float(np.mean(arr))
print(f"Mean: {result}")
"""
        result = sandbox.execute(code)
        assert result.success, f"Error: {result.error}"
        assert "Mean: 3.0" in result.output
        assert result.result == 3.0

    def test_syntax_error(self, sandbox):
        """Test handling of syntax errors."""
        result = sandbox.execute("print('unclosed string")
        assert not result.success
        assert "SyntaxError" in result.error

    def test_runtime_error(self, sandbox):
        """Test handling of runtime errors."""
        result = sandbox.execute("x = 1/0")
        assert not result.success
        assert "ZeroDivisionError" in result.error

    def test_name_error(self, sandbox):
        """Test handling of undefined variables."""
        result = sandbox.execute("print(undefined_variable)")
        assert not result.success
        assert "NameError" in result.error

    def test_timeout(self, sandbox):
        """Test execution timeout."""
        code = """
import time
time.sleep(100)
"""
        result = sandbox.execute(code, timeout=2)
        assert not result.success
        assert result.timed_out

    def test_file_write_and_read(self, sandbox):
        """Test file operations in data directory via code."""
        # Write a file
        write_code = """
with open('/data/test_file.txt', 'w') as f:
    f.write('Hello from sandbox!')
result = 'written'
"""
        result = sandbox.execute(write_code)
        assert result.success, f"Write error: {result.error}"

        # Read the file
        read_code = """
with open('/data/test_file.txt', 'r') as f:
    result = f.read()
print(result)
"""
        result = sandbox.execute(read_code)
        assert result.success, f"Read error: {result.error}"
        assert "Hello from sandbox!" in result.output

    def test_network_blocked(self, sandbox):
        """Test that network access is blocked."""
        code = """
import socket
try:
    socket.create_connection(('8.8.8.8', 53), timeout=2)
    result = 'network_accessible'
except Exception as e:
    result = f'network_blocked: {type(e).__name__}'
"""
        result = sandbox.execute(code, timeout=10)
        assert result.success
        assert 'network_blocked' in str(result.result)

    def test_empty_code(self, sandbox):
        """Test execution of empty code."""
        result = sandbox.execute("")
        assert result.success
        assert result.output == ""

    def test_multiline_output(self, sandbox):
        """Test capturing multiline output."""
        code = """
for i in range(5):
    print(f"Line {i}")
"""
        result = sandbox.execute(code)
        assert result.success
        for i in range(5):
            assert f"Line {i}" in result.output


class TestDataDirectory:
    """Tests for data directory operations."""

    @pytest.fixture
    def sandbox(self, tmp_path):
        """Create a sandbox with temporary data directory."""
        return DockerSandbox(data_dir=tmp_path)

    def test_list_empty_directory(self, sandbox):
        """Test listing empty data directory."""
        files = sandbox.list_data_files()
        assert files == []

    def test_list_files(self, sandbox):
        """Test listing files in data directory."""
        # Create test files
        (sandbox.data_dir / "test1.txt").write_text("content1")
        (sandbox.data_dir / "test2.txt").write_text("content2")

        files = sandbox.list_data_files()
        assert "test1.txt" in files
        assert "test2.txt" in files

    def test_list_with_directories(self, sandbox):
        """Test listing files and directories."""
        (sandbox.data_dir / "file.txt").write_text("content")
        (sandbox.data_dir / "subdir").mkdir()

        files = sandbox.list_data_files()
        assert "file.txt" in files
        assert "subdir/" in files

    def test_read_file(self, sandbox):
        """Test reading file from data directory."""
        (sandbox.data_dir / "read_test.txt").write_text("test content")

        content = sandbox.read_data_file("read_test.txt")
        assert content == "test content"

    def test_read_nonexistent_file(self, sandbox):
        """Test reading non-existent file."""
        with pytest.raises(FileNotFoundError):
            sandbox.read_data_file("nonexistent.txt")

    def test_write_file(self, sandbox):
        """Test writing file to data directory."""
        sandbox.write_data_file("write_test.txt", "written content")

        assert (sandbox.data_dir / "write_test.txt").read_text() == "written content"

    def test_write_file_creates_directories(self, sandbox):
        """Test that writing creates parent directories."""
        sandbox.write_data_file("subdir/nested/file.txt", "nested content")

        assert (sandbox.data_dir / "subdir/nested/file.txt").read_text() == "nested content"

    def test_path_traversal_blocked_read(self, sandbox):
        """Test that path traversal is blocked for reading."""
        with pytest.raises(PermissionError):
            sandbox.read_data_file("../etc/passwd")

    def test_path_traversal_blocked_write(self, sandbox):
        """Test that path traversal is blocked for writing."""
        with pytest.raises(PermissionError):
            sandbox.write_data_file("../../tmp/evil.txt", "malicious")

    def test_path_traversal_blocked_list(self, sandbox):
        """Test that path traversal is blocked for listing."""
        with pytest.raises(PermissionError):
            sandbox.list_data_files("../")

    def test_absolute_path_blocked(self, sandbox):
        """Test that absolute paths outside data dir are blocked."""
        with pytest.raises(PermissionError):
            sandbox.read_data_file("/etc/passwd")


class TestExecutionResult:
    """Tests for ExecutionResult dataclass."""

    def test_default_values(self):
        """Test ExecutionResult default values."""
        result = ExecutionResult(
            success=True,
            output="out",
            error="",
            result=None,
            variables={},
            exit_code=0
        )
        assert result.timed_out is False

    def test_timed_out_flag(self):
        """Test ExecutionResult with timeout."""
        result = ExecutionResult(
            success=False,
            output="",
            error="timeout",
            result=None,
            variables={},
            exit_code=-1,
            timed_out=True
        )
        assert result.timed_out is True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
