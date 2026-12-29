# MuJoCo 입문 및 응용

관절 하나를 움직이는 Python 코드에서 출발해 두 팔과 승강축, 손목, 평행 그리퍼가 달린 SCARA 로봇을 조립합니다. 같은 작업대에서 모델을 수정하고 바뀐 동작을 확인해 보세요.

[Ubuntu 설치 안내](docs/ubuntu.md) · [Part 1 첫 관절](part01/README.md) · [Part 2 로봇팔 조립](part02/README.md) · [프로젝트 구성](docs/project.md)

![관절을 움직이고 실제 각도를 읽는 실습 화면](docs/images/first-joint.png)

## 처음 실행하기

**Ubuntu 26.04 LTS**에서 [Docker와 Git을 설치](docs/ubuntu.md)한 뒤 터미널을 엽니다. 이미 저장소를 받았다면 `compose.yaml`이 보이는 폴더에서 빌드부터 진행하세요.

```bash
git clone --branch v1.0.0 https://github.com/robby-404canfind/mujoco-lab.git
cd mujoco-lab
docker compose up -d --build
docker compose ps
```

`lab`이 `healthy`가 되면 [내 컴퓨터의 실습실](http://127.0.0.1:8765/)을 엽니다. **+0.60**을 누른 뒤 실제 각도를 읽어 보세요. 같은 실험을 터미널에서 실행합니다.

```bash
docker compose exec lab python part01/first.py
```

```text
target 0.60 rad, actual 0.6000, reset 0.0000
```

## 실습 순서

| 수업 | 내가 다룰 파일 | 확인할 결과 |
|---|---|---|
| [첫 관절 제어](part01/) | [first.xml](part01/models/first.xml) · [first.py](part01/first.py) | 첫 관절의 목표와 실제 각도 |
| [초기화와 반복](part01/repeat.py) | `run_trial`의 함수 본문 | 두 번 모두 1초인 CSV |
| [두 링크](part02/links/) | `links/arm.xml` | 팔꿈치를 펴면 450 mm |
| [승강축과 손목](part02/wrist/) | `wrist/`의 관절과 목표 | 집게의 방향을 고정한 채 내리기 |
| [평행 그리퍼](part02/gripper/) | 두 손가락의 이동축 | 양쪽 거리가 줄어도 그대로인 중심 |
| [CAD 외장](part02/cad/) | [STEP과 STL](part02/parts/) · 메시와 배율 | 실제 길이와 외장 위치 |
| [충돌 형상](part02/contact/) | 손가락의 패드와 외장 | 접촉한 두 면의 이름 |
| [URDF 가져오기](part02/urdf/) | 관절과 구동기 | 목표 입력 전후의 각도 |

Part 2에서 첫 모델을 작성했다면 아래처럼 실행하고 [로봇팔 조립 결과](http://127.0.0.1:8765/part02/)를 새로고침합니다. `--solution`은 내 파일을 덮어쓰지 않고 완성본을 실행합니다.

```bash
docker compose exec lab python part02/check.py links
docker compose exec lab python part02/check.py links --solution
```

[실습별 명령과 오류 예제](part02/README.md)를 확인하세요. 실습 중 소스 파일은 PC에서 수정합니다. 실행 명령은 항상 저장소 최상위 폴더에서 입력하세요.

## 다시 시작하거나 종료하기

- 잠시 멈출 때는 `docker compose stop`, 다시 켤 때는 `docker compose up -d`를 실행합니다.
- 종료할 때는 `docker compose down`을 실행합니다. `-v`를 붙이면 결과를 담은 볼륨도 지워집니다.
- `no configuration file provided`가 나오면 `pwd`와 `ls`로 `compose.yaml`이 있는 위치부터 확인합니다.
- `8765` 포트가 사용 중이면 [compose.yaml](compose.yaml)의 왼쪽 포트만 `127.0.0.1:8766:8765`로 바꾸고 `docker compose up -d` 후 [새 주소](http://127.0.0.1:8766/)로 접속합니다.

제공된 완성본을 확인하는 명령입니다. 편집 중인 학생 파일은 실습별 명령으로 확인합니다.

```bash
docker compose exec lab python -m unittest discover -s tests -v
```
