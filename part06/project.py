"""Package the two measured runs and replay the same physical conditions."""
from pathlib import Path
import imageio_ffmpeg
import subprocess as sp
import csv
import climb



def export(root,read,novideo):
    folder=root/"report"
    folder.mkdir(exist_ok=True,parents=True)
    runs=[read("stairs",name) for name in ("base","off")]
    table=[]
    for idx,run in enumerate(runs):
        first=run["measure"]
        expected=idx==0
        assert (first["height_m"],first["ankle_feedback"],first["offset_m"])==(.12,expected,0)
        again,rows,_=climb.simulate(root.parents[1]/"g1lab" if novideo else root.parent/"g1lab",.12,0,expected)
        if first!=again:
            raise RuntimeError("Repeat run differs. Recreate both stair trials on the same machine.")
        if not novideo:
            out=folder/(run["key"]+".mp4")
            sp.run([imageio_ffmpeg.get_ffmpeg_exe(),"-loglevel","error","-y","-framerate","25/2",
                "-i",str(root/"stairs"/(run["key"]+"-%d.jpg")),"-frames:v",str(len(run["frames"])),
                "-c:v","libx264","-threads","2","-crf","17","-pix_fmt","yuv420p","-movflags","+faststart",str(out)],check=True)
        first_hit=next(iter(first["bad_contacts"].items()),("none",""))
        table.append([run["key"],.12,0,expected,*first_hit,first['pelvis_rise_m'],first["passed"],again["passed"]])
        print(run['key'],"repeat matches | pass",again["passed"],*first_hit)
    with (folder/"comparison.csv").open("w",newline="") as stream:
        w=csv.writer(stream)
        w.writerow(["run","height_m","offset_mm","feedback","first_contact","time_s","rise_m","pass","repeat_pass"])
        w.writerows(table)
    return "report",runs
