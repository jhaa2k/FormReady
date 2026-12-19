# SPDX-License-Identifier: AGPL-3.0-or-later
"""PDF editing, rendering and document compression with bounded page memory."""
from pathlib import Path
from tempfile import TemporaryDirectory, NamedTemporaryFile
import io
import shutil
import fitz
from PIL import Image
from pypdf import PdfReader, PdfWriter
from .image_engine import _load, _rgb, _encode
from .utils import validate_pdf, parse_pages, unique_path, MAX_PIXELS, MAX_PDF_PAGES, atomic_write

def _open(path, password=None):
    """Open a validated PDF and reject locked inputs unless a password is supplied."""
    doc=fitz.open(str(path))
    try:
        if not doc.is_pdf or not 1<=doc.page_count<=MAX_PDF_PAGES:
            raise ValueError("Expected a PDF with 1–2,000 pages.")
        if doc.needs_pass and (not password or not doc.authenticate(password)):
            raise ValueError("PDF is password protected. Use Unlock with its correct password.")
        return doc
    except Exception:
        doc.close(); raise

def _save(doc, output):
    """Save a PDF to a temporary sibling file and publish only on success."""
    path=Path(output)
    if path.exists(): raise FileExistsError("Output already exists.")
    temp=path.with_name(f".{path.name}.formready-part")
    if temp.exists(): raise FileExistsError("Temporary output exists; choose another output folder.")
    try:
        doc.save(str(temp),garbage=4,deflate=True)
        temp.replace(path)
    finally:
        if temp.exists(): temp.unlink()
    return path

def _writer_save(writer, output):
    """Write pypdf output safely, to disk rather than an in-memory buffer."""
    path=Path(output)
    if path.exists(): raise FileExistsError("Output already exists.")
    temp=None
    try:
        with NamedTemporaryFile(dir=path.parent,prefix=".formready-",suffix=".part",delete=False) as stream:
            temp=Path(stream.name)
            writer.write(stream)
        if path.exists(): raise FileExistsError("Output already exists.")
        temp.replace(path)
    finally:
        if temp is not None and temp.exists(): temp.unlink()
    return path

def _render(page, dpi):
    """Render a page while limiting extreme or malicious page dimensions."""
    scale=float(dpi)/72
    width,height=page.rect.width*scale,page.rect.height*scale
    if width*height > MAX_PIXELS:
        raise ValueError("PDF page exceeds rendering safety limit. Select lower DPI.")
    return page.get_pixmap(matrix=fitz.Matrix(scale,scale),colorspace=fitz.csRGB,alpha=False)

class PDFEngine:
    """Stateless PDF actions; each output is created separately."""

    @staticmethod
    def merge(input_paths, output_path):
        """Merge documents in the selected list order."""
        if not input_paths: raise ValueError("Select PDFs to merge.")
        with fitz.open() as out:
            for path in input_paths:
                with _open(path) as src:
                    if out.page_count+src.page_count>MAX_PDF_PAGES: raise ValueError("Merged PDF exceeds 2,000 pages.")
                    out.insert_pdf(src)
            return _save(out,output_path)

    @staticmethod
    def split(input_path, output_dir, pages="", every=1):
        """Split specified comma-separated ranges, or batches of N consecutive pages."""
        outputs=[]
        with _open(input_path) as src:
            if str(pages).strip():
                groups=[parse_pages(group,src.page_count) for group in pages.split(";")]
            else:
                n=int(every)
                if n<1: raise ValueError("Pages per part must be at least 1.")
                groups=[list(range(i,min(i+n,src.page_count))) for i in range(0,src.page_count,n)]
            for i,group in enumerate(groups,1):
                with fitz.open() as out:
                    for index in group: out.insert_pdf(src,from_page=index,to_page=index)
                    outputs.append(_save(out,unique_path(output_dir,f"{Path(input_path).stem}_part_{i:03}.pdf")))
        return outputs

    @staticmethod
    def extract_pages(input_path, output_path, pages):
        """Extract selected pages in the requested order."""
        with _open(input_path) as src, fitz.open() as out:
            for index in parse_pages(pages,src.page_count):
                out.insert_pdf(src,from_page=index,to_page=index)
            return _save(out,output_path)

    @staticmethod
    def reorder_pages(input_path, output_path, pages):
        """Reorder every page exactly once."""
        with _open(input_path) as src, fitz.open() as out:
            indexes=parse_pages(pages,src.page_count)
            if len(indexes)!=src.page_count: raise ValueError("Reorder must include every page exactly once.")
            for index in indexes: out.insert_pdf(src,from_page=index,to_page=index)
            return _save(out,output_path)

    @staticmethod
    def delete_pages(input_path, output_path, pages):
        """Create a new PDF omitting selected pages."""
        with _open(input_path) as src, fitz.open() as out:
            indexes=set(parse_pages(pages,src.page_count))
            if len(indexes)==src.page_count: raise ValueError("Cannot delete all pages.")
            for index in range(src.page_count):
                if index not in indexes: out.insert_pdf(src,from_page=index,to_page=index)
            return _save(out,output_path)

    @staticmethod
    def rotate(input_path, output_path, angle=90, pages=""):
        """Rotate selected pages clockwise in multiples of 90 degrees."""
        angle=int(angle)
        if angle%90: raise ValueError("PDF rotation must be a multiple of 90 degrees.")
        with _open(input_path) as src:
            indexes=parse_pages(pages,src.page_count) if pages.strip() else list(range(src.page_count))
            for index in indexes:
                page=src[index]; page.set_rotation((page.rotation+angle)%360)
            return _save(src,output_path)

    @staticmethod
    def crop(input_path, output_path, left=0, top=0, right=0, bottom=0, pages=""):
        """Inset the visible CropBox by millimetres; this is not permanent redaction."""
        with _open(input_path) as doc:
            indexes=parse_pages(pages,doc.page_count) if pages.strip() else range(doc.page_count)
            for index in indexes:
                page=doc[index]; box=page.cropbox
                new=fitz.Rect(box.x0+float(left)*72/25.4,box.y0+float(top)*72/25.4,
                              box.x1-float(right)*72/25.4,box.y1-float(bottom)*72/25.4)
                if min(float(left),float(top),float(right),float(bottom))<0 or new.is_empty:
                    raise ValueError("Crop margins are outside the page.")
                page.set_cropbox(new)
            return _save(doc,output_path)

    @staticmethod
    def images_to_pdf(input_paths, output_path, layout="A4", margin_mm=8, quality=90):
        """Combine image files into a multipage PDF, one image per page."""
        if not 1<=len(input_paths)<=MAX_PDF_PAGES: raise ValueError("Choose 1–2,000 images.")
        with fitz.open() as doc:
            for path in input_paths:
                image=_rgb(_load(path))
                # Original: cap physical page to 300 DPI pixel dimensions.
                if layout=="original": w,h=image.width*72/300,image.height*72/300; margin=0
                else:
                    w,h=(595.28,841.89) if layout=="A4" else (841.89,595.28)
                    margin=float(margin_mm)*72/25.4
                if min(w,h)<2*margin: raise ValueError("Margin is too large.")
                page=doc.new_page(width=w,height=h)
                page.insert_image(fitz.Rect(margin,margin,w-margin,h-margin),
                                  stream=_encode(image,"JPEG",quality),keep_proportion=True)
            return _save(doc,output_path)

    @staticmethod
    def pdf_to_images(input_path, output_dir, dpi=150, pages="", fmt="PNG", quality=90):
        """Render selected PDF pages to individual images."""
        outputs=[]
        with _open(input_path) as doc:
            indexes=parse_pages(pages,doc.page_count) if pages.strip() else range(doc.page_count)
            for idx in indexes:
                pix=_render(doc[idx],dpi)
                im=Image.frombytes("RGB",(pix.width,pix.height),pix.samples)
                del pix
                ext=".jpg" if fmt.upper() in ("JPG","JPEG") else ".png"
                dst=unique_path(output_dir,f"{Path(input_path).stem}_page_{idx+1:03}{ext}")
                outputs.append(atomic_write(dst,_encode(im,fmt,quality,int(dpi))))
        return outputs

    @staticmethod
    def compress(input_path, output_path, preset="lossless", target_kb=0):
        """Optimize losslessly, or explicitly rasterize pages at selected quality."""
        target=int(float(target_kb)*1024)
        output=Path(output_path)
        if output.exists(): raise FileExistsError("Output already exists.")
        with TemporaryDirectory(dir=output.parent) as tmp:
            trial=Path(tmp)/"trial.pdf"
            with _open(input_path) as src:
                _save(src,trial)
                original=Path(input_path)
                if trial.stat().st_size>original.stat().st_size:
                    shutil.copyfile(original,trial)
                if preset=="lossless":
                    if target and trial.stat().st_size>target:
                        raise ValueError("Lossless compression cannot meet target. Choose a raster preset or a larger size.")
                    trial.replace(output); return output
                settings={"screen":(96,48),"ebook":(150,65),"printer":(220,82)}
                if preset not in settings: raise ValueError("Choose a valid PDF quality.")
                dpi,quality=settings[preset]
                for _ in range(9):
                    if trial.exists(): trial.unlink()
                    with fitz.open() as out:
                        for page in src:
                            pix=_render(page,dpi)
                            im=Image.frombytes("RGB",(pix.width,pix.height),pix.samples); del pix
                            new=out.new_page(width=page.rect.width,height=page.rect.height)
                            new.insert_image(new.rect,stream=_encode(im,"JPEG",quality))
                        _save(out,trial)
                    if not target or trial.stat().st_size<=target:
                        trial.replace(output); return output
                    if dpi<=45 and quality<=20: break
                    dpi=max(45,round(dpi*.8)); quality=max(20,round(quality*.8))
            raise ValueError("Could not meet PDF target. Increase size or split the document.")

    @staticmethod
    def page_numbers(input_path, output_path, start=1, font_size=11, pages=""):
        """Add legible page numbers to selected pages, leaving the source unchanged."""
        with _open(input_path) as doc:
            indexes=parse_pages(pages,doc.page_count) if pages.strip() else range(doc.page_count)
            for offset,index in enumerate(indexes):
                page=doc[index]
                rect=page.rect * page.derotation_matrix
                text=str(int(start)+offset)
                x=max(6,(rect.width-fitz.get_text_length(text,fontsize=int(font_size)))/2)
                y=rect.height-12
                if y<int(font_size): raise ValueError("Page too small for numbering.")
                page.insert_text((x,y),text,fontsize=int(font_size),color=(0,0,0),overlay=True)
            return _save(doc,output_path)

    @staticmethod
    def watermark(input_path, output_path, text="COPY", font_size=28, opacity=30, pages=""):
        """Overlay a visible label on a personal or business PDF copy."""
        text=str(text).strip()
        if not text or len(text)>80: raise ValueError("Enter 1–80 characters.")
        if not text.isascii(): raise ValueError("PDF watermark uses Latin/ASCII text in this version.")
        with _open(input_path) as doc:
            indexes=parse_pages(pages,doc.page_count) if pages.strip() else range(doc.page_count)
            for index in indexes:
                page=doc[index]; rect=page.rect * page.derotation_matrix
                width=fitz.get_text_length(text,fontsize=int(font_size))
                if width>rect.width-16: raise ValueError("Watermark too wide for a selected page.")
                page.insert_text(((rect.width-width)/2,rect.height/2),text,fontsize=int(font_size),color=(0.25,0.25,0.25),fill_opacity=int(opacity)/100,overlay=True)
            return _save(doc,output_path)

    @staticmethod
    def protect(input_path, output_path, password):
        """Encrypt PDF using AES-256 with pypdf's cryptography support."""
        if not password: raise ValueError("Enter a password.")
        validate_pdf(input_path)
        reader=PdfReader(str(input_path))
        if reader.is_encrypted: raise ValueError("Unlock the PDF first.")
        writer=PdfWriter()
        writer.append(reader)
        writer.encrypt(password,algorithm="AES-256")
        return _writer_save(writer,output_path)

    @staticmethod
    def unlock(input_path, output_path, password):
        """Remove password protection using the supplied valid password."""
        validate_pdf(input_path)
        reader=PdfReader(str(input_path))
        if not reader.is_encrypted: raise ValueError("PDF is not password protected.")
        if not reader.decrypt(password): raise ValueError("Incorrect PDF password.")
        writer=PdfWriter(); writer.append(reader)
        return _writer_save(writer,output_path)
