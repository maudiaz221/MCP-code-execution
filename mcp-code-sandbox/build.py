#!/usr/bin/env python3
"""Build script that aggregates requirements and rebuilds Docker image."""
import subprocess
import sys
from pathlib import Path


def aggregate_requirements() -> Path:
    """Find all requirements.txt in servers/ and aggregate them."""
    root = Path(__file__).parent.parent
    servers_dir = root / "servers"
    docker_dir = Path(__file__).parent / "docker"

    all_requirements = set()

    # Always include base packages
    all_requirements.add("pandas>=2.2.0")
    all_requirements.add("numpy>=1.26.0")

    # Find all requirements.txt files in servers/*/
    for req_file in servers_dir.glob("*/requirements.txt"):
        print(f"  Found: {req_file.relative_to(root)}")
        for line in req_file.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                all_requirements.add(line)

    # Write aggregated requirements
    output = docker_dir / "requirements.txt"
    output.write_text("\n".join(sorted(all_requirements)) + "\n")
    print(f"\nWrote {len(all_requirements)} packages to {output.relative_to(root)}")
    return output


def build_image() -> bool:
    """Build Docker image."""
    docker_dir = Path(__file__).parent / "docker"
    print(f"\nBuilding Docker image from {docker_dir}...")

    result = subprocess.run(
        ["docker", "build", "-t", "mcp-code-sandbox:latest", str(docker_dir)],
    )

    if result.returncode == 0:
        print("\nDocker image built successfully!")
        return True
    else:
        print("\nDocker build failed!", file=sys.stderr)
        return False


def main():
    """Main entry point."""
    print("=" * 60)
    print("MCP Code Sandbox Build")
    print("=" * 60)

    print("\nAggregating requirements from servers/*/requirements.txt...")
    aggregate_requirements()

    success = build_image()

    print("=" * 60)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
