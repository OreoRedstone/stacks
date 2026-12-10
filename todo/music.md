# Spotify playlists with Aurral

Status: Aurral and slskd Compose integration implemented, 2026-12-10. Deployment and application
setup are pending. This document is the rollout and recovery runbook.

## Goal and scope

Import Spotify playlists with Aurral, reusing Lidarr files and optionally fetching
missing tracks. Tempus connects directly to Aurral at
`https://music.74services.net`. Navidrome remains available inside the streaming
stack as a fallback, without a public route or a published host port.

Changes reach:

- `streaming/compose.yaml`: add Aurral, its public route and one read-only
  Navidrome mount; remove Navidrome's route and Traefik network membership;
  mount slskd downloads in Aurral.
- `mediarr/compose.yaml`: run slskd through Gluetun, with a private UI/API and
  persistent configuration and downloads.
- Komodo: deploy the changed services after host preparation and backup.
- Host storage: create Aurral configuration and music directories.
- Aurral UI: local admin, existing library, Spotify import and download sources.
- Navidrome UI: add the Aurral library and check playlist import ownership.
- Tempus: add a fresh Aurral server connection and verify playlists and offline playback.

Keep Lidarr's configuration, artist monitoring, quality upgrades and files as
they are. No changes are required to networking, dashboard
configuration files, application exports or tests. Dashboard labels move from
Navidrome to Aurral with the public route. There was no existing music project
plan in `todo/`; this document is the project plan.

## Existing configuration

| Component | Checked-in configuration |
| --- | --- |
| Lidarr | `/mnt/nas/othermedia:/data`, UID/GID `1000:1000` |
| Navidrome | `/mnt/nas/othermedia/media/music:/music:ro`, UID/GID `1000:1000` |
| Navidrome database | `/mnt/docker-data/streaming/navidrome-data:/data` |
| Public playback | Traefik routes `music.74services.net` to Aurral on port 3001 |

Confirm Lidarr's actual root folder in its UI before deployment; the Compose
file only proves the parent mount. These paths are case-sensitive. Jellyfin's
separate `/mnt/nas/media/Music` mount is not the Navidrome music library.

## Implemented Compose configuration

`streaming/compose.yaml` is the deployment source of truth. It includes the service
below; the actual file also disables automatic host-directory creation for the new
writable mounts and includes the Traefik and dashboard labels:

```yaml
  aurral:
    image: ghcr.io/lklynet/aurral:3.3.0@sha256:8804166fbf0131594d357c0474794d2428100dc9e5055d026bbc7c90e2343c32
    restart: unless-stopped
    environment:
      PUID: "1000"
      PGID: "1000"
      TZ: Europe/London
    ports:
      - "100.96.0.6:3001:3001"
    volumes:
      - /mnt/docker-data/streaming/aurral-config:/config
      - /mnt/nas/othermedia/media/aurral:/data
      - /mnt/nas/othermedia/media/music:/music:ro
    networks:
      - default
      - traefik
```

The default network is explicitly declared under the top-level `networks`:

```yaml
  default: {}
```

Aurral joins `traefik` for the public route and the stack's default bridge for
internal access to Navidrome at `http://navidrome:4533`. Navidrome joins only the
default bridge and explicitly disables Traefik discovery. Aurral needs outbound access for
Spotify, metadata and configured download sources. No host, device or Docker
socket access is required. Use upstream's documented PUID/PGID mechanism; verify
the effective worker identity and resulting file ownership during rollout.

Navidrome has this additional read-only mount, with automatic host-directory
creation disabled. Its existing `/data` database and `/music` mounts are preserved:

```yaml
      - /mnt/nas/othermedia/media/aurral:/aurral:ro
```

Keep Aurral's deployed Library folder at `/data/downloads/aurral`. Add `/aurral/downloads/aurral` as a
Navidrome music library in its UI. Aurral writes playlists into
`/data/downloads/aurral/_playlists`; Navidrome sees `/aurral/downloads/aurral/_playlists`.
New library tracks use relative paths in those playlists. Existing Lidarr tracks
use absolute `/music/...` paths, which deliberately match in both containers.

Do not replace Navidrome's existing database mount or change `ND_DATAFOLDER`.
Leave automatic playlist import enabled (`ND_AUTOIMPORTPLAYLISTS`, on by default).
Check the installed Navidrome version supports multiple libraries before rollout;
if it does not, plan a backed-up version upgrade separately.

## Image, access and secrets

- Aurral is pinned to stable `3.3.0` and its immutable GHCR manifest digest,
  verified on 2026-12-08 for amd64 and arm64. The image reference is checked in
  alongside the other streaming images so Renovate can discover updates.
- Access the UI over Headscale at
  `http://applications.hs.74services.net:3001`. The published port binds only to
  the Applications VM's Headscale address, `100.96.0.6`, matching Forgejo and
  Deluge. The Headscale interface must be up before the container starts; its
  ACLs and the host firewall must allow intended clients to reach TCP 3001.
- Create a local Aurral administrator with a unique password. Keep local-network
  auto-login off. Before the first deployment, temporarily disable the existing
  music route at the VPS ingress, initialise Aurral through Headscale, then restore
  ingress. This prevents public access to first-run account creation.
- `https://music.74services.net` now routes to Aurral's port 3001 through Traefik.
  TLS continues terminating at the existing VPS proxy; no new DNS record is needed.
  Use Aurral's native authentication so Subsonic clients can authenticate without
  an interactive proxy login. Verify the VPS forwards the original HTTPS scheme.
- Spotify imports currently use an interactive connection in Aurral. Follow the
  supported Spotify connection flow for the selected release; verify the browser
  callback works from `https://music.74services.net` before relying on it.
- Keep Spotify credentials/tokens and download-client keys in Aurral's persistent
  settings, outside Git. Treat backups of `/config` as secret-bearing.
- The existing VPS upstream must forward by hostname to Traefik. If it points
  directly to Navidrome, change that upstream to Traefik during the cutover.

## Setup and playlist import

1. Verify the NAS is mounted and available, and back up the Navidrome database
   consistently before changing its library configuration. Record the image and
   library settings currently in use.
2. Create `/mnt/docker-data/streaming/aurral-config` and
   `/mnt/nas/othermedia/media/aurral/downloads/aurral`, owned by `1000:1000`. Confirm access
   on the host. Do not recursively change ownership on existing media or create
   directories over an absent NAS mount.
3. Validate the checked-in Compose without printing secrets, then deploy only
   Aurral and the updated Navidrome through Komodo.
   They have no startup ordering requirement; no `depends_on` is needed.
4. In Aurral, choose **Read in place**, add `/music` as a read-only folder and set
   the writable Library to `/data/downloads/aurral`. Scan and confirm existing tracks play.
   Keep existing artists unmonitored in Aurral to avoid duplicate album fetching.
5. Add `/aurral/downloads/aurral` in Navidrome and confirm it still sees the original
   `/music` library. Do not enable global missing-file purging: it can erase
   ratings, play counts and playlist entries during a temporary NAS outage.
6. Connect Spotify. Import one small playlist with tracks already present locally;
   choose sync schedule **None** and keep **Keep tracks removed on sync** enabled.
   Spotify's current integration returns track details for owned or collaborative
   playlists; copy another user's playlist into your own account first if needed.
7. Check the matching report and resulting playlist in Navidrome and Tempus.
   Access Navidrome internally through `http://navidrome:4533` from the stack.
   In Tempus, add Aurral as a fresh Subsonic server using
   `https://music.74services.net` and your local Aurral credentials. Navidrome
   credentials and cached song IDs do not transfer, despite the reused hostname.
   Compare track count, order and recording versions against Spotify.
8. Configure a missing-track source only after the existing-file trial succeeds.
   Aurral includes yt-dlp, which needs no additional container; it obtains audio
   from its supported sources, not Spotify, and may find a video, live version or
   lower-quality recording. Review matches and quality before using it broadly.
   Use sources you are authorised to download from.
9. For Soulseek, configure the checked-in slskd service using the section below.
   Do not assume Lidarr can fill playlist gaps: Aurral's current Lidarr plugin
   handles full album requests only.
10. Import a second small playlist containing missing tracks after choosing the
    source. Verify completion, tagging and deduplication before importing the rest.
    Enable scheduled Spotify sync only for playlists that should keep following
    Spotify; leave initial copies unscheduled.

The Lidarr plugin is optional and unnecessary for the initial playlist trial.
Existing album management continues in Lidarr. Aurral can reuse those files
without an API connection or a network connection to Lidarr.

## slskd setup

slskd runs in `mediarr/compose.yaml`, sharing Gluetun's network namespace and
waiting for its health check at startup. It is pinned to upstream stable
`0.26.2` and the multi-platform image digest verified on 2026-12-10. Its process
runs as `1000:1000`, matching Aurral's worker identity. Both music libraries are
shared on Soulseek through read-only mounts:

| Host folder | slskd share |
| --- | --- |
| `/mnt/nas/othermedia/media/music` | `/shares/lidarr` |
| `/mnt/nas/othermedia/media/aurral/downloads/aurral` | `/shares/aurral` |

`SLSKD_SHARED_DIR` lists both container paths, separated by a semicolon. The
Aurral mount includes only its Library folder, not its configuration or download
staging directory. Read-only mounts prevent slskd from modifying either library.

1. Confirm the NAS is mounted, then create these directories owned by
   `1000:1000` (do not recursively change existing media ownership):
   - `/mnt/docker-data/mediarr/slskd-config`
   - `/mnt/nas/othermedia/downloads/slskd`
2. Set the following secrets in the **mediarr** Komodo stack environment:
   - `SLSKD_SLSK_USERNAME` and `SLSKD_SLSK_PASSWORD`: Soulseek account credentials.
     Use a separate account if another Soulseek client must remain connected.
   - `SLSKD_USERNAME` and `SLSKD_PASSWORD`: unique slskd UI credentials, separate
     from the Soulseek account. Do not use the upstream default password.
   - `SLSKD_API_KEY`: a random 16–255 character key; a 64-character hex value is
     suitable. Supply only the key, without a role prefix. Compose grants it
     the `Administrator` role required for Aurral's slskd download integration.
     Enter the same raw key in Aurral.
3. In Gluetun's existing private `mediarr/.env` configuration, append `5030` to
   `FIREWALL_INPUT_PORTS`, preserving every existing entry. If unset, allow
   `8112,58846,9696,8191,5030` for the existing co-located applications and slskd.
   These are incoming ports on the container's regular interfaces, not ports
   forwarded through the VPN. Do not add 5030 to `FIREWALL_VPN_INPUT_PORTS`.
4. Validate both stacks without rendering secrets:
   `docker compose -f mediarr/compose.yaml config --quiet` and
   `docker compose -f streaming/compose.yaml config --quiet`, with their required
   environment variables available. Coordinate the deployment through Komodo:
   recreating Gluetun changes the namespace used by Deluge, Prowlarr and
   FlareSolverr, so recreate those dependants with it. Then start slskd and
   recreate Aurral to add its download mount.
5. Open `http://applications.hs.74services.net:5030` over Headscale, sign in and
   verify Soulseek login. The UI/API is bound only to `100.96.0.6`; there is no
   public Traefik route. Remote configuration and file management stay disabled.
   Do not override the environment-managed credentials or paths in
   `/mnt/docker-data/mediarr/slskd-config/slskd.yml`, which takes precedence.
   Ensure any existing `shares.directories` setting in that file is removed or
   matches `/shares/lidarr` and `/shares/aurral`. For an existing deployment,
   confirm both host library folders exist and are readable by `1000:1000`,
   then recreate only slskd through Komodo to apply the added mounts/environment.
   In the slskd UI, rescan shares and confirm both folders have indexed files.
   Rescan after library changes if the share index has not refreshed. Uploads
   start when another user requests a shared file; a nonzero index does not
   guarantee immediate upload activity. Verify browsing and a requested transfer
   from a separate Soulseek account before treating uploading as confirmed.
6. In Aurral **Settings > Downloads > slskd**, enable slskd, use Server URL
   `http://slskd:5030` and the raw API key, then select **Test connection**.
   Gluetun and Aurral share the dedicated external `slskd` network and resolve
   each other by their service names. Create this network once before deployment
   with `docker network create slskd`. Both containers mount the same host download directory at
   `/downloads/slskd`; no remote path mapping is needed. slskd stores completed
   files there and creates its default incomplete directory under `/app`.
   Keep Aurral's Library at `/data/downloads/aurral`; Aurral moves completed downloads
   into that library.
7. Test one authorised download. Confirm completion, import, playback, ownership
   `1000:1000` and removal of the imported file from the download directory.
   Verify unauthenticated API access fails, UI login works, and settings survive
   a restart. Verify slskd's outbound traffic uses the VPN and stops when the
   tunnel is unavailable. Check the other VPN dependants still work.

No host Soulseek peer port is published. For full peer reachability, the VPN
provider must support an additional forwarded TCP port. Configure that port as
slskd's `SLSKD_SLSK_LISTEN_PORT` and allow it in Gluetun's
`FIREWALL_VPN_INPUT_PORTS`, preserving any Deluge forwarding. Do not reuse the same
forwarded port for both clients. Without forwarding, connections to peers that
also lack incoming connectivity may fail. Provider support and dynamic port
assignment must be checked on the deployed VPN before relying on this source.

Back up slskd's `/app` consistently and treat the backup as secret-bearing.
To remove this integration, stop slskd, remove its service, Gluetun's `slskd`
network membership and Headscale port 5030, and Aurral's download mount; disable the source in
Aurral and remove only 5030 from Gluetun's input-port list. Recreate the affected
VPN dependants together. Retain configuration and download directories for
recovery; no persistent data needs to be deleted.

## Validation and acceptance

- [ ] `docker compose -f streaming/compose.yaml config --quiet` succeeds with
  required Komodo variables available; do not print the rendered environment.
- [ ] Confirm the selected image's health check, if provided, and check startup
  logs for errors without sharing tokens. Add no speculative health endpoint.
- [ ] Aurral's host port is bound only to `100.96.0.6`; intended Headscale clients
  can open `http://applications.hs.74services.net:3001`.
- [ ] `https://music.74services.net` serves Aurral, including its `/rest` API;
  unauthenticated clients cannot browse or stream the library.
- [ ] Navidrome has no Traefik route, Traefik network membership or host port.
- [ ] Aurral storage checks pass; `/music` is read-only and new files belong to
  UID/GID `1000:1000`. Navidrome can read new tracks without broader permissions.
- [ ] Existing Navidrome users, favourites, playlists and playback still work.
- [ ] Imported playlist count, track order and versions match the test playlist;
  missing and unmatched tracks are understood rather than silently accepted.
- [ ] Tempus authenticates to Aurral, streams the playlist, downloads it for
  offline use and plays offline. Existing Navidrome cache is kept separate.
- [ ] Restarting Aurral retains its settings, Spotify connection and playlists.
- [ ] If scheduled sync is enabled, add/remove one Spotify entry and verify the
  playlist updates while removed audio files remain on disk.

Navidrome assigns imported M3U playlists to its first administrator and initially
keeps them private. If Tempus uses another account, make the intended playlists
public in Navidrome. Manage imported playlist membership in Aurral; test client
editing separately before relying on it because future file imports can replace
edits. Removing an Aurral playlist can leave an empty playlist in Navidrome that
needs manual removal.

## Backup and rollback

Back up Aurral's `/config` while stopped (or using a supported consistent backup),
alongside the music folder and its playlist files. Continue existing Lidarr and
Navidrome backups. Keep a pre-upgrade Aurral database copy with the matching image
reference; do not run an older image against a migrated database blindly.

To roll back the trial, restore Navidrome's `traefik` network membership and
`music.74services.net` router/dashboard labels from the pre-cutover revision,
remove Aurral's route, and redeploy both services together. Switch Tempus back to
its original Navidrome account and resync. To remove the integration too,
stop Aurral, remove its service and the new Navidrome mount,
remove only the added Aurral library in Navidrome, and recreate Navidrome with its
original Compose configuration. Manually remove imported trial playlists if they
remain. Keep the new host directories for recovery; do not delete persistent
files. Restore the pre-change Navidrome backup if its metadata needs recovery,
noting that this loses listening changes made after that backup.

## Upstream references

Reviewed 2026-12-08; recheck against the chosen release before deployment.

- [Docker setup](https://docs.aurral.org/getting-started/docker/)
- [Filesystem and mounts](https://docs.aurral.org/getting-started/storage/)
- [Playlist imports](https://docs.aurral.org/using/playlist-imports/)
- [Navidrome and Subsonic](https://docs.aurral.org/integrations/navidrome/)
- [Lidarr integration](https://docs.aurral.org/integrations/lidarr/)
- [Pinned release notes](https://github.com/lklynet/aurral/releases/tag/v3.3.0)
- [Aurral slskd integration](https://docs.aurral.org/integrations/slskd/)
- [slskd Docker setup](https://github.com/slskd/slskd/blob/0.26.2/docs/docker.md)
- [slskd configuration and API keys](https://github.com/slskd/slskd/blob/0.26.2/docs/config.md)
- [slskd pinned release](https://github.com/slskd/slskd/releases/tag/0.26.2)
