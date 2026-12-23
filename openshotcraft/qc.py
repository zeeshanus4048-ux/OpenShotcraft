"""Local, read-only media preflight. Report technical observations, not artistic quality."""
import json
from pathlib import Path
from fractions import Fraction
import shutil
import subprocess

def inspect_media(filename, plan=None):
    path=Path(filename).resolve()
    if not path.is_file():
        raise ValueError("media must be an existing local file")
    ffprobe=shutil.which("ffprobe")
    if not ffprobe:
        raise ValueError("ffprobe not found; install FFmpeg or place it on PATH")
    cmd=[ffprobe,"-v","error","-show_streams","-show_format","-count_frames",
         "-of","json","-i",str(path)]
    r=subprocess.run(cmd,capture_output=True,text=True,timeout=600,check=True)
    data=json.loads(r.stdout)
    video=next((s for s in data.get("streams",[]) if s.get("codec_type")=="video"
                and not s.get("disposition",{}).get("attached_pic")),None)
    audio=[s for s in data.get("streams",[]) if s.get("codec_type")=="audio"]
    if video is None:
        raise ValueError("no video stream")
    raw=video.get("nb_read_frames","")
    frames=int(raw) if str(raw).isdigit() else None
    def ratio(x):
        try: return float(Fraction(x))
        except (ValueError,ZeroDivisionError,TypeError): return None
    def seconds(x):
        try: return float(x)
        except (ValueError,TypeError): return None
    result=dict(width=video.get("width"),height=video.get("height"),
                average_fps=ratio(video.get("avg_frame_rate")),
                decoded_frames=frames,video_duration_seconds=seconds(video.get("duration")),
                container_duration_seconds=seconds(data.get("format",{}).get("duration")),
                video_codec=video.get("codec_name"),audio_streams=len(audio),
                warnings=[],errors=[])
    if not audio: result["warnings"].append("No audio stream (acceptable for silent tests).")
    if r.stderr.strip(): result["errors"].append("Decoder reported errors: "+r.stderr.strip()[:1000])
    if frames is None: result["warnings"].append("Decoded frame count unavailable.")
    if plan:
        if [result["width"],result["height"]]!=plan["resolution"]:
            result["errors"].append("Resolution differs from plan.")
        if result["average_fps"] is None or abs(result["average_fps"]-plan["fps"])>0.01:
            result["errors"].append("Average frame rate differs from plan.")
        if frames is not None and frames!=plan["total_frames"]:
            result["errors"].append("Decoded frame count differs from plan.")
    result["limitations"]="Average FPS does not establish constant frame timing. No visual, audio, or creative sign-off."
    return result
