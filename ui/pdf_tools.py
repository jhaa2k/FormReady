# SPDX-License-Identifier: AGPL-3.0-or-later
"""PDF module page."""
from .tool_page import ToolPage
class PDFTools(ToolPage):
    """PDF editing, conversion and protection operations."""
    def __init__(self,language,output_folder,parent=None):
        super().__init__("pdf",language,output_folder,parent)
