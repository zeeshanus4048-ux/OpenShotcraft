"""Validate shot plans and compile deterministic frame samples."""
from __future__ import annotations
import json
import math
from pathlib import Path

class PlanError(ValueError):
    """An invalid shot plan, with a human-readable field location."""

def integer(value, label, lo=1, hi=100000):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise PlanError(f"{label}: expected integer in [{lo}, {hi}]")
    return value

def number(value, label, lo=-1e6, hi=1e6):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not lo <= value <= hi:
        raise PlanError(f"{label}: expected finite number in [{lo}, {hi}]")
    return float(value)

def vector(value, label):
    if not isinstance(value, list) or len(value) != 3:
        raise PlanError(f"{label}: expected three coordinates")
    return tuple(number(v, f"{label}[{i}]") for i, v in enumerate(value))

def pose(value, label):
    if not isinstance(value, dict):
        raise PlanError(f"{label}: expected object")
    p = vector(value.get("position"), label+".position")
    t = vector(value.get("target"), label+".target")
    if math.dist(p,t) < 1e-5:
        raise PlanError(f"{label}: camera cannot coincide with target")
    return {"position": p, "target": t, "lens_mm": number(value.get("lens_mm"), label+".lens_mm", 8, 300)}

def ease(t, kind):
    if kind == "linear": return t
    if kind == "smoothstep": return t*t*(3-2*t)
    if kind == "smootherstep": return t*t*t*(t*(t*6-15)+10)
    raise PlanError(f"unknown easing: {kind}")

def load_plan(path):
    with Path(path).open(encoding="utf-8") as f:
        return validate(json.load(f))

def validate(data):
    if not isinstance(data,dict) or data.get("version") != 1:
        raise PlanError("version: expected 1")
    fps = integer(data.get("fps"),"fps",1,120)
    res = data.get("resolution")
    if not isinstance(res,list) or len(res)!=2:
        raise PlanError("resolution: expected [width,height]")
    width,height = [integer(v,"resolution",16,8192) for v in res]
    shots = data.get("shots")
    if not isinstance(shots,list) or not shots:
        raise PlanError("shots: expected nonempty list")
    ids=set()
    out=[]
    cursor=0
    for i, shot in enumerate(shots):
        label=f"shots[{i}]"
        if not isinstance(shot,dict):
            raise PlanError(label+": expected object")
        sid=shot.get("id")
        if not isinstance(sid,str) or not sid.strip() or sid in ids or len(sid)>80:
            raise PlanError(label+".id: expected unique nonempty name (max 80 characters)")
        ids.add(sid)
        frames=integer(shot.get("frames"),label+".frames",2,100000)
        if cursor+frames>100000:
            raise PlanError("total timeline exceeds 100000 frames")
        subject=shot.get("subject")
        purpose=shot.get("purpose")
        if not all(isinstance(v,str) and v.strip() for v in (subject,purpose)):
            raise PlanError(label+": subject and purpose are required")
        a=pose(shot.get("start"),label+".start")
        b=pose(shot.get("end"),label+".end")
        kind=shot.get("ease","smootherstep")
        ease(0,kind)
        # A look-at target may cross the camera between endpoints. Check the
        # closest point along the relative position segment, not just endpoints.
        d0=tuple(t-p for t,p in zip(a["target"],a["position"]))
        d1=tuple(t-p for t,p in zip(b["target"],b["position"]))
        delta=tuple(y-x for x,y in zip(d0,d1))
        denom=sum(x*x for x in delta)
        u=max(0,min(1,-sum(x*y for x,y in zip(d0,delta))/denom)) if denom else 0
        if math.sqrt(sum((x+u*y)**2 for x,y in zip(d0,delta)))<1e-5:
            raise PlanError(label+": camera crosses its look-at target")
        out.append(dict(id=sid,frames=frames,first_frame=cursor+1,last_frame=cursor+frames,
                        start=a,end=b,ease=kind,subject=subject,purpose=purpose))
        cursor+=frames
    return dict(version=1,fps=fps,resolution=[width,height],total_frames=cursor,shots=out)

def samples(plan):
    """Generate one record for each Blender frame (1-based). No hold duplicated at cuts."""
    for s in plan["shots"]:
        a,b=s["start"],s["end"]
        for j in range(s["frames"]):
            u=ease(j/(s["frames"]-1),s["ease"])
            p=[x+(y-x)*u for x,y in zip(a["position"],b["position"])]
            t=[x+(y-x)*u for x,y in zip(a["target"],b["target"])]
            yield dict(frame=s["first_frame"]+j,shot=s["id"],position=p,target=t,
                       lens_mm=a["lens_mm"]+(b["lens_mm"]-a["lens_mm"])*u)
