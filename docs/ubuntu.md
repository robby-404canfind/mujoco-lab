# Docker on Ubuntu 26.04 LTS

Start on a personal Ubuntu computer with a browser and [VS Code](https://code.visualstudio.com/download). You do not need to replace your system Python. The Ubuntu 24.04 image supplies Python 3.12 inside the container.

## Check your installation

```bash
docker version
docker compose version
docker buildx version
git --version
```

If you have a working client, server, Compose, Buildx and Git, go to [Start the lab](../README.md#start-the-lab). Do not mix the Ubuntu packages below with an existing Docker CE or Docker Desktop installation.

## Install from Ubuntu's package repository

```bash
sudo apt update
sudo apt install docker.io docker-compose-v2 docker-buildx git
sudo systemctl enable --now docker
```

Review the package list and confirm with Y. The terminal does not show your password as you type.

## Run Docker as your own user

Membership in the [docker group](https://docs.docker.com/engine/install/linux-postinstall/) grants root-level privileges. On a managed or shared machine, ask your administrator. On a personal lab computer you administer, run the following command.

```bash
sudo usermod -aG docker "$USER"
```

Sign out and sign in again. For the current terminal only, run `newgrp docker`. An editor you already had open will still need a fresh login session. Recheck the versions above. Use `id -nG` to check group membership and `systemctl is-active docker` to check the service.

[Start the lab](../README.md#start-the-lab)
