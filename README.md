# MuJoCo 입문 및 응용 · Part 1

브라우저에서 로봇팔의 관절 하나를 움직이고, 같은 명령을 Python으로 보내 봅니다. 방향을 바꿔도 매번 같은 시간만큼 움직이도록 직접 코드를 작성해 보세요.

![목표를 +0.60으로 바꾸고 1초가 지난 뒤의 실제 각도](images/first-joint.png)

## 실습 준비

| 컴퓨터 | 설치할 프로그램 | 사용할 창 |
|---|---|---|
| Windows 11 x64 | [Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/)에서 WSL 2와 Linux 컨테이너 사용 | PowerShell |
| macOS | [Docker Desktop](https://docs.docker.com/desktop/setup/install/mac-install/) | 터미널 |
| Ubuntu | [Docker Engine과 Compose 플러그인](https://docs.docker.com/engine/install/ubuntu/) | 터미널 |

GitHub에서 **Code → Download ZIP**을 누르고 압축을 모두 풀어 주세요. Docker를 실행한 뒤 [compose.yaml](compose.yaml)이 있는 폴더에서 터미널을 엽니다. 처음에는 이미지와 패키지를 내려받기 위해 인터넷 연결이 필요합니다.

```sh
docker compose version
docker compose up -d --build
docker compose ps
```

마지막 표에서 `lab`이 `healthy`인지 확인하세요. `starting`이면 잠시 뒤 `docker compose ps`를 다시 실행합니다.

## Ch01-02. 첫 관절 움직이기와 초기화

[실습실 열기](http://127.0.0.1:8765) · 내 컴퓨터에서 탭 하나만 열어 두세요.

1. **+0.60**을 누릅니다. 화면 속 시계가 1.00초일 때 실제 각도는 0.600 rad입니다.
2. 화면을 옆으로 끌어 보세요. 눈금판과 팔이 함께 돌아갈 때 오른쪽 **실제 각도**는 바뀌나요? **기본 시점**을 눌러 보세요.
3. 팔을 반대편으로 보낸 뒤 **초기화**를 누릅니다. 다시 **+0.60**을 누르고 멈출 때까지 기다리세요. 이번에는 **0.00**을 누르면 시간도 0초로 돌아갈까요?

## Ch02-01. Python에서 첫 MJCF 파일 열기

[Dockerfile](Dockerfile)은 Ubuntu 24.04에 Python을 설치하고 `/opt/lab`에 가상환경을 만듭니다. 그 안에 [패키지 목록](requirements.txt)을 설치합니다. 내 컴퓨터에서 편집한 폴더는 컨테이너의 `/lab`에 읽기 전용으로 연결됩니다.

<details>
<summary>설치 명령을 한 줄씩 직접 실행해 보기</summary>

같은 폴더에서 아래 명령으로 새 Ubuntu 컨테이너를 엽니다. 이 컨테이너는 셸에서 나가면 삭제됩니다.

```sh
docker run --rm -it --mount "type=bind,source=${PWD},target=/lab,readonly" -w /lab ubuntu:24.04 bash
```

이제 Ubuntu 셸에서 한 줄씩 실행합니다. Python 경로가 `/opt/lab/bin/python`인지, MuJoCo 버전이 `4.2.0`인지 확인하세요.

```bash
apt-get update
apt-get install -y --no-install-recommends python3 python3-venv ca-certificates curl libegl1 libegl-mesa0 libgl1 libgl1-mesa-dri
python3 -m venv /opt/lab
source /opt/lab/bin/activate
python -c "import sys; print(sys.executable)"
python -m pip install --only-binary=:all: -r requirements.txt
python -m pip check
python -c "import mujoco; print(mujoco.__version__)"
python first.py
deactivate
exit
```

</details>

[models/first.xml](models/first.xml)에서 `shoulder` 조인트를, [first.py](first.py)에서 목표를 넣는 줄을 찾습니다. 내 컴퓨터의 터미널에서 실행 중인 `lab`에 다음 명령을 보냅니다.

```sh
docker compose exec lab python first.py
```

```text
target 0.60 rad, actual 0.6000, reset 0.0000
```

한 스텝은 0.002초입니다. 500스텝이 지나면 1초죠. 브라우저와 이 예제는 같은 XML을 읽고 각자 상태를 만드므로 터미널에서 실행해도 화면의 팔은 움직이지 않습니다.

## Ch02-03. 목표 각도 설정과 시뮬레이션 반복 실행

[repeat.py](repeat.py)의 `run_trial` 함수에서 `raise NotImplementedError`가 있는 줄을 지우고 주석에 따라 본문을 작성합니다. 저장 후 실행해 보세요.

```sh
docker compose exec lab python repeat.py
```

```text
target +0.60 rad, time 1.000 s, actual +0.6000 rad, error 0.0000 rad
target -0.60 rad, time 1.000 s, actual -0.6000 rad, error 0.0000 rad
saved /runs/trials.csv
```

두 번 모두 1초, 오차가 각각 0.01 rad 이내이면 결과를 저장합니다. 두 번째 시간이 2초라면 초기화 위치를 확인하세요. `saved`가 나온 뒤 아래 명령으로 내 컴퓨터에 결과를 복사합니다.

```sh
docker compose cp lab:/runs/trials.csv ./trials.csv
```

[완성 예제](solutions/repeat.py)는 `docker compose exec lab python solutions/repeat.py`로 실행합니다. 같은 CSV를 갱신하므로 내 결과를 먼저 복사해 두세요. 제공 예제와 화면용 모델은 `docker compose exec lab python -m unittest discover -s tests -v`로 검사합니다.

## 종료와 문제 해결

- 잠깐 멈출 때는 `docker compose stop`, 다음 시작은 `docker compose up -d`입니다. 이 실습의 컨테이너까지 정리할 때는 `docker compose down`을 실행합니다. Dockerfile이나 패키지 목록을 고쳤다면 `--build`를 붙입니다.
- `no configuration file provided`가 나오면 `ls`로 현재 폴더에 `compose.yaml`이 있는지 확인하세요.
- 화면이 열리지 않으면 `docker compose logs lab`에서 오류를 확인합니다. XML을 수정했다면 저장한 뒤 **첫 관절**을 다시 누르세요.
- 8765 포트가 사용 중이면 compose.yaml에서 `127.0.0.1:8765:8765`를 `127.0.0.1:8766:8765`로 바꾸고 `docker compose up -d`를 실행해 [변경한 주소](http://127.0.0.1:8766)를 여세요.
