from pathlib import Path
import bpy,sys,json,importlib.util
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
import skeleton as current
# Optional old.py is skeleton.py at 544b90b743460329dd74435dab75d4551f5f10c3
report={}
for name in ['old','skeleton']:
    if not (root/(name+'.py')).exists():continue
    mod=__import__(name)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    r=mod.armature('Compare',mod.structure(.96),.0097)
    mod.animate(r,0,.0097)
    points=[]
    for f in range(1,194):
        bpy.context.scene.frame_set(f)
        points.append([r.pose.bones[k].head.copy() for k in ['Foot.L','Foot.R','Hand.R','Head']])
    def metrics(step):
        sample=points[::step]
        def mm(v):return round(1000*v,2)
        return dict(peak_ankle_step_mm=mm(max((a[i]-b[i]).length for a,b in zip(sample,sample[1:]) for i in [0,1])),
            peak_ankle_second_difference_mm=mm(max((a[i]-2*b[i]+c[i]).length for a,b,c in zip(sample,sample[1:],sample[2:]) for i in [0,1])),
            peak_hand_step_mm=mm(max((a[2]-b[2]).length for a,b in zip(sample,sample[1:]))))
    report[name]={'24fps':metrics(1),'8fps':metrics(3),'end_gap_mm':round(max((a-b).length*1000 for a,b in zip(points[0],points[-1])),4)}
print(report)
(root/'motion-check.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
