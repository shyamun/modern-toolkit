"""Landing page shown when the app opens."""
import customtkinter as ctk
from gui import theme
from core.registry import TOOLS, tools_by_category
from core.soffice import is_available as soffice_available, ffmpeg_available, tesseract_available


class HomeFrame(ctk.CTkScrollableFrame):
    def __init__(self, master, on_open_tool=None):
        super().__init__(master, fg_color="transparent")
        self.on_open_tool = on_open_tool
        self._build()

    def _build(self):
        ctk.CTkLabel(self, text="Modern File Toolkit", font=theme.title_font(28),
                     anchor="w").pack(fill="x", padx=6, pady=(10, 2))
        ctk.CTkLabel(self, text=f"{len(TOOLS)} conversion tools + YouTube/Instagram downloader, "
                                  "all in one place.",
                     font=theme.body_font(14), text_color=("#555555", "#aaaaaa"),
                     anchor="w").pack(fill="x", padx=6, pady=(0, 20))

        # system dependency status
        status_card = ctk.CTkFrame(self, corner_radius=14)
        status_card.pack(fill="x", padx=6, pady=(0, 24))
        ctk.CTkLabel(status_card, text="System tools status", font=theme.body_font(14, "bold"),
                     anchor="w").pack(fill="x", padx=18, pady=(16, 8))
        for label, ok in [
            ("LibreOffice (best-quality Office <-> PDF)", soffice_available()),
            ("ffmpeg (audio extraction & video merging)", ffmpeg_available()),
            ("Tesseract OCR (image -> Excel)", tesseract_available()),
        ]:
            row = ctk.CTkFrame(status_card, fg_color="transparent")
            row.pack(fill="x", padx=18, pady=3)
            dot = "🟢" if ok else "🟡"
            note = "found" if ok else "not found - fallback / limited mode will be used"
            ctk.CTkLabel(row, text=f"{dot}  {label}: {note}", font=theme.body_font(12),
                         anchor="w").pack(fill="x")
        ctk.CTkLabel(status_card, text="", height=8).pack()

        for category, tools in tools_by_category().items():
            ctk.CTkLabel(self, text=category, font=theme.body_font(15, "bold"),
                         anchor="w").pack(fill="x", padx=6, pady=(4, 8))
            grid = ctk.CTkFrame(self, fg_color="transparent")
            grid.pack(fill="x", padx=6, pady=(0, 16))
            for i, tool in enumerate(tools):
                card = ctk.CTkFrame(grid, corner_radius=12)
                card.grid(row=i // 3, column=i % 3, padx=6, pady=6, sticky="nsew")
                grid.grid_columnconfigure(i % 3, weight=1)
                ctk.CTkLabel(card, text=tool.name, font=theme.body_font(13, "bold"),
                             anchor="w", wraplength=200).pack(fill="x", padx=14, pady=(12, 4))
                ctk.CTkLabel(card, text=tool.description, font=theme.body_font(11),
                             text_color=("#555555", "#999999"), anchor="w", justify="left",
                             wraplength=200).pack(fill="x", padx=14, pady=(0, 10))
                ctk.CTkButton(card, text="Open", width=80, height=28,
                              command=lambda t=tool: self.on_open_tool and self.on_open_tool(t)
                              ).pack(anchor="w", padx=14, pady=(0, 12))
