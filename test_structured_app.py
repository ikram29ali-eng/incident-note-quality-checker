"""Exercise actual Tk widgets and local export without network access."""
import json
from pathlib import Path
import tempfile
import tkinter as tk
import unittest
from unittest.mock import patch
from structured_app import StructuredHandoffApp
from test_handoff import example

class StructuredAppTests(unittest.TestCase):
    def test_form_preview_and_export(self):
        root=tk.Tk(); root.withdraw()
        try:
            app=StructuredHandoffApp(root)
            self.assertFalse(app.preview())
            data=example()
            for key,fields in data.items():
                for prop,value in fields.items():
                    widget=app.inputs[key][prop]
                    if prop=='state':widget.set(value)
                    else:widget.insert('1.0',value)
            self.assertTrue(app.preview())
            self.assertIn('Exercise Team',app.output.get('1.0','end'))
            with tempfile.TemporaryDirectory() as directory:
                for kind in ('json','md'):
                    path=Path(directory)/('handoff.'+kind)
                    with patch('structured_app.filedialog.asksaveasfilename',return_value=str(path)):
                        app.save(kind)
                    content=path.read_text()
                    if kind=='json':self.assertEqual(json.loads(content),data)
                    else:self.assertIn('# Incident handoff',content)
        finally:root.destroy()
