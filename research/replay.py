"""Run in an extracted copy with assertions enabled. All commands are offline."""
import os,sys,subprocess
from pathlib import Path
home=Path(__file__).resolve().parent
if not __debug__:raise RuntimeError('Turn off Python optimisation to enable assertions.')
os.chdir(home)
os.environ['MPLCONFIGDIR']=str(home/'output'/'mpl-cache')
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
def run(arg,cwd=home):
 print('Running',arg,flush=True)
 subprocess.run([sys.executable,*arg.split()],cwd=cwd,check=True)
if __name__=='__main__':
 mode=sys.argv[1:] or ['quick']
 if mode not in (['quick'],['full'],['audit'],['render']):raise SystemExit('Use quick, full, audit or render')
 if mode!=['render']:
    run('verify.py')
    run('unpack_predictions.py')
 if mode in (['full'],['audit']):
    for cmd in ['study/score_objects.py','control/score_control.py','quota/check.py','quota/replay.py','quota/policy.py','risk/risk.py']:
        run(cmd)
 if mode==['full']:
    for cmd in ['analyze_transfer.py fashion digit svhn path flowers cifar euro --out rebuilt','check_transfer.py rebuilt','certificate.py','stress.py']:run(cmd,home/'transfer')
    for cmd in ['src/analyze_crossover.py --predictions results/crossover --save reconstructed',
                'src/diagnostics.py reconstructed/counts.csv','finalstudy/analyse.py','repeat/score.py','large/score.py --extract','large/independent.py',
                'sensitivity/recheck.py . sensitivity','sensitivity/enumerate_flips.py . sensitivity','sensitivity/bounded.py . sensitivity',
                'sensitivity/regret.py . sensitivity','sensitivity/radius.py . sensitivity finalstudy',
                'tracks/score.py','tracks/verify.py','tracks/checkpicks.py','tracks/classes.py','tracks/stability.py','tracks/dose.py',
                'tracks/groupaudit.py','refit/score.py','refit/check.py','refit/redraw.py',
                'review/guarantees.py','review/bench.py','review/secondary.py','review/scale.py']:
        run(cmd)
 if mode!=['render']:
    for cmd in ['evaluate.py choose','evaluate.py score','crosscheck.py','signversion.py score','eventaudit.py','corroborate.py']:run('wildlife/'+cmd)
    if mode in (['audit'],['full']):run('wildlife/audit_extended.py')
 if mode!=['render']:
    run('balanced/score_sites.py')
    run('balanced/verify_sites.py')
    run('balanced/cluster.py')
    run('balanced/family.py')
    run('balanced/noisy.py')
 run('render.py')
 run('wildlife/compare.py output/tables')
 run('wildlife/workload.py output')
 if mode!=['render']:run('wildlife/edge.py')
