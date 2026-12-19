# Third-party components

The original repository MIT license is retained. Imported FormReady application source uses GNU AGPL-3.0-or-later (LICENSE-AGPL). The bundled executable, if built, includes third-party packages that retain their own licenses. This project is not an official Government of India or CSC product. The original app icon is included in assets.

| Component | Requested version | Upstream license / terms |
|---|---:|---|
| PyQt5 | 5.15.10 | GPL-3.0 / commercial dual licensing |
| Qt 5 | dependency | LGPL/GPL/commercial, depending on module |
| Pillow | 10.2.0 | HPND-style license |
| PyMuPDF + PyMuPDFb | 1.24.0 | AGPL-3.0 / commercial dual licensing |
| pypdf | 4.0.1 | BSD-3-Clause |
| pytesseract | 0.3.10 | Apache-2.0 |
| cryptography | 42.0.8 | Apache-2.0 OR BSD-3-Clause |
| PyInstaller | 6.6.0 | GPL-2.0-or-later with bootloader exception |
| Tesseract (optional, installed separately) | external | Apache-2.0 |
| Inno Setup (optional, build-time only) | 6.3+ | See upstream license |

The source archive includes application source, tests, scripts, and project license, not the third-party binaries. Before distributing a built executable/installer, inspect the exact installed dependency licenses (including dependencies of dependencies), include required notices and provide complete corresponding source as required. The build script collects package license files in `dist/licenses`; include that folder with distributed copies. The app and its source must be distributed in accordance with applicable open-source license obligations. Seek qualified advice if distributing closed-source or for a commercial deployment.
