# SPDX-License-Identifier: AGPL-3.0-or-later
"""FormReady desktop application entry point."""
import os
import sys
from pathlib import Path
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QApplication,QMessageBox
from PyQt5.QtGui import QFont
from ui.main_window import MainWindow

def smoke_test(app):
    """Exercise packaged Qt and native image/PDF dependencies using synthetic files."""
    from tempfile import TemporaryDirectory
    from PIL import Image
    import fitz
    from core.image_engine import ImageEngine
    from core.pdf_engine import PDFEngine
    from core.ocr_engine import recognize
    import pytesseract, cryptography
    with TemporaryDirectory() as root:
        d=Path(root); src=d/"sample.png"
        Image.new("RGB",(320,400),"white").save(src)
        out=d/"form.jpg"
        ImageEngine.form_photo(src,out,profile="photo")
        with Image.open(out) as image:
            assert image.size==(200,230)
        assert out.stat().st_size<=50*1024
        pdf=d/"sample.pdf"; PDFEngine.images_to_pdf([out],pdf)
        locked=d/"locked.pdf"; PDFEngine.protect(pdf,locked,"fixture-only")
        unlocked=d/"unlocked.pdf"; PDFEngine.unlock(locked,unlocked,"fixture-only")
        with fitz.open(unlocked) as doc: assert len(doc)==1
        assert callable(recognize)
        window=MainWindow(); window.show(); app.processEvents(); window.close()
    return 0

def main():
    """Initialize high-DPI Qt, then launch the main window."""
    smoke="--smoke-test" in sys.argv
    if smoke: os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling,True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps,True)
    app=QApplication(sys.argv)
    app.setStyle("Fusion"); app.setApplicationName("FormReady"); app.setOrganizationName("FormReady")
    app.setFont(QFont("Segoe UI",10))
    try:
        if smoke:
            status=smoke_test(app)
            Path("formready-smoke.txt").write_text("PASS: Qt, form image, PDF, encryption, OCR adapter imports.\n",encoding="utf-8")
            return status
        window=MainWindow(); window.show()
        return app.exec_()
    except Exception as exc:
        if smoke:
            Path("formready-smoke.txt").write_text(f"FAIL: {exc}\n",encoding="utf-8")
        else: QMessageBox.critical(None,"FormReady",f"Startup failed: {exc}")
        return 1

if __name__=="__main__": sys.exit(main())
