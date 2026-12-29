# Part 2 · MJCF와 CAD로 SCARA 로봇팔 만들기

## 첫 실행

VS Code에서 `compose.yaml`이 있는 폴더를 엽니다. 터미널에서 한 줄씩 실행하세요.

```bash
docker compose up -d --build
docker compose ps
```

`lab`이 `healthy`가 되면 [두 링크 완성 파일](links/solution.xml)로 먼저 확인합니다.

```bash
docker compose exec lab python part02/check.py links --solution
```

[실습 결과](http://127.0.0.1:8765/part02/)에서 `links-straight.png`와 `links-elbow.png`를 비교하세요. 팔꿈치만 돌리면 어느 링크가 움직이나요?

이제 내 컴퓨터에서 [links/arm.xml](links/arm.xml)의 `TODO` 자리에 팔꿈치와 두 번째 링크, 손끝을 넣고 저장합니다. 같은 명령에서 `--solution`을 빼면 직접 작성한 파일을 검사합니다.

```bash
docker compose exec lab python part02/check.py links
```

두 링크를 폈을 때 수평 거리가 `0.450 m`이고 세 자세의 위치가 모두 맞으면 `PASS links`가 표시됩니다. 수정할 때마다 파일을 저장한 뒤 명령을 다시 실행하고 결과 화면을 새로고침하세요. 기존 그림은 같은 이름으로 갱신됩니다. 실행이 중간에 멈췄다면 이전 그림이 남아 있을 수 있습니다.

## 실습 순서

각 폴더에 그날 필요한 모델이 들어 있습니다. 이전 실습을 마치지 못했더라도 다음 폴더에서 이어갈 수 있습니다. 다음 표의 파일은 모두 `part02` 아래에 있습니다.

| 강의 | 직접 편집할 파일 | 할 일 | 확인할 값 |
|---|---|---|---|
| Ch01-02 | [links/arm.xml](links/arm.xml) | `arm` 안에 `link2`와 `elbow`를 만들고 `tcp` 배치 | 어깨와 팔꿈치를 따로 90° 돌린 뒤의 끝점 |
| Ch01-03 | [wrist/arm.xml](wrist/arm.xml), [targets.py](wrist/targets.py) | 승강·회전축과 구동기를 연결하고 네 축 목표 반환 | 손목 방향 0 rad, 같은 자리에서 80 mm 하강 |
| Ch01-04 | [gripper/arm.xml](gripper/arm.xml) | 반대쪽 손가락과 구동기 연결 | 간격 80 → 32 mm, 중심 0 mm |
| Ch02-01 | [cad/arm.xml](cad/arm.xml) | 두 외장 메시의 단위와 위치 수정 | 구멍 중심 간격 250 mm와 200 mm |
| Ch02-02 | [contact/arm.xml](contact/arm.xml) | U자 외장의 충돌·질량을 제외하고 두 패드의 충돌 형상 추가 | 손목 몸체 0.2000 kg, 처음 닿는 두 패드 이름 |
| Ch02-03 | [urdf/first.xml](urdf/first.xml) | 변환된 모델의 `shoulder`에 위치 구동기 연결 | 구동기 0 → 1개, 1초 뒤 0.6000 rad |

수정한 강의에 해당하는 명령 한 줄만 실행하세요.

```bash
docker compose exec lab python part02/check.py links
docker compose exec lab python part02/check.py wrist
docker compose exec lab python part02/check.py gripper
docker compose exec lab python part02/check.py cad
docker compose exec lab python part02/check.py contact
docker compose exec lab python part02/check.py urdf
```

- 완성 코드와 비교하려면 각 명령에 `--solution`을 붙입니다. 해당 폴더의 `solution.xml`을 읽습니다. 손목은 `wrist/solution.py`도 함께 읽습니다.
- 수치만 확인하려면 `--no-images`를 붙입니다.
- `/lab`은 읽기 전용입니다. 결과는 컨테이너의 `/runs/part02`에 남습니다. 마지막 실습의 `default.xml`과 `keep.xml`은 [one-link.urdf](urdf/one-link.urdf)를 기본 설정과 외장 유지 설정으로 변환한 파일입니다.

## 일부러 틀린 모델 비교하기

아래 명령은 [손가락 이동 방향](gripper/fault.xml), [외장의 배율과 원점](cad/fault.xml), [U자 덮개의 접촉](contact/fault.xml)을 잘못 설정한 예제입니다. 정해 둔 문제가 나타나면 `오류 재현`을 출력합니다. 직접 편집한 파일은 그대로 남습니다.

```bash
docker compose exec lab python part02/check.py gripper --fault
docker compose exec lab python part02/check.py cad --fault
docker compose exec lab python part02/check.py contact --fault
```

- **손가락** 두 축의 부호가 같으면 양쪽에 24 mm씩 명령해도 간격이 80 mm입니다. 가운데 위치만 −24 mm로 달라집니다.
- **외장** mm를 m로 읽어 첫 외장이 1,000배 커지면 화면에서 해당 외장을 숨깁니다. 터미널에서 첫 외장의 크기를 확인하고 화면에서 둘째 외장의 구멍과 회전축을 비교합니다.
- **충돌** `contact-fault-visual.png`와 `contact-fault-collision.png`를 번갈아 보세요. U자 메시의 볼록한 충돌 형상이 빈틈을 막습니다. 고친 뒤에는 `contact-visual.png`, `contact-collision.png`, `contact-closed.png`에서 같은 위치를 비교합니다.

## 결과를 읽는 기준

- 두 링크의 위치와 패드 접촉은 자세를 지정한 뒤 `mj_forward`로 계산합니다. 패드를 1 mm씩 닫아가며 처음 닿은 형상을 찾습니다. 이 단계에서는 부품을 실제로 들어 올리거나 파지력을 측정하지 않습니다.
- 승강축·손목과 손가락의 동작은 0.6초 동안 목표를 바꾸고 0.6초 더 `mj_step`으로 계산합니다. 손목의 기준 부품과 선은 방향 비교용입니다. URDF 화면의 받침과 끝점도 렌더링할 때만 보입니다.
- 관절과 형상 수, 질량, 접촉 쌍, 좌표를 구하는 코드는 [exercises.py](exercises.py), 그림을 표시하는 코드는 [views.py](views.py)에 있습니다.

## 선택 실습 · STEP에서 STL 만들기

[첫 링크](parts/proximal.step)와 [두 번째 링크](parts/distal.step)는 이 수업에서 만든 mm 단위의 도면입니다. 첫 링크는 축 사이가 250 mm이고, 양쪽 끝의 둥근 부분까지 합한 전체 길이는 332 mm입니다. 두 번째는 각각 200 mm, 270 mm입니다. 기본 실습은 [parts](parts/)의 STL을 사용합니다.

실습실은 켜 두세요. [export.sh](cad/export.sh)가 임시 컨테이너에 별도 가상환경을 만들고 CadQuery를 설치합니다. [export_step.py](cad/export_step.py)로 내보낸 STL은 결과 볼륨에 남습니다. 두 번째 명령으로 새 폴더에 복사하세요.

```bash
docker compose run --rm --no-deps lab sh part02/cad/export.sh
```

```text
proximal: 332.0 mm, saved /runs/cad/proximal.stl
distal: 270.0 mm, saved /runs/cad/distal.stl
```

```bash
docker compose cp lab:/runs/cad ./cad-export
```

PC의 `cad-export` 폴더에 복사됩니다. 내보낸 파일로 다시 시험하려면 두 STL의 이름을 각각 `my-proximal.stl`, `my-distal.stl`로 바꿔 `part02/parts/`에 넣고 [cad/arm.xml](cad/arm.xml)의 `file` 속성 두 곳을 새 파일명으로 바꿉니다. `mesh`의 이름과 `scale`은 유지합니다.

## 결과 가져오기와 종료

필요한 그림을 먼저 복사한 뒤 컨테이너를 멈춥니다.

```bash
docker compose cp lab:/runs/part02/links-elbow.png ./links-elbow.png
docker compose stop
```
