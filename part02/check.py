"""Check the student files, reference solutions and fault examples."""

import argparse
from pathlib import Path

import mujoco as mj

from exercises import LESSONS, ExerciseError
from views import Pictures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lesson", choices=LESSONS)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--solution", action="store_true", help="Run the reference solution")
    group.add_argument("--fault", action="store_true", help="Run the fault example")
    parser.add_argument("--no-images", action="store_true", help="Check numbers only")
    parser.add_argument("--out", type=Path, default=Path("/runs/part02"),
                        help="Output directory (default /runs/part02)")
    args = parser.parse_args()

    folder = Path(__file__).resolve().parent / args.lesson
    selected = "first" if args.lesson == "urdf" else "arm"
    if args.solution:
        selected = "solution"
    if args.fault:
        selected = "fault"
        if not (folder / "fault.xml").exists():
            parser.error("Use --fault with gripper, cad or contact.")

    source = folder / (selected + ".xml")
    args.out.mkdir(parents=True, exist_ok=True)
    mode = "-fault" if args.fault else ""
    try:
        model = mj.MjModel.from_xml_path(str(source))
        with Pictures(model, args.out, args.lesson + mode, not args.no_images) as images:
            LESSONS[args.lesson](model, source, images)
        if args.fault:
            raise ExerciseError("The expected fault was missing.")
    except ExerciseError as error:
        if args.fault and error.expected:
            print("Fault reproduced:", error)
            return
        raise SystemExit(f"Check {args.lesson}/{source.name} — {error}") from None
    except (NotImplementedError, SyntaxError, KeyError, ValueError, TypeError) as error:
        raise SystemExit(f"Check your file and object names. {error}") from None
    print("PASS", args.lesson)


if __name__ == "__main__":
    main()
