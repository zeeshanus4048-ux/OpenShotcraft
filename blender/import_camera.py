"""Run inside Blender. Import compiled JSON as shot cameras and cut markers.

Example: blender -b input.blend -P blender/import_camera.py -- compiled.json output.blend
The script does not render, modify assets, or overwrite existing output files.
"""
import bpy
from mathutils import Vector
import sys
import json
from pathlib import Path

def main():
    args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    if len(args)!=2:
        raise ValueError("Expected compiled.json and output.blend after --")
    source,dest=map(Path,args)
    if dest.exists() or dest.suffix.lower()!=".blend":
        raise ValueError("Output must be a new .blend file")
    data=json.loads(source.read_text(encoding="utf-8"))
    plan=data["plan"]
    scene=bpy.context.scene
    scene.render.fps=plan["fps"]
    scene.render.fps_base=1
    scene.render.resolution_x,scene.render.resolution_y=plan["resolution"]
    scene.render.resolution_percentage=100
    scene.frame_start=1
    scene.frame_end=plan["total_frames"]
    # Preserve existing markers except this script's own clearly named cuts.
    # Existing camera-bound markers could override the cut plan; fail safely.
    if any(m.camera is not None for m in scene.timeline_markers):
        raise ValueError("Scene already has camera-bound markers; use a clean copy.")
    collection=bpy.data.collections.new("OpenShotcraft Cameras")
    scene.collection.children.link(collection)
    cameras={}
    prev={}
    for shot in plan["shots"]:
        obj=bpy.data.objects.new("OSC_"+shot["id"],bpy.data.cameras.new("OSC_"+shot["id"]))
        collection.objects.link(obj)
        obj.rotation_mode="QUATERNION"
        obj.data.sensor_width=36.0
        obj.data.sensor_fit="HORIZONTAL"
        marker=scene.timeline_markers.new("OSC: "+shot["id"],frame=shot["first_frame"])
        marker.camera=obj
        cameras[shot["id"]]=obj
    for record in data["samples"]:
        sid=record["shot"]
        obj=cameras[sid]
        obj.location=record["position"]
        q=(Vector(record["target"])-obj.location).to_track_quat("-Z","Y")
        if sid in prev and q.dot(prev[sid])<0:
            q.negate()
        prev[sid]=q.copy()
        obj.rotation_quaternion=q
        obj.data.lens=record["lens_mm"]
        obj.keyframe_insert(data_path="location",frame=record["frame"])
        obj.keyframe_insert(data_path="rotation_quaternion",frame=record["frame"])
        obj.data.keyframe_insert(data_path="lens",frame=record["frame"])
    scene.camera=cameras[plan["shots"][0]["id"]]
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(dest.resolve()))
    print(f"OpenShotcraft: {len(cameras)} cameras, {plan['total_frames']} frames")

if __name__=="__main__":
    main()
