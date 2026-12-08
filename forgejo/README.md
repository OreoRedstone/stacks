# Forgejo

Forgejo is bound to the Applications VM's Headscale address and is reachable
only by tailnet clients:

- Web: `http://applications.hs.74services.net:3000`
- SSH: `applications.hs.74services.net:2222`

The HTTP and SSH traffic is protected by the Headscale-managed Tailscale
network. The stack disables public registration and requires sign-in to view
repositories. New repositories default to private. Actions are not connected
to a host Docker socket. The Actions runner uses an isolated Docker-in-Docker
daemon for job containers.

## First start

Create the persistent directory with the rootless image's UID/GID, then deploy
the stack:

```sh
sudo install -d -o 1000 -g 1000 /mnt/docker-data/forgejo
docker compose up -d
```

Create the first administrator and securely save the generated password:

```sh
docker compose exec forgejo forgejo admin user create \
  --username YOUR_ADMIN_USERNAME \
  --email YOUR_EMAIL_ADDRESS \
  --admin --random-password --must-change-password
```

Sign in, change the password, enable MFA, and create any additional accounts
from the admin interface. SSH clone URLs use port `2222`.

Back up `/mnt/docker-data/forgejo` as a unit. It contains the SQLite database,
repositories, configuration, attachments, and Git LFS objects.

## Actions runner

Create a repository-scoped runner in the repository's **Settings → Actions →
Runners** page. This limits it to that repository. Copy its UUID and token,
which are shown once. Generate the runner configuration outside the Git tree
and keep the file private; it contains the runner credential:

```sh
sudo install -d -o 1000 -g 1000 /mnt/docker-data/forgejo-runner
docker compose run --rm runner forgejo-runner generate-config > /tmp/forgejo-runner-config.yml
sudo install -o 1000 -g 1000 -m 0600 /tmp/forgejo-runner-config.yml /mnt/docker-data/forgejo-runner/runner-config.yml
sudoedit /mnt/docker-data/forgejo-runner/runner-config.yml
```

In the generated file, set the runner connection to
`http://applications.hs.74services.net:3000/` and enter the UUID and token from
Forgejo. Set `runner.capacity` to `1` and `runner.labels` to
`ubuntu-latest:docker://node:20-bookworm`. Set
`container.docker_host` to `tcp://docker-in-docker:2375`, leave
`container.privileged` false, and keep `container.valid_volumes` empty. Then
start the stack with `docker compose up -d`. Workflows should use
`runs-on: ubuntu-latest`.

The runner and its job containers can execute repository workflow code. Keep
the repository restricted to trusted users. The privileged DinD service
separates workflow Docker operations from the host Docker daemon, but it still
shares the host kernel; a runner on a separate VM provides stronger isolation.
