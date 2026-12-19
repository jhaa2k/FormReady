# SPDX-License-Identifier: AGPL-3.0-or-later
"""Declarative tool catalog: stable operation keys and localized UI labels."""
# Field tuple: key, label, widget type, default, optional bounds/choices.
def num(k,l,d,low,high): return (k,l,"number",d,(low,high))
def edit(k,l,d=""): return (k,l,"text",d,None)
def check(k,l,d=False): return (k,l,"check",d,None)
def choice(k,l,d,items): return (k,l,"choice",d,items)
def password(k,l): return (k,l,"password","",None)
def dpi(): return choice("dpi","DPI",300,[(72,"72"),(150,"150"),(300,"300")])
def ext(): return choice("_ext","Output format",".jpg",[(".jpg","JPG"),(".png","PNG"),(".webp","WEBP"),(".bmp","BMP"),(".tiff","TIFF")])
def passport(): return choice("preset","Photo size","35x45mm",[("35x45mm","35 × 45 mm"),("2x2","2 × 2 inch")])
def pages(optional=False): return edit("pages","Pages (blank = all)" if optional else "Pages / order","" if optional else "1")
PHOTO={
 "compress":("Compress to KB","Choose a size ceiling. Dimensions may shrink if enabled.",[num("target_kb","Target KB",50,1,100000),num("quality","Maximum quality",95,10,100),check("allow_resize","Allow smaller dimensions",True),ext(),dpi()]),
 "resize":("Resize","Use percentage, or width and height. Zero leaves a dimension automatic.",[num("width","Width (px)",600,0,10000),num("height","Height (px)",0,0,10000),num("percentage","Scale (%)",0,0,500),check("keep_ratio","Keep aspect ratio",True),ext(),dpi()]),
 "crop":("Crop","Enter crop coordinates from the top-left of the original.",[num("x","Left X (px)",0,0,10000),num("y","Top Y (px)",0,0,10000),num("width","Width (px)",300,1,10000),num("height","Height (px)",400,1,10000),ext(),dpi()]),
 "convert":("Convert format","Convert each image to the chosen format.",[ext(),num("quality","Quality",90,1,100),dpi()]),
 "change_dpi":("Change DPI","Set print metadata without changing pixel dimensions. WebP may not retain DPI.",[dpi(),ext()]),
 "add_watermark":("Text watermark","Add text with adjustable position, size and opacity.",[edit("text","Watermark text"),choice("position","Position","bottom-right",[(x,x) for x in ("top-left","top-right","center","bottom-left","bottom-right")]),num("font_size","Font size",28,8,256),num("opacity","Opacity (%)",70,0,100),ext(),dpi()]),
 "passport_crop":("Passport crop","Adjust centered crop focus. Check photo requirements before submission.",[passport(),dpi(),num("focus_x","Horizontal focus (%)",50,0,100),num("focus_y","Vertical focus (%)",50,0,100),ext()]),
 "passport_sheet":("Passport print sheet","Create an A4 sheet at actual print dimensions.",[passport(),dpi(),num("copies","Copies",8,1,100),num("gap_mm","Gap (mm)",4,1,20),ext()]),
 "rotate":("Rotate photo","Rotate the image clockwise.",[num("angle","Angle (degrees)",90,-360,360),ext(),dpi()]),
 "flip":("Flip photo","Mirror the image horizontally or vertically.",[choice("direction","Direction","horizontal",[("horizontal","Horizontal"),("vertical","Vertical")]),ext(),dpi()]),
 "signature_cleanup":("Signature cleanup","Remove pale paper and crop around existing handwriting.",[num("threshold","Background threshold",220,1,255),check("transparent","Transparent background (PNG)",True),choice("_ext","Output format",".png",[(".png","PNG"),(".jpg","JPG")]),dpi()]),
 "enhance":("Enhance photo","Adjust brightness, contrast and sharpness for scanned documents.",[num("brightness","Brightness (%)",100,0,300),num("contrast","Contrast (%)",110,0,300),num("sharpness","Sharpness (%)",120,0,300),check("grayscale","Grayscale"),ext(),dpi()]),
 "id_print_sheet":("Card print sheet","Print copies of an existing card at CR80 size. Does not create identity documents.",[num("copies","Copies",4,1,20),choice("orientation","Orientation","landscape",[("landscape","Landscape"),("portrait","Portrait")]),dpi(),ext()]),
 "form_photo":("Form photo / signature","Set exact pixels and a KB range. Example profiles override the manual settings; verify the portal's rules.",[choice("profile","Example profile","custom",[("custom","Custom"),("photo","Example photo 200 × 230 / 50 KB"),("signature","Example signature 140 × 60 / 20 KB")]),choice("fit","Fit method","crop",[("crop","Center crop"),("pad","White padding")]),num("width","Width (px)",200,1,4000),num("height","Height (px)",230,1,4000),num("min_kb","Minimum KB",0,0,100000),num("target_kb","Target KB",50,1,100000),choice("_ext","Output format",".jpg",[(".jpg","JPG")]),dpi()]),
 "form_check":("Validate form image","Check dimensions, real format and size. Saves a local PASS/FAIL text report; not an official approval.",[num("width","Width (px, 0 = any)",0,0,10000),num("height","Height (px, 0 = any)",0,0,10000),num("min_kb","Minimum KB",0,0,100000),num("target_kb","Target KB",50,1,100000),choice("format_required","Required format","JPEG",[("JPEG","JPEG"),("PNG","PNG"),("WEBP","WEBP"),("any","Any")])]),
 "document_cleanup":("Document cleanup","Improve readability of scanned documents. Binary mode may remove faint marks.",[choice("mode","Cleanup mode","grayscale",[("grayscale","Grayscale"),("binary","Black and white")]),num("threshold","Threshold",160,1,254),num("contrast","Contrast (%)",120,50,200),ext(),dpi()]),
 "border":("Add border","Add a uniform canvas border without cropping.",[num("padding","Border (px)",10,0,1000),choice("color","Border color","white",[("white","White"),("gray","Gray"),("black","Black")]),ext(),dpi()]),
 "batch_rename":("Batch rename","Copy files to a numbered sequence. Originals are retained.",[edit("prefix","Filename prefix","photo")]),
}
PDF={
 "merge":("Merge PDFs","Merge PDFs in the order shown in the input list.",[]),
 "split":("Split PDF","Use pages per part or groups separated by semicolons (e.g. 1-3;4-5).",[num("every","Pages per part",1,1,2000),edit("pages","Groups (optional)")]),
 "compress":("Compress PDF","Lossless preserves text. Other presets rasterize pages and remove selectable text, links and forms.",[choice("preset","Quality preset","lossless",[(x,x.title()) for x in ("lossless","screen","ebook","printer")]),num("target_kb","Target KB (0 = none)",0,0,100000)]),
 "images_to_pdf":("Images to PDF","Combine images in the order shown, one per page.",[choice("layout","Page layout","A4",[("A4","A4 portrait"),("landscape","A4 landscape"),("original","Original size")]),num("margin_mm","Margin (mm)",8,0,50),num("quality","Quality",90,20,100)]),
 "pdf_to_images":("PDF to images","Render selected PDF pages as images.",[dpi(),pages(True),choice("fmt","Output format","PNG",[("PNG","PNG"),("JPEG","JPG")]),num("quality","Quality",90,1,100)]),
 "rotate":("Rotate pages","Rotate all or selected pages clockwise.",[choice("angle","Angle (degrees)",90,[(90,"90°"),(180,"180°"),(270,"270°")]),pages(True)]),
 "extract_pages":("Extract pages","Enter page numbers and ranges, e.g. 3,1-2.",[pages()]),
 "reorder_pages":("Reorder pages","Enter every page once in the new order, e.g. 3,1,2.",[pages()]),
 "page_numbers":("Page numbers","Add page numbers to selected pages in order.",[num("start","Starting number",1,1,10000),num("font_size","Font size",11,6,36),pages(True)]),
 "watermark":("PDF watermark","Add an ASCII text label to selected pages of a copy.",[edit("text","Watermark text","COPY"),num("font_size","Font size",28,8,100),num("opacity","Opacity (%)",30,1,100),pages(True)]),
 "protect":("Protect PDF","Encrypt the PDF with an AES-256 password.",[password("password","Password")]),
 "unlock":("Unlock PDF","Enter the valid password for a document you are authorized to unlock.",[password("password","Password")]),
 "delete_pages":("Delete pages","Remove selected pages from a copy.",[pages()]),
 "crop":("Crop PDF pages","Set visible margins in millimetres. Crop is not redaction.",[num("left","Left (mm)",0,0,200),num("top","Top (mm)",0,0,200),num("right","Right (mm)",0,0,200),num("bottom","Bottom (mm)",0,0,200),pages(True)]),
}
OCR={"recognize":("Extract text","Uses a local Tesseract installation. PDF text is extracted directly where available.",[choice("language","OCR language","eng",[("eng","English"),("hin","Hindi"),("ori","Odia"),("eng+hin+ori","English + Hindi + Odia")]),edit("tesseract_path","Tesseract executable (optional)")])}
PHOTO={**{key:PHOTO[key] for key in ("form_photo","form_check","compress","signature_cleanup","passport_sheet")},**PHOTO}
CATALOG={"photo":PHOTO,"pdf":PDF,"ocr":OCR}
