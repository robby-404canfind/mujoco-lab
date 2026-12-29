# MuJoCo 프로젝트를 읽는 순서

브라우저에서 첫 관절을 움직였다면 [모델](../part01/models/first.xml)과 [실행 코드](../part01/first.py)를 나란히 열어 보세요. 로봇의 길이를 바꿀 때와 목표 각도를 바꿀 때 열어야 하는 파일이 다릅니다.

## 1. 모델과 실험을 나누기

```text
mujoco-lab/
├── compose.yaml              # 편집 폴더, 결과 저장소, 포트 연결
├── Dockerfile                # Python 환경과 렌더링 라이브러리
├── requirements.txt          # MuJoCo 등 패키지 버전
├── part01/
│   ├── models/first.xml      # 로봇의 형상, 관절, 구동기
│   ├── first.py              # 첫 실험
│   ├── repeat.py             # 직접 완성할 반복 실험
│   └── solutions/repeat.py   # 비교용 완성본
├── part02/
│   ├── links/  wrist/  gripper/   # 링크 → 승강축과 손목 → 그리퍼
│   ├── parts/                # STEP 설계 파일과 STL 메시
│   ├── cad/  contact/  urdf/ # 외장 → 접촉 → 다른 형식 가져오기
│   └── check.py              # 작성한 모델을 읽고 결과를 확인하는 실행기
├── studio/                   # 브라우저 화면과 로컬 서버
├── tests/                    # 완성 예제의 동작 검사
└── docs/                     # 환경 준비와 프로젝트 안내
```

- **회전축 위치를 바꿀 때**는 MJCF의 부모 `body`와 자식 `body` 사이의 위치를 읽습니다. STL은 외형을 표현하는 파일입니다.
- **같은 로봇에 다른 명령을 보낼 때**는 Python에서 목표와 초기 상태를 바꿉니다. 모델을 다시 그릴 필요가 없습니다.
- **그림과 물리 결과가 다를 때**는 충돌에 사용하는 `geom`부터 확인합니다. Part 2에서 외장을 숨기고 실제 접촉한 면을 비교합니다.

## 2. 실행 환경을 다시 만들기

내 PC는 Ubuntu 26.04입니다. 이 프로젝트에서는 Ubuntu 24.04의 패키지와 Python 3.12에 맞춰 MuJoCo를 실행합니다. 두 환경은 Linux 커널을 공유합니다. 도커 이미지에는 실습에 필요한 사용자 공간 라이브러리를 설치합니다. PC의 다른 프로젝트에서 쓰는 Python을 바꾸지 않아도 됩니다.

| 바꾼 내용 | 적용 방법 |
|---|---|
| Python, XML, STL | PC에서 저장 후 같은 실습 명령을 다시 실행 |
| Python 패키지, 시스템 라이브러리 | 버전 확인 후 `docker compose up -d --build` |
| 포트, 연결할 폴더 | `compose.yaml` 수정 후 `docker compose up -d` |

`Dockerfile`에서 이미지가 만들어지고 Compose가 `lab` 컨테이너에 PC의 실습 폴더를 `/lab`으로 연결합니다. 컨테이너에서는 이 폴더를 읽기만 합니다. Python은 `/opt/lab/bin/python`, 결과 파일은 `/runs`에 있습니다. `/runs`는 별도 Docker 볼륨입니다. PC에서 보관할 자료는 복사해 둡니다.

```bash
docker compose cp lab:/runs/trials.csv ./trials.csv
docker compose cp lab:/runs/part02 ./results
```

첫 명령은 Part 1에서 CSV를 만들고 나서, 두 번째는 Part 2의 결과가 생긴 다음에 사용합니다. 볼륨에 쓴 결과는 이미지에 저장되지 않습니다.

## 3. 내 로봇으로 확장하기

먼저 Part 1의 관절 하나를 복사하고 파일 하나씩 바꿔 봅니다. 아래는 Ubuntu 터미널에서 실행하는 예입니다.

```bash
mkdir -p my_arm/models
cp part01/models/first.xml my_arm/models/
cp part01/first.py my_arm/
docker compose exec lab python my_arm/first.py
```

`first.py`는 현재 파일에서 출발해 이웃한 `models/first.xml`을 찾습니다. 같은 폴더 구조를 유지하면 새 모델이 원본을 덮어쓰지 않습니다. 목표를 바꾸려면 검사 기준도 확인하세요. 결과를 비교할 때는 모델과 실행 코드, 입력 조건, 사용한 버전을 함께 남깁니다.

[강의 실습으로 돌아가기](../README.md)
