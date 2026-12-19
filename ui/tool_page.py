# SPDX-License-Identifier: AGPL-3.0-or-later
"""Shared photo/PDF/OCR tool page, file handling, preview and background jobs."""
from pathlib import Path
from PyQt5.QtCore import Qt,QThread,pyqtSignal,QUrl,QSize
from PyQt5.QtGui import QPixmap,QImage,QDesktopServices,QPainter
from PyQt5.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QFrame,QLabel,QPushButton,QListWidget,
    QListWidgetItem,QFileDialog,QLineEdit,QFormLayout,QSpinBox,QComboBox,QCheckBox,QProgressBar,
    QPlainTextEdit,QScrollArea,QAbstractItemView,QMessageBox,QSizePolicy)
from PyQt5.QtPrintSupport import QPrinter,QPrintPreviewDialog
from core.jobs import execute
from core.utils import IMAGE_EXTENSIONS,format_bytes,show_error,MAX_PIXELS
from .catalog import CATALOG
from .i18n import tr

def label(text="",name=None,wrap=False):
    """Create a named, optionally wrapping label."""
    obj=QLabel(text); obj.setTextFormat(Qt.PlainText)
    if name: obj.setObjectName(name)
    obj.setWordWrap(wrap); return obj

def card():
    """Create a standardized content card and padded layout."""
    obj=QFrame(); obj.setObjectName("card")
    layout=QVBoxLayout(obj); layout.setContentsMargins(14,14,14,14); layout.setSpacing(9)
    return obj,layout

def button(text,callback,primary=False):
    """Create an action button."""
    obj=QPushButton(text); obj.clicked.connect(callback)
    if primary: obj.setObjectName("primary")
    return obj

class FileList(QListWidget):
    """Ordered file list with external file drops and internal drag reorder."""
    files_dropped=pyqtSignal(list)
    def __init__(self):
        super().__init__()
        self.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.setAcceptDrops(True); self.setDragEnabled(True)
        self.setDragDropMode(QAbstractItemView.InternalMove)
        self.setDefaultDropAction(Qt.MoveAction)
        self.setAlternatingRowColors(False)
    def dragEnterEvent(self,event):
        if event.mimeData().hasUrls(): event.acceptProposedAction()
        else: super().dragEnterEvent(event)
    def dragMoveEvent(self,event):
        if event.mimeData().hasUrls(): event.acceptProposedAction()
        else: super().dragMoveEvent(event)
    def dropEvent(self,event):
        if event.mimeData().hasUrls():
            self.files_dropped.emit([u.toLocalFile() for u in event.mimeData().urls() if u.isLocalFile()])
            event.acceptProposedAction()
        else: super().dropEvent(event)

class Worker(QThread):
    """Keep processing outside the GUI thread; cancel safely between input files."""
    progress=pyqtSignal(int,int)
    completed=pyqtSignal(list,list,bool)
    def __init__(self,module,action,paths,folder,options,parent=None):
        super().__init__(parent)
        self.args=(module,action,paths,folder,options)
    def run(self):
        try:
            records,errors,cancelled=execute(*self.args,progress=self.progress.emit,cancelled=self.isInterruptionRequested)
            self.completed.emit(records,errors,cancelled)
        except Exception as exc:
            self.completed.emit([], [str(exc)], self.isInterruptionRequested())

def preview_pixmap(path,maximum=700,page_index=0):
    """Render a bounded thumbnail without loading excessive data."""
    path=Path(path)
    if path.suffix.lower()==".pdf":
        import fitz
        with fitz.open(str(path)) as doc:
            if doc.needs_pass: raise ValueError("Password-protected PDF; unlock to preview.")
            if not 0<=int(page_index)<len(doc): raise ValueError("PDF page is outside the document.")
            page=doc[int(page_index)]
            scale=min(maximum/max(page.rect.width,page.rect.height),2)
            pix=page.get_pixmap(matrix=fitz.Matrix(scale,scale),colorspace=fitz.csRGB,alpha=False)
            image=QImage(pix.samples,pix.width,pix.height,pix.stride,QImage.Format_RGB888).copy()
            return QPixmap.fromImage(image),f"{len(doc)} pages · page {int(page_index)+1}"
    from PIL import Image, ImageOps
    with Image.open(path) as im:
        if im.width*im.height>MAX_PIXELS: raise ValueError("Image too large to preview.")
        dimensions=f"{im.width} × {im.height} px"
        if im.format=="JPEG": im.draft("RGB",(maximum,maximum))
        im=ImageOps.exif_transpose(im)
        im.thumbnail((maximum,maximum))
        im=im.convert("RGBA")
        data=im.tobytes("raw","RGBA")
        image=QImage(data,im.width,im.height,im.width*4,QImage.Format_RGBA8888).copy()
        return QPixmap.fromImage(image),dimensions

class ToolPage(QWidget):
    """Build a compact, reusable UI from a catalog of input parameters."""
    result_ready=pyqtSignal(list)
    def __init__(self,module,language,output_folder,parent=None):
        super().__init__(parent)
        self.module=module; self.language=language; self.catalog=CATALOG[module]
        self.fields={}; self.labels=[]; self.buttons=[]; self.worker=None; self.can_start=lambda:True
        self.outputs=[]; self.preview_path=None; self.last_records=[]; self.preview_index=0; self.preview_count=1; self.preview_kind="Input preview"
        self.layout_ui(output_folder)
    def t(self,word): return tr(word,self.language)
    def localized_label(self,word,name=None,wrap=False):
        obj=label(self.t(word),name,wrap); self.labels.append((obj,word)); return obj
    def localized_button(self,word,callback,primary=False):
        obj=button(self.t(word),callback,primary); self.buttons.append((obj,word)); return obj
    def layout_ui(self,output_folder):
        """Compose input, tool settings and run/result areas."""
        root=QVBoxLayout(self); root.setContentsMargins(0,0,0,0); root.setSpacing(12)
        title={"photo":"Photo tools","pdf":"PDF tools","ocr":"OCR"}[self.module]
        root.addWidget(self.localized_label(title,"heading"))
        body=QHBoxLayout(); body.setSpacing(12); root.addLayout(body,1)
        left,ll=card(); body.addWidget(left,5)
        ll.addWidget(self.localized_label("Input files","section"))
        self.files=FileList(); self.files.files_dropped.connect(self.add_paths); self.files.currentItemChanged.connect(self.preview_input)
        self.files.setMinimumHeight(100); ll.addWidget(self.files,1)
        self.drop_hint=self.localized_label("Drag and drop files here","muted"); ll.addWidget(self.drop_hint)
        row=QHBoxLayout()
        self.add_btn=self.localized_button("Add files",self.pick_files,True); row.addWidget(self.add_btn,1)
        self.remove_btn=self.localized_button("Remove",self.remove_selected); row.addWidget(self.remove_btn)
        self.clear_btn=self.localized_button("Clear",self.files.clear); row.addWidget(self.clear_btn)
        self.up=button("↑",lambda:self.move_file(-1)); self.down=button("↓",lambda:self.move_file(1))
        self.up.setToolTip("Move selected file up"); self.down.setToolTip("Move selected file down")
        self.up.setFixedWidth(42); self.down.setFixedWidth(42); row.addWidget(self.up); row.addWidget(self.down); ll.addLayout(row)
        preview_header=QHBoxLayout()
        self.preview_title=self.localized_label("Input preview","section"); preview_header.addWidget(self.preview_title,1)
        self.prev_page=button("‹",lambda:self.step_preview(-1)); self.prev_page.setFixedWidth(38)
        self.next_page=button("›",lambda:self.step_preview(1)); self.next_page.setFixedWidth(38)
        self.page_count=label("","muted"); preview_header.addWidget(self.prev_page); preview_header.addWidget(self.page_count); preview_header.addWidget(self.next_page)
        ll.addLayout(preview_header); self.update_page_nav()
        self.preview=label(); self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumHeight(96); self.preview.setMaximumHeight(155)
        self.preview.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Expanding); ll.addWidget(self.preview)
        self.preview_info=label("","muted",True); ll.addWidget(self.preview_info)
        controls=QHBoxLayout()
        self.print_btn=self.localized_button("Print preview",self.print_preview); controls.addWidget(self.print_btn)
        self.open_result_btn=self.localized_button("Open result",self.open_result); controls.addWidget(self.open_result_btn)
        ll.addLayout(controls)
        right,rl=card(); body.addWidget(right,5)
        rl.addWidget(self.localized_label("Tool","section"))
        self.operation=QComboBox(); rl.addWidget(self.operation)
        self.note=label("","muted",True); rl.addWidget(self.note)
        rl.addWidget(self.localized_label("Options","section"))
        self.options_scroll=QScrollArea(); self.options_scroll.setWidgetResizable(True); self.options_scroll.setFrameShape(QFrame.NoFrame)
        rl.addWidget(self.options_scroll,1)
        rl.addWidget(self.localized_label("Output folder","section"))
        folder=QHBoxLayout(); self.folder=QLineEdit(str(output_folder)); folder.addWidget(self.folder,1)
        self.browse=self.localized_button("Browse",self.select_folder); folder.addWidget(self.browse); rl.addLayout(folder)
        self.run_btn=self.localized_button("Run batch",self.start,True); self.cancel_btn=self.localized_button("Cancel",self.cancel)
        self.cancel_btn.setEnabled(False); row=QHBoxLayout(); row.addWidget(self.run_btn,1); row.addWidget(self.cancel_btn); rl.addLayout(row)
        self.progress=QProgressBar(); self.progress.setRange(0,100); self.progress.setValue(0); rl.addWidget(self.progress)
        self.status=label(self.t("Ready"),"muted",True); rl.addWidget(self.status)
        bottom,bl=card(); root.addWidget(bottom)
        result_header=QHBoxLayout(); result_header.addWidget(self.localized_label("Results","section")); result_header.addStretch()
        self.before=label("—","metric"); self.after=label("—","metric")
        result_header.addWidget(self.localized_label("Before","muted")); result_header.addWidget(self.before)
        result_header.addSpacing(12); result_header.addWidget(self.localized_label("After","muted")); result_header.addWidget(self.after)
        self.open_folder_btn=self.localized_button("Open folder",self.open_folder); result_header.addWidget(self.open_folder_btn)
        bl.addLayout(result_header)
        self.results=QComboBox(); self.results.currentIndexChanged.connect(self.preview_result); bl.addWidget(self.results)
        self.errors=QPlainTextEdit(); self.errors.setReadOnly(True); self.errors.setMaximumHeight(70); self.errors.hide(); bl.addWidget(self.errors)
        self.operation.currentIndexChanged.connect(self.build_options)
        self.populate_tools()
        self.results.addItem(self.t("No results yet"),None)
    def populate_tools(self):
        """Fill action selector with localized names, preserving key."""
        key=self.operation.currentData()
        self.operation.blockSignals(True); self.operation.clear()
        for action,(name,_,__) in self.catalog.items(): self.operation.addItem(self.t(name),action)
        index=self.operation.findData(key); self.operation.setCurrentIndex(max(0,index)); self.operation.blockSignals(False)
        self.build_options()
    def retranslate(self,language):
        """Translate UI without discarding chosen file paths or option values."""
        values=self.values()
        self.language=language
        for obj,word in self.labels+self.buttons: obj.setText(self.t(word))
        self.populate_tools()
        for key,val in values.items():
            if key not in self.fields: continue
            field=self.fields[key]
            if isinstance(field,QComboBox): field.setCurrentIndex(max(0,field.findData(val)))
            elif isinstance(field,QSpinBox): field.setValue(val)
            elif isinstance(field,QCheckBox): field.setChecked(val)
            else: field.setText(val)
        self.apply_profile()
        self.preview_title.setText(self.t(self.preview_kind))
        if not self.outputs: self.results.setItemText(0,self.t("No results yet"))
        if not self.worker: self.status.setText(self.t("Ready"))
    def build_options(self,*_):
        """Regenerate compact parameter form for the chosen operation."""
        action=self.operation.currentData()
        if action not in self.catalog: return
        _,note,defs=self.catalog[action]; self.note.setText(self.t(note))
        pane=QWidget(); form=QFormLayout(pane); form.setContentsMargins(2,3,7,3); form.setSpacing(8)
        form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        self.fields={}
        for key,name,kind,default,extra in defs:
            if kind=="number":
                w=QSpinBox(); w.setRange(*extra); w.setValue(default)
            elif kind=="choice":
                w=QComboBox()
                for value,caption in extra: w.addItem(self.t(caption),value)
                w.setCurrentIndex(max(0,w.findData(default)))
            elif kind=="check":
                w=QCheckBox(); w.setChecked(default)
            else:
                w=QLineEdit(default)
                if kind=="password": w.setEchoMode(QLineEdit.Password)
            form.addRow(label(self.t(name),wrap=True),w); self.fields[key]=w
        self.options_scroll.setWidget(pane)
        if "profile" in self.fields:
            self.fields["profile"].currentIndexChanged.connect(self.apply_profile)
            self.apply_profile()
    def apply_profile(self,*_):
        """Apply visible example values, locking overridden fields until Custom is selected."""
        selector=self.fields.get("profile")
        if not selector: return
        profile=selector.currentData()
        profiles={"photo":(200,230,50,0,"crop"),"signature":(140,60,20,0,"pad")}
        keys=("width","height","target_kb","min_kb","fit")
        if profile in profiles:
            for key,value in zip(keys,profiles[profile]):
                field=self.fields[key]
                if isinstance(field,QComboBox): field.setCurrentIndex(field.findData(value))
                else: field.setValue(value)
                field.setEnabled(False)
        else:
            for key in keys: self.fields[key].setEnabled(True)
    def values(self):
        """Read only the currently displayed parameter values."""
        result={}
        for key,w in self.fields.items():
            if isinstance(w,QSpinBox): val=w.value()
            elif isinstance(w,QComboBox): val=w.currentData()
            elif isinstance(w,QCheckBox): val=w.isChecked()
            else: val=w.text()
            result[key]=val
        return result
    def allowed(self):
        """Return accepted file extensions for the selected operation."""
        if self.module=="photo" or self.operation.currentData()=="images_to_pdf": return IMAGE_EXTENSIONS
        if self.module=="ocr": return IMAGE_EXTENSIONS|{".pdf"}
        return {".pdf"}
    def paths(self):
        """Return ordered input paths."""
        return [self.files.item(i).data(Qt.UserRole) for i in range(self.files.count())]
    def pick_files(self):
        """Select inputs using the standard Windows file picker."""
        patterns=" ".join("*"+ext for ext in sorted(self.allowed()))
        paths,_=QFileDialog.getOpenFileNames(self,self.t("Add files"),"",f"Supported files ({patterns})")
        self.add_paths(paths)
    def add_paths(self,paths):
        """Add supported local files once, with useful size information."""
        if self.worker: return
        existing=set(self.paths()); rejected=[]
        for value in paths:
            path=Path(value).expanduser()
            if not path.is_file() or path.suffix.lower() not in self.allowed():
                rejected.append(path.name); continue
            key=str(path.resolve())
            if key in existing: continue
            item=QListWidgetItem(f"{path.name}  ·  {format_bytes(path.stat().st_size)}")
            item.setData(Qt.UserRole,key); item.setToolTip(key); self.files.addItem(item); existing.add(key)
        if self.files.count() and self.files.currentRow()<0: self.files.setCurrentRow(0)
        if rejected: show_error(self,"Unsupported files: "+", ".join(rejected[:8]))
    def remove_selected(self):
        """Remove selected entries without touching files on disk."""
        for item in self.files.selectedItems(): self.files.takeItem(self.files.row(item))
    def move_file(self,delta):
        """Move one selected item up or down in the processing order."""
        row=self.files.currentRow()
        if 0<=row+delta<self.files.count() and row>=0:
            item=self.files.takeItem(row); self.files.insertItem(row+delta,item); self.files.setCurrentRow(row+delta)
    def select_folder(self):
        """Choose output folder."""
        folder=QFileDialog.getExistingDirectory(self,self.t("Output folder"),self.folder.text())
        if folder: self.folder.setText(folder)
    def open_folder(self):
        """Open output folder in Explorer."""
        folder=Path(self.folder.text())
        if folder.is_dir(): QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder.resolve())))
        else: show_error(self,"Choose an existing output folder.")
    def preview_input(self,item,*_):
        """Show thumbnail and metadata of the focused input."""
        if item: self.show_preview(item.data(Qt.UserRole),"Input preview")
        else:
            self.preview.clear(); self.preview_info.clear(); self.preview_path=None
            self.preview_count=1; self.preview_index=0; self.update_page_nav()
    def preview_result(self,*_):
        """Show selected output thumbnail."""
        path=self.results.currentData()
        if path: self.show_preview(path,"Output preview")
    def update_page_nav(self):
        """Show page buttons only for multi-page previews."""
        visible=self.preview_count>1
        for w in (self.prev_page,self.next_page,self.page_count): w.setVisible(visible)
        self.prev_page.setEnabled(self.preview_index>0)
        self.next_page.setEnabled(self.preview_index+1<self.preview_count)
        self.page_count.setText(f"{self.preview_index+1} / {self.preview_count}")
    def step_preview(self,delta):
        """Move through a PDF without rendering all pages in memory."""
        index=self.preview_index+delta
        if self.preview_path and 0<=index<self.preview_count:
            self.show_preview(self.preview_path,self.preview_kind,index)
    def show_preview(self,path,title,page_index=0):
        """Refresh a bounded image/PDF preview or display a short text report."""
        self.preview.clear(); self.preview.setAlignment(Qt.AlignCenter); self.preview.setWordWrap(False)
        self.preview_kind=title; self.preview_title.setText(self.t(title)); self.preview_path=path
        self.preview_index=int(page_index); self.preview_count=1
        self.preview_info.setText(Path(path).name)
        try:
            suffix=Path(path).suffix.lower()
            if suffix==".txt":
                with open(path,"r",encoding="utf-8",errors="replace") as stream: report=stream.read(500)
                self.preview.setAlignment(Qt.AlignLeft|Qt.AlignVCenter); self.preview.setWordWrap(True)
                self.preview.setText("\n".join(report.splitlines()[:5])+"\n…")
                return
            if suffix==".pdf":
                import fitz
                with fitz.open(str(path)) as doc:
                    if doc.needs_pass: raise ValueError("Unlock the document to preview.")
                    self.preview_count=len(doc)
            pix,meta=preview_pixmap(path,page_index=self.preview_index)
            self.preview.setPixmap(pix.scaled(max(200,self.preview.width()-12),145,Qt.KeepAspectRatio,Qt.SmoothTransformation))
            self.preview_info.setText(f"{meta} · {format_bytes(Path(path).stat().st_size)}")
        except Exception as exc: self.preview.setText(self.t("Preview unavailable")); self.preview_info.setText(str(exc))
        finally: self.update_page_nav()
    def open_result(self):
        """Open a selected generated file with its registered Windows application."""
        path=self.results.currentData()
        if path: QDesktopServices.openUrl(QUrl.fromLocalFile(path))
        else: show_error(self,"No result selected.")
    def print_preview(self):
        """Open the native Qt print preview for an image or PDF, scaled to printable area."""
        path=self.preview_path
        if not path or Path(path).suffix.lower()==".txt": show_error(self,"Select a photo or PDF to preview."); return
        choice=QMessageBox.question(self,"Print preview","Preview fits content to the printable area. For exact physical photo sizes, print at 100% / actual size in your print application. Continue?")
        if choice!=QMessageBox.Yes: return
        printer=QPrinter(QPrinter.HighResolution); printer.setPaperSize(QPrinter.A4)
        dlg=QPrintPreviewDialog(printer,self); dlg.resize(900,650)
        def paint(device):
            painter=QPainter()
            doc=None
            try:
                pdf=Path(path).suffix.lower()==".pdf"
                if pdf:
                    import fitz
                    doc=fitz.open(path)
                    if doc.needs_pass: raise ValueError("Unlock the PDF first.")
                if not painter.begin(device): raise ValueError("Cannot initialize printer.")
                for idx in range(len(doc) if doc is not None else 1):
                    if idx: device.newPage()
                    if doc is not None:
                        page=doc[idx]; scale=min(150/72,1800/max(page.rect.width,page.rect.height))
                        pix=page.get_pixmap(matrix=fitz.Matrix(scale,scale),colorspace=fitz.csRGB)
                        image=QImage(pix.samples,pix.width,pix.height,pix.stride,QImage.Format_RGB888).copy()
                        pixmap=QPixmap.fromImage(image)
                    else: pixmap,_=preview_pixmap(path,1800)
                    rect=device.pageRect(); pixmap=pixmap.scaled(rect.size(),Qt.KeepAspectRatio,Qt.SmoothTransformation)
                    painter.drawPixmap(rect.x()+(rect.width()-pixmap.width())//2,rect.y()+(rect.height()-pixmap.height())//2,pixmap)
            except Exception as exc: self.status.setText(str(exc))
            finally:
                if painter.isActive(): painter.end()
                if doc is not None: doc.close()
        dlg.paintRequested.connect(paint); dlg.exec_()
    def set_running(self,running):
        """Disable input mutation while a job owns its snapshot."""
        for w in (self.files,self.operation,self.options_scroll,self.folder,self.browse,self.add_btn,self.remove_btn,self.clear_btn,self.up,self.down,self.run_btn,self.print_btn): w.setEnabled(not running)
        self.cancel_btn.setEnabled(running)
    def start(self):
        """Validate selection and initiate the background job."""
        if self.worker: return
        if not self.can_start(): show_error(self,"Finish the active job before running another batch."); return
        paths=self.paths(); action=self.operation.currentData(); options=self.values()
        if not paths: show_error(self,"Select at least one input file."); return
        if not self.folder.text().strip(): show_error(self,"Choose an output folder."); return
        if any(Path(p).suffix.lower() not in self.allowed() for p in paths):
            show_error(self,"Remove files not supported by the selected tool."); return
        if self.module=="photo" and action=="signature_cleanup" and options.get("transparent") and options.get("_ext")!=".png":
            show_error(self,"Choose PNG for transparent signatures."); return
        if self.module=="pdf" and action=="compress" and options.get("preset")!="lossless":
            ans=QMessageBox.question(self,"Raster compression","This makes image-only PDFs: text selection, links, forms and signatures are lost. Continue?")
            if ans!=QMessageBox.Yes: return
        self.results.clear(); self.outputs=[]; self.before.setText("—"); self.after.setText("—")
        self.errors.clear(); self.errors.hide()
        self.worker=Worker(self.module,action,paths,self.folder.text(),options,self)
        self.worker.progress.connect(self.update_progress); self.worker.completed.connect(self.finish)
        self.set_running(True); self.progress.setRange(0,0); self.status.setText(self.t("Processing"))
        self.worker.start()
    def cancel(self):
        """Request safe cancellation between files."""
        if self.worker: self.worker.requestInterruption(); self.status.setText("Cancelling after current input…"); self.cancel_btn.setEnabled(False)
    def update_progress(self,done,total):
        """Update batch count when a file completes."""
        self.progress.setRange(0,total); self.progress.setValue(done); self.status.setText(f"{self.t('Processing')}  {done}/{total}")
    def finish(self,records,errors,cancelled):
        """Present real results and per-file errors; release worker safely."""
        worker=self.worker; self.worker=None
        if worker: worker.wait(); worker.deleteLater()
        self.set_running(False); self.progress.setRange(0,100); self.progress.setValue(0 if cancelled or (errors and not records) else 100)
        self.last_records=records; self.outputs=[path for rec in records for path in rec["outputs"]]
        self.results.clear()
        for path in self.outputs: self.results.addItem(Path(path).name,path)
        if not self.outputs: self.results.addItem(self.t("No results yet"),None)
        self.before.setText(format_bytes(sum(r["before"] for r in records)) if records else "—")
        self.after.setText(format_bytes(sum(r["after"] for r in records)) if records else "—")
        self.status.setText(f"{self.t('Cancelled' if cancelled else 'Completed')} · {len(self.outputs)} output(s) · {len(errors)} {self.t('Errors')}")
        if errors: self.errors.setPlainText("\n".join(errors)); self.errors.show()
        if records: self.result_ready.emit(records)
        for w in self.fields.values():
            if isinstance(w,QLineEdit) and w.echoMode()==QLineEdit.Password: w.clear()
