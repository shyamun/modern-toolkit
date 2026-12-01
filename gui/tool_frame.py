"""
Generic page that renders itself from a `core.registry.Tool` spec. Every
plain file-conversion tool (image->pdf, csv->pdf, etc.) shares this single
implementation - adding a new tool to the registry gets a working page for
free.
"""
import os
import subprocess
import sys
import customtkinter as ctk
from tkinter import filedialog, messagebox

from core.workers import Worker
from gui import theme


class ToolFrame(ctk.CTkFrame):
    def __init__(self, master, tool):
        super().__init__(master, fg_color="transparent")
        self.tool = tool
        self.input_paths = []
        self.output_path = None
        self.option_vars = {}
        self._worker = None
        self._build()

    # ------------------------------------------------------------------
    def _build(self):
        pad = {"padx": 24, "pady": (0, 14)}

        header = ctk.CTkLabel(self, text=self.tool.name, font=theme.title_font(22),
                               anchor="w")
        header.pack(fill="x", padx=24, pady=(22, 2))

        desc = ctk.CTkLabel(self, text=self.tool.description, font=theme.body_font(13),
                             text_color=("#555555", "#aaaaaa"), anchor="w", justify="left",
                             wraplength=700)
        desc.pack(fill="x", padx=24, pady=(0, 14))

        if self.tool.notes:
            note = ctk.CTkLabel(self, text=f"ℹ️  {self.tool.notes}", font=theme.body_font(12),
                                 text_color=theme.ACCENT, anchor="w", justify="left",
                                 wraplength=700)
            note.pack(fill="x", padx=24, pady=(0, 14))

        card = ctk.CTkFrame(self, corner_radius=14)
        card.pack(fill="x", **pad)

        # --- input picker -------------------------------------------------
        in_row = ctk.CTkFrame(card, fg_color="transparent")
        in_row.pack(fill="x", padx=20, pady=(20, 8))
        label_text = self.tool.input_label + (" (select one or more)" if self.tool.multi_input else "")
        ctk.CTkLabel(in_row, text=label_text, font=theme.body_font(13, "bold"), anchor="w").pack(fill="x")

        picker_row = ctk.CTkFrame(card, fg_color="transparent")
        picker_row.pack(fill="x", padx=20, pady=(0, 10))
        self.input_display = ctk.CTkLabel(picker_row, text="No file selected", anchor="w",
                                           font=theme.body_font(12),
                                           text_color=("#555555", "#999999"))
        self.input_display.pack(side="left", fill="x", expand=True)
        ctk.CTkButton(picker_row, text="Browse...", width=110, command=self._pick_input,
                       fg_color=theme.ACCENT, hover_color=theme.ACCENT_HOVER).pack(side="right")

        # --- dynamic options ----------------------------------------------
        if self.tool.options:
            opt_row = ctk.CTkFrame(card, fg_color="transparent")
            opt_row.pack(fill="x", padx=20, pady=(4, 10))
            for opt in self.tool.options:
                self._build_option(opt_row, opt)

        # --- output picker --------------------------------------------------
        out_row = ctk.CTkFrame(card, fg_color="transparent")
        out_row.pack(fill="x", padx=20, pady=(0, 8))
        ctk.CTkLabel(out_row, text="Save to", font=theme.body_font(13, "bold"), anchor="w").pack(fill="x")

        out_picker_row = ctk.CTkFrame(card, fg_color="transparent")
        out_picker_row.pack(fill="x", padx=20, pady=(0, 18))
        self.output_display = ctk.CTkLabel(out_picker_row, text="Not chosen yet", anchor="w",
                                            font=theme.body_font(12),
                                            text_color=("#555555", "#999999"))
        self.output_display.pack(side="left", fill="x", expand=True)
        ctk.CTkButton(out_picker_row, text="Choose...", width=110, command=self._pick_output,
                       fg_color=theme.ACCENT, hover_color=theme.ACCENT_HOVER).pack(side="right")

        # --- run button + progress -----------------------------------------
        run_row = ctk.CTkFrame(self, fg_color="transparent")
        run_row.pack(fill="x", padx=24, pady=(0, 8))
        self.run_btn = ctk.CTkButton(run_row, text="Run", width=140, height=38,
                                      font=theme.body_font(14, "bold"),
                                      fg_color=theme.SUCCESS, hover_color="#27ae60",
                                      command=self._run)
        self.run_btn.pack(side="left")
        self.open_folder_btn = ctk.CTkButton(run_row, text="Open output folder", width=160,
                                              height=38, state="disabled",
                                              command=self._open_output_folder)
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

    def _build_option(self, parent, opt):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=4)
        ctk.CTkLabel(row, text=opt.label, width=140, anchor="w",
                     font=theme.body_font(12)).pack(side="left")

        if opt.kind == "choice":
            var = ctk.StringVar(value=str(opt.default or (opt.choices[0] if opt.choices else "")))
            menu = ctk.CTkOptionMenu(row, values=[str(c) for c in opt.choices], variable=var,
                                      width=160)
            menu.pack(side="left")
            self.option_vars[opt.key] = var
        elif opt.kind == "checkbox":
            var = ctk.BooleanVar(value=bool(opt.default))
            ctk.CTkCheckBox(row, text="", variable=var).pack(side="left")
            self.option_vars[opt.key] = var
        elif opt.kind in ("text", "int"):
            var = ctk.StringVar(value=str(opt.default if opt.default is not None else ""))
            ctk.CTkEntry(row, textvariable=var, width=160).pack(side="left")
            self.option_vars[opt.key] = var

    # ------------------------------------------------------------------
    def _pick_input(self):
        exts = self.tool.input_exts
        pattern = " ".join(f"*{e}" for e in exts) if exts else "*.*"
        filetypes = [(self.tool.input_label, pattern), ("All files", "*.*")]
        if self.tool.multi_input:
            paths = filedialog.askopenfilenames(title=f"Select {self.tool.input_label}",
                                                 filetypes=filetypes)
        else:
            path = filedialog.askopenfilename(title=f"Select {self.tool.input_label}",
                                               filetypes=filetypes)
            paths = (path,) if path else ()
        if not paths:
            return
        self.input_paths = list(paths)
        if len(self.input_paths) == 1:
            self.input_display.configure(text=os.path.basename(self.input_paths[0]))
        else:
            self.input_display.configure(text=f"{len(self.input_paths)} files selected")

        self._suggest_output()

    def _suggest_output(self):
        if not self.input_paths:
            return
        base = os.path.splitext(self.input_paths[0])[0]
        ext = self.tool.output_ext
        suggestion = base + ext if ext else base
        self.output_path = suggestion
        self.output_display.configure(text=suggestion)

    def _pick_output(self):
        ext = self.tool.output_ext
        if ext:  # single output file
            initial = os.path.basename(self.output_path) if self.output_path else ("output" + ext)
            path = filedialog.asksaveasfilename(title="Save as", defaultextension=ext,
                                                 initialfile=initial,
                                                 filetypes=[(ext.upper().lstrip("."), f"*{ext}"),
                                                            ("All files", "*.*")])
        else:  # output is a directory (e.g. pdf -> images)
            path = filedialog.askdirectory(title="Choose output folder")
        if not path:
            return
        self.output_path = path
        self.output_display.configure(text=path)

    def _open_output_folder(self):
        target = self.output_path
        if not target:
            return
        folder = target if os.path.isdir(target) else os.path.dirname(target)
        if not folder or not os.path.exists(folder):
            return
        if sys.platform == "win32":
            os.startfile(folder)  # noqa
        elif sys.platform == "darwin":
            subprocess.run(["open", folder])
        else:
            subprocess.run(["xdg-open", folder])

    # ------------------------------------------------------------------
    def _log(self, message):
        self.log_box.configure(state="normal")
        self.log_box.insert("end", message + "\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def _collect_options(self):
        collected = {}
        for opt in self.tool.options:
            var = self.option_vars.get(opt.key)
            if var is None:
                continue
            value = var.get()
            if opt.kind == "int":
                try:
                    value = int(value)
                except ValueError:
                    value = opt.default
            collected[opt.key] = value
        return collected

    def _run(self):
        if not self.input_paths:
            messagebox.showwarning(self.tool.name, "Please select an input file first.")
            return
        if not self.output_path:
            messagebox.showwarning(self.tool.name, "Please choose where to save the output first.")
            return

        self.run_btn.configure(state="disabled", text="Running...")
        self.open_folder_btn.configure(state="disabled")
        self.progress.set(0)
        self.status_label.configure(text="Starting...")
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", "end")
        self.log_box.configure(state="disabled")

        options = self._collect_options()

        def on_progress(message, fraction):
            self.status_label.configure(text=message)
            self._log(message)
            if fraction is not None:
                self.progress.set(max(0.0, min(1.0, fraction)))

        def on_done(result, error):
            self.run_btn.configure(state="normal", text="Run")
            if error:
                self.progress.set(0)
                self.status_label.configure(text="Failed.", text_color=theme.ERROR)
                self._log(f"ERROR: {error}")
                messagebox.showerror(self.tool.name, str(error).split("\n\n")[0])
            else:
                self.progress.set(1.0)
                self.status_label.configure(text="Completed successfully.", text_color=theme.SUCCESS)
                self._log(f"Saved to: {result}")
                self.open_folder_btn.configure(state="normal")

        worker = Worker(
            self,
            target=lambda progress: self.tool.run(self.input_paths, self.output_path, options, progress),
            on_progress=on_progress,
            on_done=on_done,
        )
        worker.start()
