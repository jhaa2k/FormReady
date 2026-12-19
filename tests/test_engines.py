# SPDX-License-Identifier: AGPL-3.0-or-later
"""Generated fixtures only; no private documents required."""
import unittest
import tempfile
from pathlib import Path
import random
import shutil
from PIL import Image,ImageDraw,ImageFont
import fitz
from core.image_engine import ImageEngine as I
from core.pdf_engine import PDFEngine as P
from core.utils import parse_pages,unique_path,safe_filename
from core.jobs import execute
from core.ocr_engine import recognize

class Engines(unittest.TestCase):
    """Validate output structure, dimensions, encryption, size and error behavior."""
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.d=Path(self.tmp.name)
        self.image=self.d/"sample.png"
        im=Image.new("RGB",(600,800),"white")
        random.seed(23); pixels=bytes(random.randrange(256) for _ in range(600*800*3))
        Image.frombytes("RGB",(600,800),pixels).save(self.image)
        self.signature=self.d/"signature.png"
        im=Image.new("RGB",(500,160),"white"); ImageDraw.Draw(im).line((20,70,80,20,150,90,300,40,400,100),fill="black",width=7); im.save(self.signature)
        self.pdf=self.d/"sample.pdf"
        with fitz.open() as doc:
            for i in range(3):
                page=doc.new_page(); page.insert_text((60,80),f"Sample page {i+1}")
            doc.save(self.pdf)
    def tearDown(self): self.tmp.cleanup()
    def image_size(self,p):
        with Image.open(p) as im: im.load(); return im.size
    def test_compress_target(self):
        out=self.d/"target.jpg"; I.compress(self.image,out,20)
        self.assertLessEqual(out.stat().st_size,20*1024); self.image_size(out)
        png=self.d/"target.png"; I.compress(self.image,png,15); self.assertLessEqual(png.stat().st_size,15*1024)
    def test_compress_impossible_does_not_publish(self):
        out=self.d/"impossible.bmp"
        with self.assertRaises(ValueError): I.compress(self.image,out,1,allow_resize=False)
        self.assertFalse(out.exists())
    def test_resize(self):
        out=self.d/"resized.jpg"; I.resize(self.image,out,width=300); self.assertEqual(self.image_size(out),(300,400))
        out=self.d/"scale.jpg"; I.resize(self.image,out,percentage=50); self.assertEqual(self.image_size(out),(300,400))
    def test_crop(self):
        out=self.d/"crop.png"; I.crop(self.image,out,30,40,100,200); self.assertEqual(self.image_size(out),(100,200))
        with self.assertRaises(ValueError): I.crop(self.image,self.d/"bad.png",500,0,200,10)
    def test_convert_all_formats(self):
        for ext in ("jpg","png","webp","bmp","tiff"):
            out=self.d/f"convert.{ext}"; I.convert(self.image,out); self.assertEqual(self.image_size(out),(600,800))
    def test_dpi(self):
        out=self.d/"dpi.jpg"; I.change_dpi(self.image,out,150)
        with Image.open(out) as im: self.assertEqual(im.info["dpi"],(150,150)); self.assertEqual(im.size,(600,800))
    def test_watermark_rotate_flip(self):
        out=self.d/"watermark.png"; I.add_watermark(self.image,out,"TEST"); self.assertEqual(self.image_size(out),(600,800))
        out=self.d/"rotate.jpg"; I.rotate(self.image,out,90); self.assertEqual(self.image_size(out),(800,600))
        out=self.d/"flip.png"; I.flip(self.image,out); self.assertEqual(self.image_size(out),(600,800))
    def test_passport(self):
        out=self.d/"passport.jpg"; I.passport_crop(self.image,out); self.assertEqual(self.image_size(out),(413,531))
        out=self.d/"square.jpg"; I.passport_crop(self.image,out,"2x2"); self.assertEqual(self.image_size(out),(600,600))
        out=self.d/"sheet.jpg"; I.passport_sheet(self.image,out); self.assertEqual(self.image_size(out),(2480,3508))
    def test_signature_enhance_card_rename(self):
        out=self.d/"signature_clean.png"; I.signature_cleanup(self.signature,out,transparent=True)
        with Image.open(out) as im: self.assertEqual(im.mode,"RGBA"); self.assertLess(im.width,500)
        out=self.d/"enhanced.png"; I.enhance(self.image,out,grayscale=True)
        with Image.open(out) as im: self.assertEqual(im.mode,"L")
        out=self.d/"card.jpg"; I.id_print_sheet(self.image,out); self.assertEqual(self.image_size(out),(2480,3508))
        out=self.d/"rename.png"; I.batch_rename(self.image,out); self.assertEqual(out.read_bytes(),self.image.read_bytes())
    def test_form_photo(self):
        out=self.d/"form.jpg"; I.form_photo(self.image,out,width=140,height=80,target_kb=15,fit="pad")
        self.assertEqual(self.image_size(out),(140,80)); self.assertLessEqual(out.stat().st_size,15*1024)
    def test_form_profiles_and_validation(self):
        out=self.d/"form_profile.jpg"
        I.form_photo(self.image,out,profile="signature")
        self.assertEqual(self.image_size(out),(140,60))
        self.assertLessEqual(out.stat().st_size,20*1024)
        report=self.d/"check.txt"
        I.form_check(out,report,width=140,height=60,target_kb=20)
        self.assertIn("Overall: PASS",report.read_text(encoding="utf-8"))
        report2=self.d/"fail.txt"
        I.form_check(out,report2,width=141,target_kb=20)
        self.assertIn("Overall: FAIL",report2.read_text(encoding="utf-8"))
        with self.assertRaises(ValueError):
            I.form_photo(self.image,self.d/"invalid.jpg",min_kb=51,target_kb=50)
        records,errors,cancelled=execute("photo","form_check",[self.image],self.d/"report",{"target_kb":10})
        self.assertFalse(errors); self.assertEqual(Path(records[0]["outputs"][0]).suffix,".txt")
    def test_document_cleanup_and_border(self):
        p=self.d/"binary.png"; I.document_cleanup(self.image,p,mode="binary")
        with Image.open(p) as im: self.assertEqual(set(im.getdata()),{0,255})
        out=self.d/"border.jpg"; I.border(self.image,out,padding=10)
        self.assertEqual(self.image_size(out),(620,820))
    def test_pdf_numbering_and_watermark(self):
        out=self.d/"numbered.pdf"; P.page_numbers(self.pdf,out,start=10,pages="2-3")
        with fitz.open(out) as doc:
            self.assertIn("10",doc[1].get_text())
            self.assertIn("11",doc[2].get_text())
        stamp=self.d/"watermark.pdf"; P.watermark(self.pdf,stamp,text="COPY",pages="1")
        with fitz.open(stamp) as doc:
            self.assertIn("COPY",doc[0].get_text()); self.assertNotIn("COPY",doc[1].get_text())
    def test_batch_and_original(self):
        original=self.image.read_bytes()
        records,errors,cancel=execute("photo","resize",[self.image,self.signature],self.d/"out",{"width":120,"_ext":".jpg"})
        self.assertEqual(len(records),2); self.assertFalse(errors); self.assertFalse(cancel); self.assertEqual(self.image.read_bytes(),original)
        result,errors=I.batch_process([self.image],self.d/"out","convert",{},extension=".png"); self.assertTrue(result); self.assertFalse(errors)
    def test_merge_split(self):
        out=self.d/"merge.pdf"; P.merge([self.pdf,self.pdf],out)
        with fitz.open(out) as doc: self.assertEqual(len(doc),6)
        parts=P.split(self.pdf,self.d/"parts",every=2); self.assertEqual(len(parts),2)
        with fitz.open(parts[0]) as doc: self.assertEqual(len(doc),2)
        parts=P.split(self.pdf,self.d/"ranges",pages="3;1-2"); self.assertEqual(len(parts),2)
    def test_extract_reorder_delete_rotate_crop(self):
        out=self.d/"extract.pdf"; P.extract_pages(self.pdf,out,"3,1")
        with fitz.open(out) as doc: self.assertEqual(len(doc),2); self.assertIn("3",doc[0].get_text())
        out=self.d/"reorder.pdf"; P.reorder_pages(self.pdf,out,"3,1,2")
        with fitz.open(out) as doc: self.assertIn("3",doc[0].get_text())
        out=self.d/"delete.pdf"; P.delete_pages(self.pdf,out,"2")
        with fitz.open(out) as doc: self.assertEqual(len(doc),2)
        out=self.d/"rotate.pdf"; P.rotate(self.pdf,out,90,"2")
        with fitz.open(out) as doc: self.assertEqual(doc[1].rotation,90); self.assertEqual(doc[0].rotation,0)
        out=self.d/"crop.pdf"; P.crop(self.pdf,out,5,5,5,5,"1")
        with fitz.open(out) as doc: self.assertLess(doc[0].cropbox.width,doc[0].mediabox.width)
    def test_pdf_conversion(self):
        out=self.d/"images.pdf"; P.images_to_pdf([self.image,self.signature],out)
        with fitz.open(out) as doc: self.assertEqual(len(doc),2)
        imgs=P.pdf_to_images(out,self.d/"renders",72,pages="2",fmt="JPEG"); self.assertEqual(len(imgs),1); self.image_size(imgs[0])
    def test_pdf_compression(self):
        out=self.d/"lossless.pdf"; P.compress(self.pdf,out,"lossless"); self.assertLessEqual(out.stat().st_size,self.pdf.stat().st_size)
        with fitz.open(out) as doc: self.assertIn("Sample",doc[0].get_text())
        out=self.d/"raster.pdf"; P.compress(self.pdf,out,"screen",target_kb=100)
        with fitz.open(out) as doc: self.assertEqual(len(doc),3); self.assertFalse(doc[0].get_text().strip())
        self.assertLessEqual(out.stat().st_size,100*1024)
    def test_password(self):
        locked=self.d/"locked.pdf"; P.protect(self.pdf,locked,"test-csc-123")
        with fitz.open(locked) as doc: self.assertTrue(doc.needs_pass); self.assertTrue(doc.authenticate("test-csc-123"))
        with self.assertRaises(ValueError): P.unlock(locked,self.d/"wrong.pdf","wrong")
        unlocked=self.d/"unlocked.pdf"; P.unlock(locked,unlocked,"test-csc-123")
        with fitz.open(unlocked) as doc: self.assertFalse(doc.needs_pass); self.assertEqual(len(doc),3)
    def test_helpers(self):
        self.assertEqual(parse_pages("3,1-2",3),[2,0,1])
        for spec in ("0","4","1,1","A"):
            with self.assertRaises(ValueError): parse_pages(spec,3)
        self.assertEqual(safe_filename("CON"),"_CON")
        self.assertNotEqual(unique_path(self.d,self.image.name),self.image)
    def test_cancellation(self):
        rec,err,stopped=execute("photo","convert",[self.image],self.d/"cancel",{"_ext":".jpg"},cancelled=lambda:True)
        self.assertTrue(stopped); self.assertFalse(rec); self.assertFalse(err)
    @unittest.skipUnless(shutil.which("tesseract"),"Optional Tesseract not installed")
    def test_ocr(self):
        try:
            import pytesseract
            if "eng" not in pytesseract.get_languages(config=""): self.skipTest("English model unavailable")
        except Exception: self.skipTest("Tesseract unavailable")
        im=Image.new("RGB",(800,250),"white"); draw=ImageDraw.Draw(im)
        try: font=ImageFont.truetype("DejaVuSans.ttf",45)
        except OSError: self.skipTest("Test font unavailable")
        draw.text((20,60),"CSC TOOLKIT",fill="black",font=font)
        path=self.d/"ocr.png"; im.save(path)
        out=self.d/"ocr.txt"; recognize(path,out)
        self.assertIn("CSC",out.read_text().upper())
