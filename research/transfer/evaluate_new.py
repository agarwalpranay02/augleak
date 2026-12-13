"""Run fresh-only analysis without overwriting the saved predictions."""
import tempfile,shutil
from pathlib import Path
from analyze_transfer import analyze
from check_transfer import run
base=Path(__file__).resolve().parent
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        for name in ['results','patch']:
            shutil.copytree(base/('new_'+name),root/name)
        for name in ['PLAN.md','TRAIN_PLAN.md','transfer.py','train_patch.py']:
            shutil.copyfile(base/name,root/name)
        analyze(root,base/'new_summary',['fashion','digit','svhn','path','flowers'])
        run(base/'new_summary')
