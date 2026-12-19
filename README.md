# FormReady

**Version 1.1.0 — Windows 10 / 11, 64-bit**

A private, offline photo and PDF utility for Common Service Centre work in India, built in Python with PyQt5. This is an independent utility, not an official Government of India or CSC product. No login, ads, watermark by default, paid APIs, telemetry, or runtime network requests are built into the application. You choose the input and output paths; originals are never intentionally overwritten.

## Features

### Photo: 18 tools

- Compress a photo below a maximum KB limit with automatic quality selection and optional resizing.
- Resize by width, height or percentage, with aspect ratio locking.
- Manual pixel-coordinate crop.
- Convert JPG, PNG, WebP, BMP and TIFF.
- Change DPI metadata (72, 150 or 300).
- Text watermark: text, position, font size, opacity.
- Passport crop (35 × 45 mm or 2 × 2 in), with horizontal/vertical crop focus.
- A4 passport print sheet, configurable copies and spacing.
- Rotate clockwise and flip.
- Signature background cleanup, tight crop and PNG transparency.
- Brightness, contrast, sharpness and grayscale.
- Existing-card CR80 (85.6 × 53.98 mm) A4 print layout. It does not generate identity documents.
- Form photo/signature: exact custom pixel dimensions, JPEG minimum/maximum KB and crop/padding; example photo/signature profiles are not official portal presets.
- Technical form-image validator with a local PASS/FAIL report, document cleanup (grayscale/threshold), and canvas border.
- Batch rename by sequential copying (source files are retained).
- All applicable actions accept multiple files, including conversion, resize and compression.

### PDF: 14 tools

Merge, split (parts or ranges), lossless optimization, raster compression presets (screen / ebook / printer) with optional size ceiling, image-to-PDF, PDF-to-image, rotation, extraction, reordering, AES-256 password protection, password removal using a valid password, deletion, visible PDF cropping, page numbering and ASCII PDF watermark.

Lossless optimization preserves PDF content and will not write a larger file than the source. Raster mode makes image-only pages. It is intentionally marked as lossy: links, selectable text, forms, signatures and other interactive data are not preserved. Combining or editing PDFs may also remove outlines, signatures or interactive fields. CropBox changes only the visible viewport; **PDF crop is not redaction**.

### OCR and general

- Offline text extraction from PDF text layers, or local Tesseract OCR for scanned PDFs and image files.
- English, Hindi and Odia UI labels, operation names and core tool guidance. Low-level diagnostics and some technical dialogs/help remain English.
- Light and dark themes, drag-and-drop file list, ordering controls, native file pickers.
- Background processing, batch progress and cooperative cancellation between source files.
- Bounded thumbnail preview, fit-to-page print preview, before/after batch sizes, and selectable output results.
- Optional persistent recent-result paths (off by default); session-only history otherwise. Clearing history removes entries, not output files.
- Output names are automatically made unique.

## Prerequisites

- Windows 10 or 11 (64-bit). The project does not target Windows 7.
- Python 3.10 **64-bit** for the Windows build, with the Python launcher or python.exe on PATH.
- Install/update antivirus and OS security patches before processing customer data.
- Internet access is required only for first-time dependency installation and build tooling.
- Source development can use later compatible Python versions. Tests were run in Linux with Python 3.12 and the versions pinned in requirements.txt, not on a real Windows machine.

The requested dependency versions are intentionally preserved. They are an older baseline, not a current security audit. Before production deployment for customer documents, review dependency security updates and retest with maintained versions.

## 1. Development setup

Extract this archive to a regular folder, then open Command Prompt in `FormReady`.

```bat
py -3.10 -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python main.py
```

Alternatively, double-click `run.bat` with Python 3.10 installed. It creates the local environment on first run. No admin permission should be necessary for normal development or app execution.

## 2. Typical workflow

1. Select **Photo tools**, **PDF tools**, or **OCR**.
2. Select an operation and add files (or drag files onto the input list). Use arrows or internal dragging to change their order for merges and PDF generation.
3. Set parameters, choose an output folder, then press **Run batch**.
4. Review per-file errors and actual before/after sizes. Select an output to preview it or open it in its registered Windows application.
5. The app adds a suffix instead of replacing an existing file. For exact print sizes, use an external print application and select **Actual size / 100%**, not fit-to-page. In-app preview scales to the printable area for convenience.

Sizes use 1 KB = 1024 bytes. A requested size is an **upper bound**, not an exact number of bytes. If a limit cannot be reached, the operation reports failure rather than silently saving an oversized file.
 
For form photos, use the official portal's exact pixel dimensions, required format and limit. The default 200×230 values are generic examples, not an official exam-specific rule. Passport crops are adjustable center crops; there is no face detection or biometric approval guarantee. The card print sheet simply lays out existing scans without changing text or official identity data. A4 sheets at 300 DPI are 2480×3508 pixels.

## 3. Test the project

```bat
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Tests generate temporary sample images and PDFs. Optional OCR tests skip if local Tesseract, an English model or the test font is unavailable. No test contains real customer information. The included UI tests use Qt's offscreen platform; they do not test a real printer.

## 4. Build the portable Windows EXE

On a Windows x64 machine, double-click `build.bat`, or run:

```bat
build.bat
```

The script checks Python 3.10 and x64, creates a virtual environment, installs the exact runtime and PyInstaller dependencies, runs unit tests, then builds the single-file windowed executable:

```
dist\FormReady.exe
dist\licenses\
```

It prints the file size and **Build complete** only after packaging succeeds. PyInstaller embeds the interpreter and native Qt, PDF, image and crypto libraries. The executable is intended to run on a Windows PC without a separate Python installation. Tesseract remains optional and external, installed locally if OCR is needed. The EXE is unsigned by default; Windows SmartScreen or antivirus may prompt or quarantine it. Do not bypass security warnings blindly. Verify the source, build and hash before distribution.

## 5. Optional offline installer

Install Inno Setup 6.3+ on the build PC. After building the EXE, open `installer.iss` in Inno Setup and choose **Compile**. It produces:

```
installer\FormReady_Setup_x64.exe
```

Installation is per-user in LocalAppData, with uninstall support and an optional desktop shortcut. It does not require an internet connection or administrator privileges during ordinary installation. Keep the corresponding source and license notices with distributions, and review THIRD_PARTY_NOTICES.md.

## 6. Optional OCR

Install Tesseract on the target computer separately. The app searches PATH and the usual `C:\Program Files\Tesseract-OCR\tesseract.exe` location; you may enter an alternate executable path in the OCR page.

For English use `eng.traineddata`, for Hindi `hin.traineddata`, for Odia `ori.traineddata`. Install the matching language packs locally. OCR runs entirely on device. It may be inaccurate on poor scans, handwriting and mixed scripts. Inspect and correct extracted text. PDFs with existing text layers are extracted directly instead of being rescanned. Tesseract and traineddata are not included in the source archive or installer.

## 7. Resource and safety limits

- Only one module runs a processing job at any given time; operations are sequential.
- Files exceeding 20 megapixels and PDF rendering requests exceeding that pixel budget are rejected. PDFs above 2,000 pages are rejected; use smaller source files.
- PyQt5, Qt, PyMuPDF and encryption libraries can make the onefile executable exceed 50 MB. Onefile startup includes unpacking DLLs and varies with disk and antivirus speed.
- 250 MB RAM, 3-second startup and 50 MB single-file output are **targets**, not verified Windows guarantees. Large documents, A4 images, previews, OCR and PDF editing may exceed the RAM target.
- Lossless optimization is not guaranteed to reduce already optimized documents.
- Some PDF operations can preserve visible content without preserving every form, signature, outline or annotation. Always validate results before submitting documents.
- The app never automatically deletes originals. Output produced before cancellation is retained. A failed multi-page operation can leave already completed page outputs.
- The app is not a genuine secure-erasure or redaction tool. Store sensitive originals and outputs using appropriate access controls.

## 8. Windows acceptance checklist

Run on the intended 4 GB RAM, dual-core Windows x64 PC:

- [ ] Build from a clean Python 3.10 x64 environment; confirm tests succeed.
- [ ] Test the EXE without Python installed on the target machine.
- [ ] Measure EXE file size. If greater than 50 MB, review dependencies; don't remove mandatory components blindly.
- [ ] Measure cold start with Task Manager/stopwatch and peak working set during realistic batch operations.
- [ ] Check UI at 1100×700 and 1366×768 with 100%, 125% and 150% display scaling.
- [ ] Test Hindi/Odia fonts, light/dark palettes, drag-and-drop and output paths with Unicode characters.
- [ ] Confirm image size ceilings with representative documents and exact pixel/form requirements.
- [ ] Check PDF page order, encrypted files, lossless/raster behavior, and correctness of OCR.
- [ ] Print an A4 passport sheet at actual size; measure the photos with a ruler.
- [ ] Test installer, standard-user launch, uninstall and offline operation.
- [ ] Validate customer privacy, license and dependency security requirements before distributing.

## 9. Troubleshooting

| Issue | Action |
|---|---|
| Python launcher missing | Install Python 3.10 x64 for the current user. Use python.exe on PATH if needed. |
| Qt DLL or platform plugin missing | Recreate the venv, install requirements, rebuild using build.bat. |
| Target size impossible | Increase KB, use JPG/WebP, or enable resizing. Fixed pixel form mode cannot shrink its dimensions. |
| PDF password error | Use Unlock with the valid password. Keep the original. |
| PDF appears blurry | Select Lossless or a higher quality preset. Raster compression removes text selection. |
| OCR unavailable | Verify Tesseract executable and installed language data. |
| Odia/Hindi characters show boxes | Install Windows language fonts (such as Nirmala UI) and language packs. Text watermark shaping depends on Pillow/font support. |
| Output folder permission error | Choose a folder under your user profile. |
| Image too large | Resize in an appropriate utility first; the app uses a memory safety limit. |
| EXE blocked | Verify hash/source and run through security review. Consider trusted code signing. |
| Printed size incorrect | Set actual size, 100% scaling, and correct paper size in the print application. |

## 10. Screenshots

Windows build and smoke-check results are available in [GitHub Actions](https://github.com/jhaa2k/FormReady/actions). No screenshots contain customer documents.

## Project layout

```
FormReady/
  main.py
  requirements.txt
  requirements-build.txt
  run.bat
  build.bat
  installer.iss
  collect_licenses.py
  README.md
  LICENSE
  THIRD_PARTY_NOTICES.md
  ui/          # main window, pages, catalog, languages, styling
  core/        # photo/PDF/OCR operations, jobs, validators
  assets/      # app icon
  tests/       # automated image, PDF, OCR and Qt tests
  .github/workflows/windows.yml
```

The repository's original MIT license is retained in LICENSE. Imported FormReady application code is licensed GNU AGPL-3.0-or-later (LICENSE-AGPL). The packaged application includes GPL/AGPL dependencies; see THIRD_PARTY_NOTICES.md.

## GitHub Actions
Every push to main, pull request, version tag, or manual run starts the Windows x64 workflow. It runs tests, builds and smoke-checks the portable executable, and creates the per-user installer. From the [Actions page](https://github.com/jhaa2k/FormReady/actions), open the successful run and download the Portable or Installer artifact. Artifacts are unsigned; verify the SHA-256 checksum and test on your intended Windows computer before sharing.
