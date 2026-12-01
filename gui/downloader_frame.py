"""YouTube / Instagram downloader page - URL in, media out."""
import os
import subprocess
import sys
import customtkinter as ctk
from tkinter import filedialog, messagebox

from core.workers import Worker
from core.soffice import ffmpeg_available
from downloaders.media_downloader import download_media
from gui import theme


class DownloaderFrame(ctk.CTkFrame):
    def __init__(self, master, platform_name="YouTube"):
        super().__init__(master, fg_color="transparent")
        self.platform_name = platform_name
        self.output_dir = os.path.join(os.path.expanduser("~"), "Downloads")
        self._build()

    def _build(self):
        ctk.CTkLabel(self, text=f"{self.platform_name} Downloader", font=theme.title_font(22),
                     anchor="w").pack(fill="x", padx=24, pady=(22, 2))
        ctk.CTkLabel(self, text="Paste a video / reel / post link, choose video or audio, and download.",
                     font=theme.body_font(13), text_color=("#555555", "#aaaaaa"),
                     anchor="w").pack(fill="x", padx=24, pady=(0, 14))

        if not ffmpeg_available():
            ctk.CTkLabel(self, text="⚠️  ffmpeg was not found - audio (MP3) extraction and best-quality "
                                     "merged video won't work until it's installed.",
                         font=theme.body_font(12), text_color="#e6a23c", anchor="w", justify="left",
                         wraplength=700).pack(fill="x", padx=24, pady=(0, 14))

        card = ctk.CTkFrame(self, corner_radius=14)
        card.pack(fill="x", padx=24, pady=(0, 14))

        ctk.CTkLabel(card, text="Video / Post URL", font=theme.body_font(13, "bold"),
                     anchor="w").pack(fill="x", padx=20, pady=(20, 6))
        self.url_entry = ctk.CTkEntry(card, placeholder_text=f"https://www.{self.platform_name.lower()}.com/...",
                                       height=36)
        self.url_entry.pack(fill="x", padx=20, pady=(0, 14))

        options_row = ctk.CTkFrame(card, fg_color="transparent")
        options_row.pack(fill="x", padx=20, pady=(0, 6))

        ctk.CTkLabel(options_row, text="Mode", width=100, anchor="w").pack(side="left")
        self.mode_var = ctk.StringVar(value="Video")
        ctk.CTkOptionMenu(options_row, values=["Video", "Audio (MP3)"], variable=self.mode_var,
                          width=150, command=self._on_mode_change).pack(side="left", padx=(0, 20))

        ctk.CTkLabel(options_row, text="Quality", width=70, anchor="w").pack(side="left")
        self.quality_var = ctk.StringVar(value="best")
        self.quality_menu = ctk.CTkOptionMenu(options_row, values=["best", "1080", "720", "480"],
                                               variable=self.quality_var, width=100)
        self.quality_menu.pack(side="left")

        playlist_row = ctk.CTkFrame(card, fg_color="transparent")
        playlist_row.pack(fill="x", padx=20, pady=(10, 6))
        self.playlist_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(playlist_row, text="This is a playlist - download all videos in it",
                         variable=self.playlist_var).pack(side="left")

        ctk.CTkLabel(card, text="Login / cookies (needed for most Instagram content, "
                                 "and for private/age-restricted videos)",
                     font=theme.body_font(12, "bold"), anchor="w",
                     wraplength=700).pack(fill="x", padx=20, pady=(14, 4))
        cookie_row = ctk.CTkFrame(card, fg_color="transparent")
        cookie_row.pack(fill="x", padx=20, pady=(0, 4))
        ctk.CTkLabel(cookie_row, text="Use cookies from browser", width=180,
                     anchor="w").pack(side="left")
        self.browser_var = ctk.StringVar(value="None")
        ctk.CTkOptionMenu(cookie_row, values=["None", "Chrome", "Firefox", "Edge",
                                               "Brave", "Opera", "Vivaldi", "Safari"],
                          variable=self.browser_var, width=140).pack(side="left")
        ctk.CTkLabel(cookie_row, text="  (close that browser first)", font=theme.body_font(11),
                     text_color=("#777777", "#888888")).pack(side="left")

        cookiefile_row = ctk.CTkFrame(card, fg_color="transparent")
        cookiefile_row.pack(fill="x", padx=20, pady=(4, 0))
        self.cookiefile_path = None
        self.cookiefile_label = ctk.CTkLabel(cookiefile_row, text="or: no cookies.txt file chosen",
                                              anchor="w", font=theme.body_font(11),
                                              text_color=("#555555", "#999999"))
        self.cookiefile_label.pack(side="left", fill="x", expand=True)
        ctk.CTkButton(cookiefile_row, text="Pick cookies.txt...", width=140,
                      command=self._pick_cookiefile).pack(side="right")

        out_row = ctk.CTkFrame(card, fg_color="transparent")
        out_row.pack(fill="x", padx=20, pady=(6, 20))
        self.out_label = ctk.CTkLabel(out_row, text=f"Save to: {self.output_dir}", anchor="w",
                                       font=theme.body_font(12), text_color=("#555555", "#999999"))
        self.out_label.pack(side="left", fill="x", expand=True)
        ctk.CTkButton(out_row, text="Change folder...", width=140, command=self._pick_folder).pack(side="right")

        run_row = ctk.CTkFrame(self, fg_color="transparent")
        run_row.pack(fill="x", padx=24, pady=(0, 8))
        self.run_btn = ctk.CTkButton(run_row, text="Download", width=150, height=38,
                                      font=theme.body_font(14, "bold"),
                                      fg_color=theme.SUCCESS, hover_color="#27ae60",
                                      command=self._run)
        self.run_btn.pack(side="left")
        self.open_folder_btn = ctk.CTkButton(run_row, text="Open downloads folder", width=170,
                                              height=38, command=self._open_output_folder)
        self.open_folder_btn.pack(side="left", padx=(10, 0))

        self.progress = ctk.CTkProgressBar(self)
        self.progress.set(0)
        self.progress.pack(fill="x", padx=24, pady=(6, 4))

        self.status_label = ctk.CTkLabel(self, text="Ready.", font=theme.body_font(12),
                                          anchor="w", text_color=("#555555", "#999999"))
        self.status_label.pack(fill="x", padx=24, pady=(0, 8))

        self.log_box = ctk.CTkTextbox(self, height=110, font=theme.mono_font(11))
        self.log_box.pack(fill="both", expand=True, padx=24, pady=(0, 20))
        self.log_box.configure(state="disabled")

    def _on_mode_change(self, value):
        self.quality_menu.configure(state="disabled" if "Audio" in value else "normal")

    def _pick_cookiefile(self):
        path = filedialog.askopenfilename(title="Select cookies.txt",
                                           filetypes=[("Cookies/Text", "*.txt"), ("All files", "*.*")])
        if path:
            self.cookiefile_path = path
            self.cookiefile_label.configure(text=f"or: {os.path.basename(path)}")

    def _pick_folder(self):
        path = filedialog.askdirectory(title="Choose download folder")
        if path:
            self.output_dir = path
            self.out_label.configure(text=f"Save to: {self.output_dir}")

    def _open_output_folder(self):
        if not os.path.exists(self.output_dir):
            return
        if sys.platform == "win32":
            os.startfile(self.output_dir)  # noqa
        elif sys.platform == "darwin":
            subprocess.run(["open", self.output_dir])
        else:
            subprocess.run(["xdg-open", self.output_dir])

    def _log(self, message):
        self.log_box.configure(state="normal")
        self.log_box.insert("end", message + "\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def _run(self):
        url = self.url_entry.get().strip()
        if not url:
            messagebox.showwarning(self.platform_name, "Paste a URL first.")
            return

        browser_choice = self.browser_var.get()
        options = {
            "url": url,
            "mode": "audio" if "Audio" in self.mode_var.get() else "video",
            "quality": self.quality_var.get(),
            "allow_playlist": self.playlist_var.get(),
            "cookies_from_browser": browser_choice.lower() if browser_choice != "None" else None,
            "cookiefile": self.cookiefile_path,
        }

        self.run_btn.configure(state="disabled", text="Downloading...")
        self.progress.set(0)
        self.status_label.configure(text="Starting...")
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", "end")
        self.log_box.configure(state="disabled")

        def on_progress(message, fraction):
            self.status_label.configure(text=message)
            self._log(message)
            if fraction is not None:
                self.progress.set(max(0.0, min(1.0, fraction)))

        def on_done(result, error):
            self.run_btn.configure(state="normal", text="Download")
            if error:
                self.progress.set(0)
                self.status_label.configure(text="Failed.", text_color=theme.ERROR)
                self._log(f"ERROR: {error}")
                messagebox.showerror(self.platform_name, str(error).split("\n\n")[0])
            else:
                self.progress.set(1.0)
                title = (result or {}).get("title") or "media"
                self.status_label.configure(text=f"Downloaded: {title}", text_color=theme.SUCCESS)
                self._log(f"Saved to: {self.output_dir}")

        worker = Worker(
            self,
            target=lambda progress: download_media([], self.output_dir, options, progress),
            on_progress=on_progress,
            on_done=on_done,
        )
        worker.start()
