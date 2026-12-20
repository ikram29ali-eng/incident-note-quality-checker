"""Offline Tkinter interface for the Incident Note Quality Checker."""

from __future__ import annotations

import sys
import tkinter as tk
from tkinter import messagebox, ttk
from tkinter.scrolledtext import ScrolledText

from quality_checker import check_note


class IncidentNoteQualityApp:
    """Small, local-only interface for advisory incident-note review."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Incident Note Quality Checker")
        self.root.geometry("1050x760")
        self.root.minsize(780, 600)

        container = ttk.Frame(root, padding=14)
        container.pack(fill=tk.BOTH, expand=True)

        warning = tk.Label(
            container,
            text="Use fictional or sanitized data only.",
            bg="#7f1d1d",
            fg="white",
            font=("TkDefaultFont", 13, "bold"),
            padx=12,
            pady=9,
        )
        warning.pack(fill=tk.X, pady=(0, 12))

        ttk.Label(
            container,
            text="Fictional or sanitized incident note",
            font=("TkDefaultFont", 11, "bold"),
        ).pack(anchor=tk.W)

        self.note_input = ScrolledText(container, height=11, wrap=tk.WORD, undo=True)
        self.note_input.pack(fill=tk.BOTH, expand=False, pady=(5, 9))

        button_row = ttk.Frame(container)
        button_row.pack(fill=tk.X, pady=(0, 12))
        ttk.Button(button_row, text="Review Note", command=self.review_note).pack(side=tk.LEFT)
        ttk.Button(button_row, text="Clear", command=self.clear).pack(side=tk.LEFT, padx=(8, 0))
        ttk.Label(
            button_row,
            text="Offline, advisory-only review — no operational action is taken.",
        ).pack(side=tk.RIGHT)

        quality_row = ttk.Frame(container)
        quality_row.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(
            quality_row,
            text="Quality level:",
            font=("TkDefaultFont", 11, "bold"),
        ).pack(side=tk.LEFT)
        self.quality_value = tk.StringVar(value="Not reviewed")
        ttk.Label(quality_row, textvariable=self.quality_value).pack(side=tk.LEFT, padx=(6, 0))

        ttk.Label(
            container,
            text="Advisory results",
            font=("TkDefaultFont", 11, "bold"),
        ).pack(anchor=tk.W)

        self.results = ScrolledText(container, wrap=tk.WORD, state=tk.DISABLED)
        self.results.pack(fill=tk.BOTH, expand=True, pady=(5, 0))
        self.results.tag_configure("heading", font=("TkDefaultFont", 10, "bold"))

        self.note_input.focus_set()

    @staticmethod
    def _list_text(items: object) -> str:
        if not isinstance(items, list) or not items:
            return "None"
        return "\n".join(f"• {item}" for item in items)

    def _write_section(self, heading: str, content: str) -> None:
        self.results.insert(tk.END, f"{heading}\n", "heading")
        self.results.insert(tk.END, f"{content}\n\n")

    def review_note(self) -> None:
        note = self.note_input.get("1.0", tk.END).strip()
        try:
            review = check_note(note)
        except (TypeError, ValueError) as exc:
            messagebox.showerror("Unable to review note", str(exc), parent=self.root)
            return

        self.quality_value.set(str(review["quality_level"]))
        self.results.configure(state=tk.NORMAL)
        self.results.delete("1.0", tk.END)
        self._write_section("Areas present", self._list_text(review["areas_present"]))
        self._write_section("Explicitly unknown areas", self._list_text(review["unknown_areas"]))
        self._write_section("Partially unknown areas", self._list_text(review["mixed_areas"]))
        self._write_section("Missing basic details", self._list_text(review["missing_details"]))
        self._write_section("Missing areas", self._list_text(review["missing_areas"]))
        self._write_section(
            "Unsupported assumptions",
            self._list_text(review["unsupported_assumptions"]),
        )
        self._write_section(
            "Clarification questions",
            self._list_text(review["clarification_questions"]),
        )
        self._write_section(
            "Improvement suggestions",
            self._list_text(review["improvement_suggestions"]),
        )
        self._write_section("Proposed improved note", str(review["proposed_improved_note"]))
        self.results.configure(state=tk.DISABLED)
        self.results.see("1.0")

    def clear(self) -> None:
        self.note_input.delete("1.0", tk.END)
        self.quality_value.set("Not reviewed")
        self.results.configure(state=tk.NORMAL)
        self.results.delete("1.0", tk.END)
        self.results.configure(state=tk.DISABLED)
        self.note_input.focus_set()


def main() -> None:
    root = tk.Tk()
    if '--free-text' in sys.argv:
        IncidentNoteQualityApp(root)
    else:
        from structured_app import StructuredHandoffApp
        StructuredHandoffApp(root)

    def report_ready() -> None:
        root.update_idletasks()
        print(
            f"WINDOW_READY mapped={root.winfo_ismapped()} viewable={root.winfo_viewable()}",
            flush=True,
        )
        if "--smoke-test" in sys.argv:
            root.after(250, root.destroy)

    root.after_idle(report_ready)
    root.mainloop()


if __name__ == "__main__":
    main()
