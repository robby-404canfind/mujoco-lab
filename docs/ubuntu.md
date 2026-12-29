# Ubuntu 26.04에서 시작하기

Ubuntu 데스크톱에 Git과 Docker를 준비합니다. 코드는 PC에 두고 Python과 MuJoCo는 컨테이너에 설치합니다. [실행 환경과 파일 구조](project.md)

## 1. 설치 상태 확인

```bash
grep PRETTY_NAME /etc/os-release
docker version
docker compose version
docker buildx version
git --version
```

Docker의 Client와 Server, Compose, Buildx가 이미 동작하면 새로 설치할 필요가 없습니다. Git만 없다면 `sudo apt install git`을 사용하세요.

## 2. Ubuntu 저장소에서 설치

새 Ubuntu 26.04 LTS 개인 PC 기준입니다. [Ubuntu의 Docker 패키지](https://packages.ubuntu.com/search?keywords=docker&suite=resolute)를 사용합니다. Docker CE 또는 Docker Desktop 설치와 섞지 마세요.

```bash
sudo apt update
sudo apt install docker.io docker-compose-v2 docker-buildx git
sudo systemctl enable --now docker
```

첫 명령에 현재 계정의 암호를 입력합니다. 입력 중 문자가 보이지 않아도 정상입니다. 설치할 패키지를 검토한 뒤 `Y`로 진행하세요.

### 내 계정에서 Docker 사용하기

[docker 그룹은 관리자 수준의 권한을 제공합니다.](https://docs.docker.com/engine/install/linux-postinstall/) 개인 실습용 PC에서만 다음 명령을 사용합니다. 공용 PC에서는 관리자에게 문의하세요.

```bash
sudo usermod -aG docker "$USER"
```

로그아웃 후 다시 로그인하세요. 현재 터미널에서만 바로 확인하려면 `newgrp docker`를 실행하세요. 기존에 실행한 VS Code에는 새 그룹이 자동으로 적용되지 않습니다.

## 3. 설치 확인

다시 1번에 있는 명령으로 버전을 확인하세요. `permission denied`가 나오면 새 터미널에서 `id -nG`에 docker가 포함됐는지, 연결할 수 없다고 나오면 `systemctl is-active docker`가 active인지 확인하세요.

편집기는 [VS Code](https://code.visualstudio.com/download), 결과 확인에는 웹 브라우저를 사용합니다. [저장소 받기와 첫 실행](../README.md#처음-실행하기)으로 이어집니다.

## 다른 운영체제

Windows는 [Docker Desktop과 WSL 2](https://docs.docker.com/desktop/setup/install/windows-install/), macOS는 [Docker Desktop](https://docs.docker.com/desktop/setup/install/mac-install/)에서 Linux 컨테이너를 사용하세요. 위의 Ubuntu 설치 명령은 건너뜁니다. Git이 없으면 [수업 버전 ZIP](https://github.com/robby-404canfind/mujoco-lab/archive/refs/tags/v1.0.0.zip)을 풀어 `compose.yaml`이 있는 폴더를 엽니다.
