# Forgejo

Forgejo's web interface is public at `https://forgejo.74services.net` through
Traefik. SSH remains bound to the Applications VM's Headscale address:

- SSH: `applications.hs.74services.net:2222`

Forgejo uses native account authentication with no Traefik authentication
middleware. Public registration is disabled, private repositories require
sign-in, and new repositories default to private. Anonymous viewing is enabled,
so every repository marked public is visible on the internet. Keep repository
visibility deliberate, enable MFA for administrator accounts, and keep Forgejo
updated. The Actions runner creates job containers through the host Docker
socket, but does not pass that socket into workflow containers.

The DNS record and VPS ingress must route `forgejo.74services.net` to the
Applications VM's Traefik instance. Forgejo's `ROOT_URL` is the public HTTPS
URL; its built-in SSH server remains available only through Headscale.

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

## Jellyfin plugin manifest

The `forgejo-plugin-read` Docker network connects the Jellyfin server to
Forgejo without routing through Tailnet. Deploy Forgejo first so it creates
the network, then deploy the streaming stack. In Forgejo, create or select a
dedicated plugin repository, make only that repository public, and keep its
manifest and referenced plugin archives readable without authentication.
Use a public organization for the repository or ensure its owner's profile is
public; Forgejo can hide a public repository owned by a limited-visibility
user from anonymous visitors.
Jellyfin can use a raw-file URL such as
`https://forgejo.74services.net/<owner>/<repo>/raw/branch/main/manifest.json`.

Forgejo's `REQUIRE_SIGNIN_VIEW` setting is instance-wide, so it is disabled to
allow anonymous reads of public repositories. Repository registration stays
disabled and new repositories still default to private. Anyone on the internet
can read repositories marked public; keep private repositories private and
review the public repository list.

## Actions runner

Create a repository-scoped runner in the repository's **Settings → Actions →
Runners** page. This limits it to that repository. Copy its UUID and token,
which are shown once. Generate the runner configuration outside the Git tree
and keep the file private; it contains the runner credential. For an existing
runner, skip the generation and install commands below, then edit its config
while preserving its UUID and token.

```sh
export DOCKER_GID="$(stat -c '%g' /var/run/docker.sock)"
sudo install -d -o 1000 -g 1000 /mnt/docker-data/forgejo-runner
docker compose run --rm runner forgejo-runner generate-config > /tmp/forgejo-runner-config.yml
sudo install -o 1000 -g 1000 -m 0600 /tmp/forgejo-runner-config.yml /mnt/docker-data/forgejo-runner/runner-config.yml
sudoedit /mnt/docker-data/forgejo-runner/runner-config.yml
```

In the generated file, set the runner connection URL to
`http://applications.hs.74services.net:3000/` and enter the UUID and token from
Forgejo. Set `runner.capacity` to `1` and `runner.labels` to
`ubuntu-latest:docker://node:20-bookworm`. Set `container.network` to
`forgejo-actions`, `container.docker_host` to `-`, `container.privileged` to
false, and keep `container.valid_volumes` empty.

Set the Komodo stack variable `DOCKER_GID` to the group ID reported by
`stat -c '%g' /var/run/docker.sock` on the Docker host. Then redeploy the stack.
The runner's control connection uses the internal Forgejo address. Forgejo now
publishes `https://forgejo.74services.net` as its canonical clone URL, so
runner-created job containers must be able to reach the public ingress for
checkout. Verify this from a workflow job after deployment. Workflows should
use `runs-on: ubuntu-latest`.

Workflow containers do not receive the Docker socket because
`container.docker_host` stays `-`. The runner itself can control the host Docker
daemon, so keep its scope limited to trusted repositories and workflow authors;
a runner on a separate VM provides stronger isolation.
