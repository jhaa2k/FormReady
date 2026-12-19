# SPDX-License-Identifier: AGPL-3.0-or-later
"""Main desktop shell: navigation, privacy-conscious history and preferences."""
from pathlib import Path
from PyQt5.QtCore import Qt,QSettings,QUrl, QStandardPaths
from PyQt5.QtGui import QDesktopServices,QIcon
from PyQt5.QtWidgets import (QMainWindow,QWidget,QFrame,QVBoxLayout,QHBoxLayout,QGridLayout,QStackedWidget,
    QPushButton,QLabel,QComboBox,QCheckBox,QListWidget,QListWidgetItem,QMessageBox,QButtonGroup,QScrollArea)
from .styles import stylesheet
from .i18n import tr
from .tool_page import ToolPage,card,label,button
from .image_tools import ImageTools
from .pdf_tools import PDFTools

VERSION="1.1.0"

class MainWindow(QMainWindow):
    """One lightweight window with navigation and a history dashboard."""
    def __init__(self):
        super().__init__()
        self.setWindowTitle("FormReady"); self.setMinimumSize(1100,700); self.resize(1200,760)
        root_dir=Path(__file__).resolve().parents[1]
        self.setWindowIcon(QIcon(str(root_dir/"assets"/"icon.ico")))
        self.settings=QSettings(QSettings.IniFormat,QSettings.UserScope,"FormReady","FormReady")
        self.language=self.settings.value("language","en")
        if self.language not in ("en","hi","or"): self.language="en"
        self.dark=self.settings.value("dark",False,type=bool)
        self.persist=self.settings.value("keep_history",False,type=bool)
        self.history=self.settings.value("recent",[],type=list) if self.persist else []
        if not self.persist: self.settings.remove("recent")
        docs=QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation) or str(Path.home())
        self.output_folder=Path(self.settings.value("output_folder",str(Path(docs)/"FormReady"/"Output")))
        self.pages={}; self.nav_buttons={}; self.current="home"
        self.make_ui()
        self.apply_theme(self.dark)
    def t(self,s): return tr(s,self.language)
    def make_ui(self):
        """Create the fixed-width sidebar and flexible content area."""
        wrapper=QWidget(); self.setCentralWidget(wrapper); outer=QHBoxLayout(wrapper)
        outer.setContentsMargins(0,0,0,0); outer.setSpacing(0)
        sidebar=QFrame(); sidebar.setObjectName("sidebar"); sidebar.setFixedWidth(220); outer.addWidget(sidebar)
        sl=QVBoxLayout(sidebar); sl.setContentsMargins(16,24,16,18); sl.setSpacing(8)
        brand=label("FormReady","brand"); sl.addWidget(brand)
        self.side_sub=label(self.t("Offline workspace"),"sidebarSecondary"); sl.addWidget(self.side_sub)
        sl.addSpacing(22)
        self.nav_data=[("home","⌂","Home"),("photo","▧","Photo tools"),("pdf","▤","PDF tools"),("ocr","⌕","OCR"),("about","ⓘ","About")]
        self.group=QButtonGroup(self); self.group.setExclusive(True)
        for key,icon,name in self.nav_data:
            b=QPushButton(f"{icon}   {self.t(name)}"); b.setObjectName("nav"); b.setCheckable(True)
            b.clicked.connect(lambda checked=False,k=key:self.navigate(k))
            self.group.addButton(b); self.nav_buttons[key]=b; sl.addWidget(b)
        sl.addStretch(1)
        self.language_label=label(self.t("Language"),"sidebarSecondary"); sl.addWidget(self.language_label)
        self.lang=QComboBox()
        for code,name in [("en","English"),("hi","हिन्दी"),("or","ଓଡ଼ିଆ")]: self.lang.addItem(name,code)
        self.lang.setCurrentIndex(self.lang.findData(self.language)); self.lang.currentIndexChanged.connect(self.change_language); sl.addWidget(self.lang)
        self.theme_toggle=QPushButton("◐  "+self.t("Dark mode")); self.theme_toggle.setObjectName("nav"); self.theme_toggle.setCheckable(True)
        self.theme_toggle.setChecked(self.dark); self.theme_toggle.toggled.connect(self.apply_theme); sl.addWidget(self.theme_toggle)
        sl.addWidget(label(f"v{VERSION}  •  64-bit","sidebarSecondary"))
        workspace=QWidget(); workspace.setObjectName("workspace"); outer.addWidget(workspace,1)
        wl=QVBoxLayout(workspace); wl.setContentsMargins(20,20,20,20)
        self.stack=QStackedWidget(); wl.addWidget(self.stack)
        self.home=QWidget(); self.about=QWidget()
        self.pages["home"]=self.home
        self.pages["photo"]=ImageTools(self.language,self.output_folder)
        self.pages["pdf"]=PDFTools(self.language,self.output_folder)
        self.pages["ocr"]=ToolPage("ocr",self.language,self.output_folder)
        self.pages["about"]=self.about
        for key,page in self.pages.items():
            self.stack.addWidget(page)
            if isinstance(page,ToolPage):
                page.result_ready.connect(lambda records,p=page:self.add_recent(records,p))
                page.can_start=lambda:not any(getattr(other,"worker",None) for other in self.pages.values())
        self.home_layout=QVBoxLayout(self.home); self.home_layout.setContentsMargins(0,0,0,0)
        self.about_layout=QVBoxLayout(self.about); self.about_layout.setContentsMargins(0,0,0,0)
        self.build_home(); self.build_about(); self.navigate("home")
    @staticmethod
    def clear_layout(layout):
        """Remove and delete child widgets before rebuilding static pages."""
        while layout.count():
            item=layout.takeAt(0); widget=item.widget()
            if widget: widget.deleteLater()
            elif item.layout(): MainWindow.clear_layout(item.layout())
    def build_home(self):
        """Create a practical dashboard with direct operation shortcuts."""
        self.clear_layout(self.home_layout)
        l=self.home_layout; l.setSpacing(14)
        l.addWidget(label(self.t("Home"),"heading"))
        l.addWidget(label(self.t("Choose a tool to get started"),"muted"))
        grid=QGridLayout(); grid.setSpacing(12); l.addLayout(grid)
        shortcuts=[
            ("photo","form_photo","Form photo / signature","Exact pixels · KB range"),
            ("photo","form_check","Validate form image","Local technical report"),
            ("photo","compress","Compress to KB","JPG / PNG / WEBP"),
            ("pdf","merge","Merge PDFs","PDF → PDF"),
            ("pdf","compress","Compress PDF","Lossless / raster"),
            ("ocr","recognize","Extract text","OCR · TXT")]
        for i,(module,action,name,desc) in enumerate(shortcuts):
            panel,pl=card(); pl.addWidget(label(self.t(name),"section",True)); pl.addWidget(label(desc,"muted",True))
            pl.addWidget(button(self.t("Tool")+"  →",lambda m=module,a=action:self.open_tool(m,a),True))
            grid.addWidget(panel,i//3,i%3)
        recent,rl=card(); l.addWidget(recent,1)
        header=QHBoxLayout(); header.addWidget(label(self.t("Recent files"),"section")); header.addStretch()
        header.addWidget(button(self.t("Clear history"),self.clear_history)); rl.addLayout(header)
        self.recent_list=QListWidget(); self.recent_list.itemDoubleClicked.connect(self.open_recent); rl.addWidget(self.recent_list,1)
        self.refresh_history()
        note=label(self.t("Files stay on this PC. History is session-only unless enabled in About."),"muted",True); l.addWidget(note)
    def build_about(self):
        """Show version, privacy settings and important usage limitations."""
        self.clear_layout(self.about_layout)
        l=self.about_layout; l.addWidget(label(self.t("About"),"heading"))
        panel,p=card(); l.addWidget(panel)
        p.addWidget(label("FormReady","heading")); p.addWidget(label(f"Version {VERSION}  ·  Windows 10 / 11  ·  x64","muted"))
        p.addWidget(label(self.t("Offline photo and PDF utilities for Common Service Centre work. No accounts, ads, payments or network calls."),wrap=True))
        p.addWidget(label(self.t("Privacy"),"section"))
        self.history_check=QCheckBox(self.t("Keep recent file paths")); self.history_check.setChecked(self.persist); self.history_check.toggled.connect(self.set_history); p.addWidget(self.history_check)
        p.addWidget(label("Only result paths are retained in history when enabled; the app never records passwords. Clear History removes the list, not files.", "muted",True))
        p.addWidget(label("Image DPI is metadata, not added image detail. Check application-form photo rules and physical print scale. PDF raster compression is lossy. OCR requires separately installed local Tesseract and language data.","muted",True))
        p.addWidget(label("Open source · GNU AGPL-3.0-or-later. See README and THIRD_PARTY_NOTICES before redistribution.","muted",True))
        l.addStretch()
    def navigate(self,key):
        """Select a module and update navigation selection."""
        self.current=key; self.stack.setCurrentWidget(self.pages[key]); self.nav_buttons[key].setChecked(True)
    def open_tool(self,module,action):
        """Navigate to a specific tool option."""
        page=self.pages[module]; self.navigate(module)
        if not page.worker: page.operation.setCurrentIndex(page.operation.findData(action))
    def change_language(self,*_):
        """Apply preferred language to navigation, dashboard and tool labels."""
        if any(getattr(page,"worker",None) for page in self.pages.values()):
            self.lang.blockSignals(True); self.lang.setCurrentIndex(self.lang.findData(self.language)); self.lang.blockSignals(False)
            QMessageBox.information(self,"FormReady","Wait for processing before changing language."); return
        self.language=self.lang.currentData(); self.settings.setValue("language",self.language)
        for key,icon,name in self.nav_data: self.nav_buttons[key].setText(f"{icon}   {self.t(name)}")
        self.language_label.setText(self.t("Language")); self.side_sub.setText(self.t("Offline workspace"))
        self.theme_toggle.setText("◐  "+self.t("Dark mode"))
        for page in self.pages.values():
            if isinstance(page,ToolPage): page.retranslate(self.language)
        self.build_home(); self.build_about()
    def apply_theme(self,dark):
        """Change QSS palette and remember preference."""
        self.dark=bool(dark); self.setStyleSheet(stylesheet(self.dark)); self.settings.setValue("dark",self.dark)
    def add_recent(self,records,page=None):
        """Update recent result paths; persistence is opt-in."""
        paths=[path for r in records for path in r["outputs"]]
        self.history=list(dict.fromkeys(paths+self.history))[:25]
        if self.persist: self.settings.setValue("recent",self.history)
        active=page or self.pages[self.current]
        if isinstance(active,ToolPage): self.settings.setValue("output_folder",active.folder.text())
        self.refresh_history()
    def refresh_history(self):
        """Render only filenames, with local paths available for opening."""
        self.recent_list.clear()
        if not self.history:
            item=QListWidgetItem(self.t("No recent files")); item.setFlags(Qt.NoItemFlags); self.recent_list.addItem(item); return
        for path in self.history:
            item=QListWidgetItem(Path(path).name); item.setData(Qt.UserRole,path); item.setToolTip(path); self.recent_list.addItem(item)
    def open_recent(self,item):
        """Open a generated file if it is still present."""
        path=item.data(Qt.UserRole)
        if path and Path(path).exists(): QDesktopServices.openUrl(QUrl.fromLocalFile(path))
        else: QMessageBox.warning(self,"FormReady","File is no longer available.")
    def clear_history(self):
        """Remove app history without deleting document data."""
        self.history=[]; self.settings.remove("recent"); self.refresh_history()
    def set_history(self,enabled):
        """Opt in to, or disable and clear persistent path history."""
        self.persist=bool(enabled); self.settings.setValue("keep_history",self.persist)
        if enabled: self.settings.setValue("recent",self.history)
        else: self.settings.remove("recent")
    def closeEvent(self,event):
        """Prevent accidental interruption while a PDF or photo is being written."""
        if any(getattr(page,"worker",None) for page in self.pages.values()):
            QMessageBox.information(self,"Processing","Wait for processing or cancel the active job before closing."); event.ignore()
        else:
            self.settings.sync(); event.accept()
