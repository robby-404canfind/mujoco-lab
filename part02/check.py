"""Part 2 각 장의 시작 파일, 독립 완성본, 오류 예제를 확인합니다."""

import argparse
from pathlib import Path

import mujoco as mj

from exercises import LESSONS, ExerciseError
from views import Pictures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lesson", choices=LESSONS)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--solution", action="store_true", help="제공된 완성본 실행")
    group.add_argument("--fault", action="store_true", help="오류 예제 실행")
    parser.add_argument("--no-images", action="store_true", help="그림 없이 수치만 검사")
    parser.add_argument("--out", type=Path, default=Path("/runs/part02"),
                        help="결과 폴더. 기본값은 /runs/part02")
    args = parser.parse_args()

    folder = Path(__file__).resolve().parent / args.lesson
    selected = "first" if args.lesson == "urdf" else "arm"
    if args.solution:
        selected = "solution"
    if args.fault:
        selected = "fault"
        if not (folder / "fault.xml").exists():
            parser.error("--fault는 gripper, cad, contact에서만 사용합니다.")

    source = folder / (selected + ".xml")
    args.out.mkdir(parents=True, exist_ok=True)
    mode = "-fault" if args.fault else ""
    try:
        model = mj.MjModel.from_xml_path(str(source))
        with Pictures(model, args.out, args.lesson + mode, not args.no_images) as images:
            LESSONS[args.lesson](model, source, images)
        if args.fault:
            raise ExerciseError("오류 예제에서 예상한 문제가 나타나지 않았습니다.")
    except ExerciseError as error:
        if args.fault and error.expected:
            print("오류 재현:", error)
            return
        raise SystemExit(f"확인 필요 ({args.lesson}/{source.name}): {error}") from None
    except (NotImplementedError, SyntaxError, KeyError, ValueError, TypeError) as error:
        raise SystemExit(f"수정할 파일과 이름을 확인하세요. {error}") from None
    print("PASS", args.lesson)


if __name__ == "__main__":
    main()
