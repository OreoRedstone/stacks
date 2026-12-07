# Forgejo

Forgejo is bound to the Applications VM's Headscale address and is reachable
only by tailnet clients:

- Web: `http://applications.hs.74services.net:3000`
- SSH: `applications.hs.74services.net:2222`

The HTTP and SSH traffic is protected by the Headscale-managed Tailscale
network. The stack disables public registration and requires sign-in to view
repositories. New repositories default to private. Actions are not connected
to a runner; no Docker socket is mounted.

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
