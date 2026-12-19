# SPDX-License-Identifier: AGPL-3.0-or-later
"""Collect installed package license/notice files for the distribution folder."""
from importlib.metadata import distributions
from pathlib import Path
import shutil

def main():
    """Copy available distribution license files, preserving package identifiers."""
    base=Path("dist/licenses"); base.mkdir(parents=True,exist_ok=True)
    for dist in distributions():
        name=dist.metadata.get("Name","unknown")
        version=dist.version
        for item in dist.files or ():
            lower=Path(str(item)).name.lower()
            if not (lower.startswith(("license","copying","notice","authors")) or "/licenses/" in str(item).lower()): continue
            source=Path(dist.locate_file(item))
            if not source.is_file(): continue
            dest=base/f"{name}-{version}"/Path(str(item)).name
            dest.parent.mkdir(parents=True,exist_ok=True)
            if not dest.exists(): shutil.copyfile(source,dest)
    print("Collected installed dependency notices in dist/licenses.")

if __name__=="__main__": main()
