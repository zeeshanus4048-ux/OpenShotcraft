"""Command line entry point; no third-party Python dependencies."""
import argparse
import json
import sys
from pathlib import Path
from .core import load_plan,samples,PlanError
from .qc import inspect_media

def main(argv=None):
    parser=argparse.ArgumentParser(prog="openshotcraft",description=__doc__)
    sub=parser.add_subparsers(dest="command",required=True)
    p=sub.add_parser("validate",help="validate plan and report exact ranges")
    p.add_argument("plan")
    p=sub.add_parser("compile",help="write normalized plan and frame-sampled camera JSON")
    p.add_argument("plan");p.add_argument("output")
    p=sub.add_parser("qc",help="inspect a local video using ffprobe")
    p.add_argument("media");p.add_argument("--plan")
    args=parser.parse_args(argv)
    try:
        if args.command=="validate":
            plan=load_plan(args.plan)
            print(json.dumps({**plan,"duration_seconds":plan["total_frames"]/plan["fps"]},indent=2))
        elif args.command=="compile":
            plan=load_plan(args.plan)
            dest=Path(args.output)
            # Avoid overwriting the plan or a previous deliverable.
            with dest.open("x",encoding="utf-8") as f:
                json.dump({"plan":plan,"samples":list(samples(plan))},f,indent=2)
                f.write("\n")
            print(f"Wrote {plan['total_frames']} frame samples to {dest}")
        elif args.command=="qc":
            report=inspect_media(args.media,load_plan(args.plan) if args.plan else None)
            print(json.dumps(report,indent=2))
            return 1 if report["errors"] else 0
    except (ValueError,OSError,RuntimeError) as e:
        print(f"openshotcraft: {e}",file=sys.stderr);return 2
    except Exception as e:
        import subprocess
        if isinstance(e,subprocess.SubprocessError):
            print(f"openshotcraft: media probe failed: {e}",file=sys.stderr);return 2
        raise
    return 0

if __name__=="__main__":
    raise SystemExit(main())
