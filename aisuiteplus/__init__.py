"""
aisuiteplus: Enhanced framework combining aisuite (provider abstraction),
ACE (playbook learning), and future dynamic-cheatsheet (adaptive memory) capabilities.

This project combines code from:
- aisuite (MIT License, Copyright (c) 2024 Andrew Ng)
- ACE (Apache License 2.0, Copyright (c) 2025 ACE authors)

See CREDITS.md for detailed attribution.
"""

from .ace import ACE
from .client import Client

__version__ = "0.1.0"

__all__ = ["ACE", "Client"]
