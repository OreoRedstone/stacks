# Horizon

Personal tech briefings at **http://applications.hs.74services.net:8091**,
bound only to the Applications VM's Headscale address (`100.96.0.6`). Glance lists
the reader under **Management** using the service's dashboard labels.

Horizon is a batch CLI, not an interactive web application. This stack runs its
upstream generator on demand and supplies a small read-only browser archive.
The archive displays the original Markdown as escaped, wrapped text, newest
briefing first. It has no login; restrict Headscale ACLs and host firewall access
to TCP 8091 to the intended reader. It has no Traefik route.

## ChatGPT subscription authentication

The configuration uses Horizon's native `openai-chatgpt` provider, **not** its
`openai` API-key provider. No `OPENAI_API_KEY`, API proxy, Codex credential mount,
or fallback provider is configured. An eligible ChatGPT account must authorise
plan usage; signing in alone is insufficient. Subscription limits still apply.

The pinned source includes the provider, account model discovery and credential
refresh. Model IDs are account-specific, so select one after login instead of
assuming an API model name. Live login requires your browser and cannot be
completed by Compose or a repository change.

## Prepare and build

From this directory on the Applications VM:

```sh
sudo install -d -o 10001 -g 10001 -m 0700 \
  /mnt/docker-data/horizon/data \
  /mnt/docker-data/horizon/data/summaries \
  /mnt/docker-data/horizon/chatgpt
sudo install -o 10001 -g 10001 -m 0600 config.example.json \
  /mnt/docker-data/horizon/data/config.json
docker compose build
docker compose run --rm --entrypoint /app/.venv/bin/horizon-chatgpt horizon init
```

The config install command is for **first setup only**: preserve an existing
configuration. No mounts auto-create missing host directories. Both containers
use upstream UID/GID `10001:10001`. The generator needs outbound HTTPS and writable
data/auth directories. The reader mounts only summaries read-only, never tokens
or settings. There are no Docker socket, device or broad host mounts.

The image is built from commit
`95d29a89cb5b988e5df5e39f5a3321dc57c4d290`, which contains ChatGPT sign-in support.
Upstream's Dockerfile uses floating Python and uv base references; this pins the
application source, not every build input. Image rebuilds and upstream upgrades
are manual; review the new commit and back up state before changing the pin.

## Sign in on a computer with a browser

Use the same pinned Horizon version locally with Python 3.11+ and uv installed:

```sh
git clone https://github.com/Thysrael/Horizon.git horizon-login
cd horizon-login
git checkout 95d29a89cb5b988e5df5e39f5a3321dc57c4d290
uv sync --frozen
export HORIZON_CHATGPT_AUTH_DIR="$(mktemp -d)"
uv run horizon-chatgpt login --enable-plan
uv run horizon-chatgpt models
scp "$HORIZON_CHATGPT_AUTH_DIR/credentials.json" \
  SSH_USER@applications.hs.74services.net:~/horizon-credentials.json
```

Replace `SSH_USER`. Use a separate auth directory as above so this installation
does not share a refreshing session with another app. Transfer only
`credentials.json`; preserve the VM's newly generated `/auth/host.json`.
On the VM, install the credentials and remove the temporary transfer file:

```sh
sudo install -o 10001 -g 10001 -m 0600 ~/horizon-credentials.json \
  /mnt/docker-data/horizon/chatgpt/credentials.json
rm -- ~/horizon-credentials.json
sudoedit /mnt/docker-data/horizon/data/config.json
```

Set `ai.model` to an exact model slug returned by `models`. Keep
`ai.provider: openai-chatgpt`, `api_key_env` empty, and no `provider_chain`.
After transfer, let the VM own refreshes; do not keep running the local copied
session. Protect the local temporary auth directory until securely retired.

Verify a real request from the VM using the selected slug:

```sh
docker compose run --rm --entrypoint /app/.venv/bin/horizon-chatgpt horizon status
docker compose run --rm --entrypoint /app/.venv/bin/horizon-chatgpt horizon models
docker compose run --rm --entrypoint /app/.venv/bin/horizon-chatgpt \
  horizon check --model YOUR_MODEL_SLUG
```

This check consumes a small amount of ChatGPT plan usage. If eligibility, model
access or plan allowance fails, fix that account issue; do not switch to API billing.
Reauthorise with the same procedure if the session expires or is revoked.

## Generate and read

```sh
docker compose config --quiet
docker compose run --rm horizon
docker compose up -d reader
```

Open the Headscale URL. The generator is behind the `jobs` profile, so a normal
stack deployment starts only the archive; `compose run horizon` explicitly starts
the generator. The pinned Dockerfile creates its own unprivileged user.

In Komodo, add a repository-backed stack using `horizon/compose.yaml` and run the
image build first. Schedule a Procedure once daily (e.g. 08:00 Europe/London) to
execute the one-off service, equivalent to `docker compose run --rm horizon`.
Prevent overlapping runs and alert on failures. The worker's `restart: "no"`
keeps account failures from causing a request loop. The reader restarts normally
and remains useful if generation fails. There is no startup dependency.

For an occasional weekly catch-up, run `docker compose run --rm horizon --hours 168`.
Horizon writes date-based reports, so another run the same day replaces that day's
report. It does not implement an unread cursor or automatic "since last checked".

## Sources and preferences

The starter config selects selfh.st, GitHub Blog, Hacker News and Horizon releases,
limits the digest to ten English items, and disables email by leaving it unset.
`analysis.md` supplies your self-hosting/developer-tool scoring preferences.
Edit that tracked file to tune ranking; edit the host's `data/config.json` to
change sources and limits. Restarting the reader is unnecessary for new reports.

GitHub Blog is product news, not GitHub Trending. Add specific repositories as
`repo_releases` sources or a maintained Trending RSS feed for broader discovery.
The pinned upstream marks OSS Insight deprecated after its shutdown; do not enable
it for trending. GitHub's unauthenticated rate limits can constrain source fetches.
selfh.st's free RSS provides excerpts; its full-text newsletter feed is a paid
membership option. Do not commit a personalised feed URL or other credentials.

## Checks and recovery

Repository checks passed: Compose rendering (including the `jobs` profile),
Headscale binding and mount isolation assertions, reader self-checks, and the
starter config against the pinned upstream Pydantic schema. An image build
fetched the pinned source and base images but could not run the dependency
install because this workspace's Docker host cannot create a veth network pair.
Full image build, browser access and live account/inference checks remain pending
on the Applications VM. No production services were deployed.

- `docker compose config --quiet` validates Compose without printing credentials.
- `python3 test_reader.py` checks the empty archive, report display, escaping and
  rejection of configuration paths and traversal attempts.
- Before scheduling, require successful `horizon-chatgpt check`, a generated
  report and a browser read from the intended Headscale client.
- Back up `/mnt/docker-data/horizon` while the generator is stopped. It contains
  sensitive renewable credentials, configuration, history and reports.
- Stop the stack to roll back; preserve host data and auth. Retain the matching
  built image and source commit. Never restore an old credential backup over a
  newer active refreshing session without reauthorising.

References: [Horizon ChatGPT provider](https://github.com/Thysrael/Horizon/blob/95d29a89cb5b988e5df5e39f5a3321dc57c4d290/docs/chatgpt.md),
[OpenAI self-hosted VM authentication](https://developers.openai.com/siwc/token-sharing-open-source/self-hosted-vms).
