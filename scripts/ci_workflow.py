"""
Main Workflow Configuration for GitHub Actions CI/CD

This module provides utility functions for GitHub Actions workflows.
"""

import os
import sys
import json
from pathlib import Path


def get_project_root():
    """Get the project root directory"""
    return Path(__file__).parent.parent


def run_command(cmd, cwd=None):
    """Run a shell command and return exit code"""
    import subprocess
    result = subprocess.run(cmd, shell=True, cwd=cwd or get_project_root())
    return result.returncode


def print_header(text):
    """Print a formatted header"""
    print(f"\n{'='*60}")
    print(f"  {text}")
    print(f"{'='*60}\n")


def print_success(text):
    """Print success message"""
    print(f"[OK] {text}")


def print_error(text):
    """Print error message"""
    print(f"[ERROR] {text}")


def print_info(text):
    """Print info message"""
    print(f"[INFO] {text}")


if __name__ == "__main__":
    print_header("CI/CD Workflow Utility")
    print_info("This module supports GitHub Actions workflows")
