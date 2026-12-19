# SPDX-License-Identifier: AGPL-3.0-or-later
"""Headless UI tests (no customer files, no real printer)."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import unittest,tempfile
from pathlib import Path
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QSettings
from PyQt5.QtTest import QSignalSpy
from PIL import Image
from ui.main_window import MainWindow
from ui.catalog import CATALOG

class UISmoke(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        QSettings.setDefaultFormat(QSettings.IniFormat)
        QSettings.setPath(QSettings.IniFormat,QSettings.UserScope,cls.tmp.name)
        cls.app=QApplication.instance() or QApplication([])
    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()
    def setUp(self):
        self.win=MainWindow(); self.win.show(); self.app.processEvents()
    def tearDown(self):
        self.win.close(); self.win.deleteLater(); self.app.processEvents()
    def test_operations_and_languages(self):
        for module,catalog in CATALOG.items():
            page=self.win.pages[module]
            self.assertEqual(page.operation.count(),len(catalog))
            for i in range(page.operation.count()):
                page.operation.setCurrentIndex(i)
                self.assertEqual(set(page.values()),{x[0] for x in catalog[page.operation.currentData()][2]})
        for lang in ("hi","or","en"):
            self.win.lang.setCurrentIndex(self.win.lang.findData(lang)); self.app.processEvents()
            self.assertEqual(self.win.language,lang)
        self.win.theme_toggle.setChecked(True); self.assertTrue(self.win.dark)
    def test_actual_batch_worker(self):
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/"fixture.png"; Image.new("RGB",(400,400),"white").save(path)
            page=self.win.pages["photo"]; page.folder.setText(t)
            self.win.open_tool("photo","compress"); page.add_paths([str(path)])
            spy=QSignalSpy(page.result_ready); page.start()
            if not spy: self.assertTrue(spy.wait(15000))
            self.assertEqual(len(page.outputs),1); self.assertTrue(Path(page.outputs[0]).exists())
            self.assertTrue(self.win.history)

    def test_example_profile_and_preview(self):
        import fitz
        self.win.open_tool("photo","form_photo")
        page=self.win.pages["photo"]
        profile=page.fields["profile"]
        profile.setCurrentIndex(profile.findData("signature"))
        self.assertEqual(page.values()["width"],140)
        self.assertFalse(page.fields["width"].isEnabled())
        profile.setCurrentIndex(profile.findData("custom"))
        self.assertTrue(page.fields["width"].isEnabled())
        with tempfile.TemporaryDirectory() as t:
            file=Path(t)/"preview.pdf"
            with fitz.open() as doc:
                doc.new_page(); doc.new_page(); doc.save(file)
            pdf=self.win.pages["pdf"]; self.win.open_tool("pdf","merge")
            pdf.add_paths([str(file)])
            self.assertEqual(pdf.preview_count,2)
            pdf.step_preview(1)
            self.assertEqual(pdf.preview_index,1)
