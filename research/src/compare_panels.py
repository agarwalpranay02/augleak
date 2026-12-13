"""Reconcile the 72 public mean accuracies against the charts and research aggregates."""
import csv
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
web = root.parent / 'apps/web'
summary = json.loads((root/'results/eurosat/external_summary.json').read_bytes())
with (web/'public/benchmark-results.csv').open(newline='') as stream:
    rows = list(csv.DictReader(stream))
assert len(rows) == 72
values = {(r['dataset'], r['encoder'], int(r['neighbours']), int(r['exposure_percent'])):
          float(r['mean_accuracy_percent']) for r in rows}
for ds, filename in [('CIFAR-10','replication'), ('EuroSAT','external')]:
    chart = json.loads((web/'src/data'/f'{filename}.json').read_bytes())
    for k, label in [(1,'one'), (5,'five')]:
        for i, (model, tag) in enumerate([('SSCD','sscd'), ('DINOv2','dinov2_s14'), ('CLIP','clip_b32')]):
            if ds == 'CIFAR-10':
                panels = json.loads((root/'results'/f'replication_{tag}.json').read_bytes())['panels']
                assert len(panels) == 10
            for index, p in enumerate(range(0,101,20)):
                if ds == 'CIFAR-10':
                    expected = sum(a[f'k{k}_{p}'] for a in panels)/30
                else:
                    expected = summary[f'k{k}'][str(p)]['accuracy'][i]
                assert abs(values[ds,model,k,p] - expected) < 1e-6
                assert abs(chart[label][model][index] - expected) < 1e-6
        print(ds, k, 'neighbours. SSCD minus DINOv2, percentage points',
              [round(values[ds,'SSCD',k,p]-values[ds,'DINOv2',k,p],2) for p in (0,100)])
print('All 72 aggregate values agree.')

