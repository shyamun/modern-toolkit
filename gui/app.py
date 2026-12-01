"""Main application window: sidebar navigation + swappable content area."""
import customtkinter as ctk

from gui import theme
from gui.home_frame import HomeFrame
from gui.tool_frame import ToolFrame
from gui.downloader_frame import DownloaderFrame
from core.registry import tools_by_category


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        theme.apply_appearance()
        self.title("Modern File Toolkit")
        self.geometry("1180x760")
        self.minsize(980, 640)

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._current_frame = None
        self._nav_buttons = []

        self._build_sidebar()
        self._show_home()

    # ------------------------------------------------------------------
    def _build_sidebar(self):
        sidebar = ctk.CTkScrollableFrame(self, width=250, corner_radius=0,
                                          fg_color=("#e7e9ee", "#171923"))
        sidebar.grid(row=0, column=0, sticky="nsw")

        ctk.CTkLabel(sidebar, text="🧰  Toolkit", font=theme.title_font(20),
                     anchor="w").pack(fill="x", padx=18, pady=(20, 4))
        ctk.CTkLabel(sidebar, text="All-in-one converter", font=theme.body_font(11),
                     text_color=("#666666", "#8a8f9c"), anchor="w").pack(fill="x", padx=18, pady=(0, 18))

        self._add_nav_button(sidebar, "🏠  Home", self._show_home)

        for category, tools in tools_by_category().items():
            self._add_section_label(sidebar, category)
            for tool in tools:
                self._add_nav_button(sidebar, "   " + tool.name, lambda t=tool: self._show_tool(t))

        self._add_section_label(sidebar, "Downloaders")
        self._add_nav_button(sidebar, "   ▶  YouTube", lambda: self._show_downloader("YouTube"))
        self._add_nav_button(sidebar, "   📸  Instagram", lambda: self._show_downloader("Instagram"))

        self._add_section_label(sidebar, "Appearance")
        mode_row = ctk.CTkFrame(sidebar, fg_color="transparent")
        mode_row.pack(fill="x", padx=18, pady=(0, 20))
        ctk.CTkOptionMenu(mode_row, values=["Dark", "Light", "System"],
                          command=self._change_appearance, width=140).pack(fill="x")

    def _add_section_label(self, parent, text):
        ctk.CTkLabel(parent, text=text.upper(), font=theme.body_font(10, "bold"),
                     text_color=("#888888", "#6b7280"), anchor="w").pack(fill="x", padx=18, pady=(14, 4))

    def _add_nav_button(self, parent, text, command):
        btn = ctk.CTkButton(parent, text=text, anchor="w", fg_color="transparent",
                             text_color=("#222222", "#e5e7eb"), hover_color=("#d7dae1", "#242734"),
                             font=theme.body_font(13), height=32, command=command)
        btn.pack(fill="x", padx=10, pady=1)
        self._nav_buttons.append(btn)

    def _change_appearance(self, value):
        ctk.set_appearance_mode(value.lower())

    # ------------------------------------------------------------------
    def _set_content(self, frame):
        if self._current_frame is not None:
            self._current_frame.destroy()
        self._current_frame = frame
        frame.grid(row=0, column=1, sticky="nsew")

    def _show_home(self):
        self._set_content(HomeFrame(self, on_open_tool=self._show_tool))

    def _show_tool(self, tool):
        self._set_content(ToolFrame(self, tool))

    def _show_downloader(self, platform_name):
        self._set_content(DownloaderFrame(self, platform_name))


def run():
    app = App()
    app.mainloop()
