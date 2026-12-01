# ///////////////////////////////////////////////////////////////
# CLI Commands Module
# Project: ezqt_app
# ///////////////////////////////////////////////////////////////

"""
CLI Commands module for EzQt_App.

This module contains all CLI command implementations.
"""

from __future__ import annotations

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Local imports
from ._assets import build_assets_command, watch_assets_command
from ._create_qm_files import main as convert_qm
from ._docs import docs_command
from ._icons import icons_app
from ._info import info_command
from ._runner import ProjectRunner

# ///////////////////////////////////////////////////////////////
# PUBLIC API
# ///////////////////////////////////////////////////////////////

__all__ = [
    "build_assets_command",
    "watch_assets_command",
    "convert_qm",
    "docs_command",
    "icons_app",
    "info_command",
    "ProjectRunner",
]
