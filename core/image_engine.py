# SPDX-License-Identifier: AGPL-3.0-or-later
"""Offline Pillow photo processing. Originals are never modified."""
import io
import math
import shutil
from pathlib import Path
from PIL import Image, ImageOps, ImageDraw, ImageFont, ImageEnhance, ImageFilter
from .utils import validate_image, atomic_write, unique_path, MAX_PIXELS

FORMATS = {"JPG":"JPEG","JPEG":"JPEG","PNG":"PNG","WEBP":"WEBP","BMP":"BMP","TIFF":"TIFF","TIF":"TIFF"}
EXTENSIONS = {"JPEG":".jpg","PNG":".png","WEBP":".webp","BMP":".bmp","TIFF":".tiff"}
RESAMPLE = Image.Resampling.LANCZOS

def _load(path):
    """Load a safe, EXIF-oriented working copy."""
    validate_image(path)
    with Image.open(path) as src:
        image = ImageOps.exif_transpose(src)
        image.load()
        return image

def _rgb(image):
    """Composite transparent pixels onto white for JPEG/printing."""
    if image.mode in ("RGBA", "LA") or "transparency" in image.info:
        rgba = image.convert("RGBA")
        base = Image.new("RGB", rgba.size, "white")
        base.paste(rgba, mask=rgba.getchannel("A"))
        return base
    return image.convert("RGB")

def _encode(image, fmt, quality=90, dpi=300):
    """Encode a working image in memory using appropriate format options."""
    fmt = FORMATS.get(str(fmt).upper().lstrip("."), str(fmt).upper())
    if fmt not in EXTENSIONS: raise ValueError("Choose a supported output format.")
    out = io.BytesIO()
    if fmt in ("JPEG","BMP"):
        image = _rgb(image)
    elif image.mode not in ("RGB","RGBA","L","P","1"):
        image = image.convert("RGB")
    kwargs = {"dpi":(dpi,dpi)}
    if fmt == "JPEG": kwargs.update(quality=int(quality), optimize=True, progressive=False)
    elif fmt == "WEBP": kwargs.update(quality=int(quality), method=4)
    elif fmt == "PNG": kwargs.update(optimize=True)
    elif fmt == "TIFF": kwargs.update(compression="tiff_lzw")
    image.save(out, format=fmt, **kwargs)
    return out.getvalue()

def _write(image, output, quality=90, dpi=300):
    """Save in format inferred from the output extension."""
    return atomic_write(output, _encode(image, Path(output).suffix, quality, dpi))

def _dimensions(w,h):
    """Guard against unreasonable output dimensions."""
    if min(w,h) < 1 or w*h > MAX_PIXELS:
        raise ValueError("Output dimensions must be positive and under 20 megapixels.")
    return int(w), int(h)

class ImageEngine:
    """Stateless image operations, suitable for a background worker."""

    @staticmethod
    def compress(input_path, output_path, target_kb=50, quality=95, min_quality=10, allow_resize=True, dpi=300):
        """Fit a JPG/WEBP/PNG/BMP/TIFF under a size ceiling, or fail honestly."""
        target = int(float(target_kb)*1024)
        if target < 1024: raise ValueError("Target must be at least 1 KB.")
        if not 1 <= min_quality <= quality <= 100: raise ValueError("Invalid quality range.")
        image = _load(input_path)
        fmt = FORMATS.get(Path(output_path).suffix.lstrip(".").upper())
        if fmt is None: raise ValueError("Unsupported output format.")
        # Prefer original dimensions. Reduce dimensions only when enabled.
        for _ in range(24):
            if fmt in ("JPEG","WEBP"):
                lo, hi = int(min_quality), int(quality)
                best = None
                while lo <= hi:
                    mid = (lo+hi)//2
                    data = _encode(image,fmt,mid,dpi)
                    if len(data) <= target: best=data; lo=mid+1
                    else: hi=mid-1
                if best is not None: return atomic_write(output_path,best)
            else:
                data = _encode(image,fmt,quality,dpi)
                if len(data) <= target: return atomic_write(output_path,data)
                if fmt == "PNG":
                    for colors in (256,128,64,32):
                        reduced = image.convert("RGBA").quantize(colors=colors, method=Image.Quantize.FASTOCTREE)
                        data = _encode(reduced,fmt,quality,dpi)
                        if len(data) <= target: return atomic_write(output_path,data)
            if not allow_resize or min(image.size)<=24: break
            w,h=image.size
            image=image.resize((max(1,int(w*.80)),max(1,int(h*.80))),RESAMPLE)
        raise ValueError("Could not meet target size. Allow resizing, use JPG/WEBP, or increase the KB limit.")

    @staticmethod
    def resize(input_path, output_path, width=0, height=0, percentage=0, keep_ratio=True, dpi=300):
        """Resize by percentage or pixel dimensions, optionally locking aspect ratio."""
        im = _load(input_path); w,h=im.size
        width,height,percentage=int(width),int(height),float(percentage)
        if percentage>0: nw,nh=round(w*percentage/100),round(h*percentage/100)
        elif not width and not height: raise ValueError("Enter width, height, or percentage.")
        elif keep_ratio:
            ratio=min(width/w if width else float("inf"),height/h if height else float("inf"))
            nw,nh=round(w*ratio),round(h*ratio)
        else: nw,nh=width or w,height or h
        return _write(im.resize(_dimensions(nw,nh),RESAMPLE),output_path,dpi=dpi)

    @staticmethod
    def crop(input_path, output_path, x, y, width, height, dpi=300):
        """Crop using top-left coordinates and rectangle dimensions."""
        im=_load(input_path)
        x,y,w,h=map(int,(x,y,width,height))
        if min(x,y)<0 or min(w,h)<1 or x+w>im.width or y+h>im.height:
            raise ValueError(f"Crop must stay within {im.width} × {im.height} px.")
        return _write(im.crop((x,y,x+w,y+h)),output_path,dpi=dpi)

    @staticmethod
    def convert(input_path, output_path, quality=90, dpi=300):
        """Convert format using the output extension."""
        return _write(_load(input_path),output_path,quality,dpi)

    @staticmethod
    def change_dpi(input_path, output_path, dpi=300):
        """Change print-resolution metadata without resampling pixels."""
        return _write(_load(input_path),output_path,dpi=int(dpi))

    @staticmethod
    def add_watermark(input_path, output_path, text, position="bottom-right", font_size=28, opacity=70, dpi=300):
        """Place a readable, adjustable text watermark."""
        if not text.strip(): raise ValueError("Enter watermark text.")
        im=_load(input_path).convert("RGBA")
        overlay=Image.new("RGBA",im.size)
        draw=ImageDraw.Draw(overlay)
        size=int(font_size)
        candidates=[Path("C:/Windows/Fonts/segoeui.ttf"),Path("C:/Windows/Fonts/Nirmala.ttf"),Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")]
        font=None
        for path in candidates:
            try: font=ImageFont.truetype(str(path),size); break
            except OSError: pass
        font=font or ImageFont.load_default()
        bounds=draw.textbbox((0,0),text,font=font,stroke_width=1)
        tw,th=bounds[2]-bounds[0],bounds[3]-bounds[1]
        margin=max(4,round(min(im.size)*.025))
        if tw+2*margin>im.width or th+2*margin>im.height:
            raise ValueError("Watermark too large; reduce font size or text length.")
        positions={"top-left":(margin,margin),"top-right":(im.width-tw-margin,margin),
                   "center":((im.width-tw)//2,(im.height-th)//2),"bottom-left":(margin,im.height-th-margin),
                   "bottom-right":(im.width-tw-margin,im.height-th-margin)}
        x,y=positions.get(position,positions["bottom-right"])
        alpha=round(255*max(0,min(100,int(opacity)))/100)
        draw.text((x-bounds[0],y-bounds[1]),text,font=font,fill=(255,255,255,alpha),stroke_width=1,stroke_fill=(0,0,0,alpha))
        return _write(Image.alpha_composite(im,overlay),output_path,dpi=dpi)

    @staticmethod
    def rotate(input_path, output_path, angle=90, dpi=300):
        """Rotate clockwise, expanding the canvas."""
        im=_load(input_path)
        rad=math.radians(float(angle)); c,s=abs(math.cos(rad)),abs(math.sin(rad))
        _dimensions(math.ceil(im.width*c+im.height*s),math.ceil(im.width*s+im.height*c))
        return _write(im.rotate(-float(angle),expand=True,fillcolor="white" if im.mode=="RGB" else None),output_path,dpi=dpi)

    @staticmethod
    def flip(input_path, output_path, direction="horizontal", dpi=300):
        """Mirror horizontally or vertically."""
        im=_load(input_path)
        return _write(ImageOps.mirror(im) if direction=="horizontal" else ImageOps.flip(im),output_path,dpi=dpi)

    @staticmethod
    def passport_crop(input_path, output_path, preset="35x45mm", dpi=300, focus_x=50, focus_y=50):
        """Fit an image to a passport aspect ratio, using adjustable crop focus."""
        im=_load(input_path)
        mm=(35,45) if preset=="35x45mm" else (50.8,50.8)
        dims=_dimensions(*(round(x*int(dpi)/25.4) for x in mm))
        fit=ImageOps.fit(im,dims,method=RESAMPLE,centering=(float(focus_x)/100,float(focus_y)/100))
        return _write(fit,output_path,dpi=int(dpi))

    @staticmethod
    def passport_sheet(input_path, output_path, preset="35x45mm", dpi=300, copies=8, gap_mm=4):
        """Lay out passport photos on an A4 printable image with actual-size spacing."""
        if not 1 <= int(copies) <= 100: raise ValueError("Invalid number of copies.")
        dpi=int(dpi)
        mm=(35,45) if preset=="35x45mm" else (50.8,50.8)
        px=lambda v:round(v*dpi/25.4)
        page=Image.new("RGB",_dimensions(px(210),px(297)),"white")
        photo=ImageOps.fit(_rgb(_load(input_path)),(px(mm[0]),px(mm[1])),method=RESAMPLE)
        gap,margin=px(gap_mm),px(8)
        cols=(page.width-2*margin+gap)//(photo.width+gap)
        rows=(page.height-2*margin+gap)//(photo.height+gap)
        if int(copies)>cols*rows: raise ValueError(f"Maximum {cols*rows} photos fit on this A4 sheet.")
        for i in range(int(copies)):
            x=margin+(i%cols)*(photo.width+gap); y=margin+(i//cols)*(photo.height+gap)
            page.paste(photo,(x,y))
            ImageDraw.Draw(page).rectangle((x,y,x+photo.width-1,y+photo.height-1),outline="#cccccc",width=1)
        return _write(page,output_path,dpi=dpi)

    @staticmethod
    def signature_cleanup(input_path, output_path, threshold=220, transparent=False, dpi=300):
        """Clean a pale background and trim to the detected handwriting."""
        gray=ImageOps.autocontrast(ImageOps.grayscale(_load(input_path)))
        threshold=int(threshold)
        alpha=gray.point(lambda p:0 if p>=threshold else 255-p)
        bounds=alpha.getbbox()
        if not bounds: raise ValueError("No signature detected. Adjust threshold.")
        alpha=alpha.crop(bounds)
        pad=max(3,round(min(alpha.size)*.08))
        alpha=ImageOps.expand(alpha,pad,fill=0)
        if transparent:
            result=Image.new("RGBA",alpha.size,(0,0,0,0)); result.putalpha(alpha)
        else:
            result=ImageOps.invert(alpha).convert("RGB")
        return _write(result,output_path,dpi=dpi)

    @staticmethod
    def enhance(input_path, output_path, brightness=100, contrast=100, sharpness=100, grayscale=False, dpi=300):
        """Adjust brightness, contrast, clarity and optional document grayscale."""
        im=_rgb(_load(input_path))
        for cls,val in [(ImageEnhance.Brightness,brightness),(ImageEnhance.Contrast,contrast),(ImageEnhance.Sharpness,sharpness)]:
            im=cls(im).enhance(float(val)/100)
        if grayscale: im=ImageOps.grayscale(im)
        return _write(im,output_path,dpi=dpi)

    @staticmethod
    def id_print_sheet(input_path, output_path, copies=4, orientation="landscape", dpi=300):
        """Place an existing card scan on A4 at CR80 size; never create or alter identity data."""
        dpi=int(dpi); px=lambda mm:round(mm*dpi/25.4)
        size=(px(85.6),px(53.98)) if orientation=="landscape" else (px(53.98),px(85.6))
        image=_rgb(_load(input_path)); image.thumbnail(size,RESAMPLE)
        tile=Image.new("RGB",size,"white"); tile.paste(image,((size[0]-image.width)//2,(size[1]-image.height)//2))
        page=Image.new("RGB",_dimensions(px(210),px(297)),"white")
        gap,margin=px(5),px(8); cols=(page.width-2*margin+gap)//(size[0]+gap); rows=(page.height-2*margin+gap)//(size[1]+gap)
        if not 1<=int(copies)<=cols*rows: raise ValueError(f"Choose 1–{cols*rows} copies.")
        for i in range(int(copies)):
            x=margin+i%cols*(size[0]+gap); y=margin+i//cols*(size[1]+gap)
            page.paste(tile,(x,y)); ImageDraw.Draw(page).rectangle((x,y,x+size[0]-1,y+size[1]-1),outline="#c4c4c4")
        return _write(page,output_path,dpi=dpi)

    @staticmethod
    def form_photo(input_path, output_path, width=200, height=230, target_kb=50, fit="crop", dpi=300, min_kb=0, profile="custom"):
        """Prepare exact pixel dimensions and fit an upper size limit without downscaling."""
        profiles={"photo":(200,230,50,0,"crop"),"signature":(140,60,20,0,"pad")}
        if profile!="custom":
            if profile not in profiles: raise ValueError("Unknown example profile.")
            width,height,target_kb,min_kb,fit=profiles[profile]
        if not 0<=int(min_kb)<=int(target_kb): raise ValueError("Minimum KB must not exceed maximum KB.")
        if Path(output_path).suffix.lower() not in (".jpg",".jpeg"): raise ValueError("Form photo output must be JPEG.")
        im=_rgb(_load(input_path)); dims=_dimensions(int(width),int(height))
        if fit=="crop":
            im=ImageOps.fit(im,dims,method=RESAMPLE)
        else:
            im.thumbnail(dims,RESAMPLE)
            canvas=Image.new("RGB",dims,"white")
            canvas.paste(im,((dims[0]-im.width)//2,(dims[1]-im.height)//2)); im=canvas
        target=int(target_kb)*1024; minimum=int(min_kb)*1024
        # Search highest quality first; do not artificially append bytes to meet a minimum.
        for quality in range(100,4,-1):
            data=_encode(im,"JPEG",quality,int(dpi))
            if minimum<=len(data)<=target: return atomic_write(output_path,data)
        raise ValueError("Cannot meet the requested KB range with these fixed dimensions. Review the portal requirements or choose a different source.")

    @staticmethod
    def form_check(input_path, output_path, width=0, height=0, min_kb=0, target_kb=50, format_required="JPEG"):
        """Write a local technical validation report; does not certify official acceptance."""
        validate_image(input_path)
        path=Path(input_path)
        if not 0<=int(min_kb)<=int(target_kb): raise ValueError("Minimum KB must not exceed maximum KB.")
        with Image.open(path) as image:
            fmt=image.format; w,h=image.size; dpi=image.info.get("dpi")
        size=path.stat().st_size
        checks=[("File format",format_required=="any" or fmt==format_required,fmt),
                ("Width",not width or w==int(width),f"{w} px"),
                ("Height",not height or h==int(height),f"{h} px"),
                ("File size",int(min_kb)*1024<=size<=int(target_kb)*1024,f"{size/1024:.2f} KB ({size} bytes)")]
        lines=["FORMREADY — technical form check",f"File: {path.name}",f"Overall: {'PASS' if all(c[1] for c in checks) else 'FAIL'}",""]
        lines += [f"{name}: {'PASS' if ok else 'FAIL'} — {value}" for name,ok,value in checks]
        lines += [f"DPI metadata: {dpi or 'not specified'}","","Only the selected technical criteria were checked. Verify current portal instructions."]
        return atomic_write(output_path,("\n".join(lines)+"\n").encode("utf-8"))

    @staticmethod
    def document_cleanup(input_path, output_path, mode="grayscale", threshold=160, contrast=120, dpi=300):
        """Improve document readability without fabricating or erasing document information."""
        im=ImageOps.grayscale(_load(input_path))
        im=ImageOps.autocontrast(im,cutoff=1)
        im=ImageEnhance.Contrast(im).enhance(int(contrast)/100)
        if mode=="binary": im=im.point(lambda v:255 if v>=int(threshold) else 0)
        return _write(im,output_path,dpi=int(dpi))

    @staticmethod
    def border(input_path, output_path, padding=10, color="white", dpi=300):
        """Add a uniform canvas border, preserving the original pixels."""
        im=_rgb(_load(input_path)); pad=int(padding)
        _dimensions(im.width+2*pad,im.height+2*pad)
        if pad<0 or color not in ("white","black","gray"): raise ValueError("Invalid border options.")
        return _write(ImageOps.expand(im,border=pad,fill=color),output_path,dpi=int(dpi))

    @staticmethod
    def batch_rename(input_path, output_path):
        """Copy a source to a new filename, leaving the original unchanged."""
        validate_image(input_path)
        if Path(output_path).exists(): raise FileExistsError("Output exists.")
        shutil.copyfile(input_path,output_path); return Path(output_path)

    @staticmethod
    def batch_process(paths, output_dir, operation, params=None, extension=".jpg", progress=None):
        """Process files sequentially, returning successes and per-file errors."""
        if operation not in {"compress","resize","crop","convert","change_dpi","add_watermark","rotate","flip","passport_crop","passport_sheet","signature_cleanup","enhance","id_print_sheet","form_photo","document_cleanup","border"}:
            raise ValueError("Unknown image operation.")
        result,errors=[],[]
        for i,path in enumerate(paths):
            try:
                dest=unique_path(output_dir,f"{Path(path).stem}_{operation}{extension}")
                result.append(getattr(ImageEngine,operation)(path,dest,**(params or {})))
            except Exception as e: errors.append((str(path),str(e)))
            if progress: progress(i+1,len(paths))
        return result,errors
