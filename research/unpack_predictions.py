"""Restore per-fit numerical records only. Refuse to replace different bytes."""
from pathlib import Path
from zipfile import ZipFile
import re
def unpack():
    for folder in ['wildlife','balanced']:
        base=Path(__file__).resolve().parent/folder
        with ZipFile(base/'predictions.zip') as z:
            for k in z.namelist():
                if not re.fullmatch(r'(fits|repeat)/(fit[0-9]{3}[.]npz|lock[.]json)',k):raise ValueError(k)
                out=base/k
                out.parent.mkdir(exist_ok=True)
                b=z.read(k)
                if out.exists():
                    if out.read_bytes()!=b:raise ValueError(k)
                else:
                    with out.open('xb') as f:f.write(b)
if __name__=='__main__':unpack()
