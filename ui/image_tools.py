# SPDX-License-Identifier: AGPL-3.0-or-later
"""Photo module page."""
from .tool_page import ToolPage
class ImageTools(ToolPage):
    """Photo and advanced CSC photo operations."""
    def __init__(self,language,output_folder,parent=None):
        super().__init__("photo",language,output_folder,parent)
