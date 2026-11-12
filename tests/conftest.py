import pytest
import sys
import os

# Configure test environment
def pytest_configure(config):
    """Configure pytest settings"""
    # Suppress warnings for cleaner output
    import warnings
    warnings.filterwarnings("ignore", category=UserWarning)
    warnings.filterwarnings("ignore", category=FutureWarning)
