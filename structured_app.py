"""Local form for explicit handoff preparation; no network access."""
import json
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from tkinter.scrolledtext import ScrolledText
from handoff import FIELDS, STATES, template, validate_handoff, render_handoff


class StructuredHandoffApp:
    def __init__(self, root):
        self.root = root
        root.title('Structured Incident Handoff Assistant')
        root.geometry('1100x850')
        ttk.Label(root, text='Use fictional or sanitized data. Known means supplied by you, not verified.', padding=8).pack()
        ttk.Label(root, text='Choose a state for each field. Known: supply value; Unknown / Not applicable: explain reason. Optional unresolved details preserve partial unknowns.').pack()
        form = ttk.Frame(root, padding=10)
        form.pack(fill='both', expand=True)
        for col, label in enumerate(('Field', 'State', 'Value', 'Reason', 'Unresolved details')):
            ttk.Label(form, text=label).grid(row=0, column=col, sticky='w')
        self.inputs = {}
        for row, (key, label) in enumerate(FIELDS.items(), 1):
            ttk.Label(form, text=label, wraplength=180).grid(row=row, column=0, sticky='w', pady=6)
            state = ttk.Combobox(form, values=STATES, state='readonly', width=17)
            state.grid(row=row, column=1, padx=4)
            widgets = {'state': state}
            for col, prop in enumerate(('value', 'reason', 'unresolved'), 2):
                widget = tk.Text(form, height=3, width=22, wrap='word')
                widget.grid(row=row, column=col, sticky='nsew', padx=3, pady=3)
                widgets[prop] = widget
            self.inputs[key] = widgets
        for col in (2, 3, 4):
            form.columnconfigure(col, weight=1)
        actions = ttk.Frame(root)
        actions.pack(fill='x')
        ttk.Button(actions, text='Validate and preview', command=self.preview).pack(side='left', padx=10)
        ttk.Button(actions, text='Save handoff JSON', command=lambda: self.save('json')).pack(side='left')
        ttk.Button(actions, text='Export Markdown', command=lambda: self.save('md')).pack(side='left', padx=10)
        self.output = ScrolledText(root, height=10, state='disabled', wrap='word')
        self.output.pack(fill='both', expand=True, padx=10, pady=10)

    def data(self):
        return {key: {prop: widget.get() if prop == 'state' else widget.get('1.0', 'end').strip()
                      for prop, widget in widgets.items()} for key, widgets in self.inputs.items()}

    def preview(self):
        data = self.data()
        result = validate_handoff(data)
        text = '\n'.join(result['errors']) if result['errors'] else render_handoff(data)
        self.output.configure(state='normal')
        self.output.delete('1.0', 'end')
        self.output.insert('1.0', text)
        self.output.configure(state='disabled')
        return not result['errors']

    def save(self, kind):
        if not self.preview():
            return
        path = filedialog.asksaveasfilename(parent=self.root, defaultextension='.'+kind,
                                          filetypes=[(kind.upper(), '*.'+kind)])
        if path:
            from pathlib import Path
            try:
                data = self.data()
                Path(path).write_text(json.dumps(data, indent=2) if kind == 'json' else render_handoff(data), encoding='utf-8')
            except OSError:
                messagebox.showerror('Unable to save', 'Could not write the selected file.', parent=self.root)
