"""
Central registry of every conversion tool the app exposes. Adding a new
converter later is just: write the function in `converters/`, then append
one `Tool(...)` entry to TOOLS below - the GUI builds its sidebar and pages
from this list automatically.
"""
from dataclasses import dataclass, field
from typing import Callable, List, Optional


@dataclass
class OptionField:
    """One extra control shown in a tool's page (dropdown, checkbox, entry)."""
    key: str
    label: str
    kind: str  # "choice" | "checkbox" | "text" | "int"
    choices: Optional[List[str]] = None
    default: Optional[object] = None


@dataclass
class Tool:
    id: str
    name: str
    category: str                 # sidebar section, e.g. "Images"
    description: str
    input_exts: List[str]         # e.g. [".jpg", ".png"]
    input_label: str              # e.g. "Image files"
    output_ext: str               # default extension appended to output, e.g. ".pdf"
    run: Callable                 # (input_paths: list[str], output_path: str, options: dict, progress) -> str
    multi_input: bool = False     # allow selecting/queuing multiple input files at once
    options: List[OptionField] = field(default_factory=list)
    notes: str = ""               # shown as a small hint under the tool (e.g. "Requires LibreOffice")


TOOLS: List[Tool] = []


def register(tool: Tool):
    TOOLS.append(tool)
    return tool


def tools_by_category():
    cats = {}
    for t in TOOLS:
        cats.setdefault(t.category, []).append(t)
    return cats
