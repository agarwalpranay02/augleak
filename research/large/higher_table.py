from pathlib import Path
import csv,sys
def generate(src,d):
    with Path(src).open(newline='') as f: s=list(csv.DictReader(f))
    assert len(s)==4
    def r(x):return f'{float(x):.2f}'
    lines=[r'\begin{tabular}{@{}llrrrrrrr@{}}',r'\toprule',r'Data & Model & Clean & Exposed & Lift & Cost & 95\% interval & Sw. & Tie \\',r'\midrule']
    for row in s:
        label='Flowers' if row['dataset']=='flowers' else 'SVHN'
        model='Pretrained' if row['model']=='pretrained' else 'Compact'
        cells=[label,model]+['$'+r(row[k])+'$' for k in ['clean','exposed','lift','cost']]+['[$'+r(row['lower'])+'$, $'+r(row['upper'])+'$]',row['switches'],row['ties']]
        lines.append(' & '.join(cells)+r' \\')
    lines.extend([r'\bottomrule',r'\end{tabular}'])
    (Path(d)/'higher_capacity.tex').write_text('\n'.join(lines)+'\n','utf8')
if __name__=='__main__':generate(*sys.argv[1:])
