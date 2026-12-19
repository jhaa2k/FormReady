# SPDX-License-Identifier: AGPL-3.0-or-later
"""Operation coordinator shared by GUI and tests."""
from pathlib import Path
from .utils import unique_path, create_output_dir, format_bytes, safe_filename

PHOTO_OPS={"compress","resize","crop","convert","change_dpi","add_watermark","rotate","flip","passport_crop","passport_sheet","signature_cleanup","enhance","id_print_sheet","batch_rename","form_photo","form_check","document_cleanup","border"}

def execute(module, action, paths, folder, options, progress=lambda *_:None, cancelled=lambda:False):
    """Execute a selected operation with sequential processing and per-file results."""
    folder=create_output_dir(folder)
    paths=[Path(p) for p in paths]
    if not paths: raise ValueError("Select at least one input file.")
    options=dict(options)
    if module=="photo":
        from .image_engine import ImageEngine
    elif module=="pdf":
        from .pdf_engine import PDFEngine
    elif module=="ocr":
        from .ocr_engine import recognize
    else:
        raise ValueError("Unknown module.")
    records=[]; errors=[]
    def record(src, outputs):
        """Collect result path and sizes; no source contents stored by this function."""
        outputs=outputs if isinstance(outputs,list) else [outputs]
        src=src if isinstance(src,list) else [src]
        records.append({"inputs":[str(p) for p in src],"outputs":[str(p) for p in outputs],
                        "before":sum(p.stat().st_size for p in src),"after":sum(Path(p).stat().st_size for p in outputs)})
    if module=="pdf" and action in ("merge","images_to_pdf"):
        if cancelled(): return records,errors,True
        dest=unique_path(folder,"merged.pdf" if action=="merge" else "images.pdf")
        result=getattr(PDFEngine,action)(paths,dest,**options)
        record(paths,result); progress(1,1)
        return records,errors,cancelled()
    ext=options.pop("_ext",".jpg")
    for i,path in enumerate(paths):
        if cancelled(): return records,errors,True
        try:
            if module=="photo":
                if action not in PHOTO_OPS: raise ValueError("Unknown action.")
                if action=="batch_rename":
                    prefix=safe_filename(options.get("prefix","photo"))
                    dest=unique_path(folder,f"{prefix}_{i+1:03}{path.suffix.lower()}")
                    result=ImageEngine.batch_rename(path,dest)
                else:
                    output_ext=".txt" if action=="form_check" else ext
                    dest=unique_path(folder,f"{path.stem}_{action}{output_ext}")
                    result=getattr(ImageEngine,action)(path,dest,**options)
            elif module=="ocr":
                dest=unique_path(folder,f"{path.stem}_text.txt")
                result=recognize(path,dest,**options)
            else:
                if action in ("split","pdf_to_images"):
                    result=getattr(PDFEngine,action)(path,folder,**options)
                else:
                    dest=unique_path(folder,f"{path.stem}_{action}.pdf")
                    result=getattr(PDFEngine,action)(path,dest,**options)
            record(path,result)
        except Exception as exc:
            errors.append(f"{path.name}: {exc}")
        progress(i+1,len(paths))
    return records,errors,cancelled()
