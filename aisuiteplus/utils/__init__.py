"""Utility functions and tools for aisuiteplus."""

# Import functions from root-level utils.py
import sys
import os
import importlib.util

# Load the root-level utils.py as a module
_package_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_utils_file = os.path.join(_package_dir, 'utils.py')
if os.path.exists(_utils_file):
    spec = importlib.util.spec_from_file_location("aisuiteplus._utils", _utils_file)
    _utils_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(_utils_module)

    # Re-export functions
    get_section_slug = _utils_module.get_section_slug
    extract_answer = _utils_module.extract_answer
    extract_boxed_content = _utils_module.extract_boxed_content
    count_tokens = _utils_module.count_tokens
