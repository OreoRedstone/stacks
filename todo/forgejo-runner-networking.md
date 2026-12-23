# Forgejo Runner checkout networking

## Finding

The runner's control-plane URL and the URL used by job containers are separate
reachability requirements. The runner registers and polls Forgejo using its
`server.connections.*.url`; `actions/checkout` runs in a job container and must
reach the repository URL supplied by Forgejo. Forgejo now uses its public
`ROOT_URL` (`https://forgejo.74services.net`), while the runner's control-plane
URL remains internal. Thus a runner can successfully contact Forgejo while a
job container still cannot clone the repository.

## Recommended Compose fix

The runner currently creates job containers through the host Docker daemon and
attaches them to `forgejo-actions`. Since the canonical URL is HTTPS and TLS
terminates upstream of Traefik, a direct DNS alias to the Forgejo container
cannot serve that URL. Confirm job containers can reach the public ingress and
complete checkout; if not, configure a private HTTPS route that presents a
certificate valid for `forgejo.74services.net`. The `container.network` option
selects the network for runner-created containers; with a separate DinD daemon,
the required route would need to exist in that separate daemon's network too.

Mount the host Docker socket only into the runner service, keep
`container.docker_host: "-"`, `container.privileged: false`, and
`container.valid_volumes: []`. This lets the runner create job containers
without mounting the Docker socket into the workflow containers. Restrict the
runner scope to repositories whose workflow authors are trusted. A separate
runner VM remains the stronger isolation boundary.

## Sources

- [Forgejo Runner installation with Docker](https://forgejo.org/docs/v17.0/admin/actions/installation/docker/): official Compose runner setup and use of a Docker daemon.
- [Forgejo Actions: using Docker](https://forgejo.org/docs/v17.0/admin/actions/docker-access/): explains which daemon runs job containers, how `container.docker_host` controls socket exposure, and the risks of exposing the host daemon to workflows.
- [Forgejo Runner configuration](https://forgejo.org/docs/v17.0/admin/actions/configuration/): documents labels and container execution modes.
- [Forgejo configuration cheat sheet](https://forgejo.org/docs/v17.0/admin/config-cheat-sheet/): defines `server.ROOT_URL` as the public URL.
- [Docker Compose networking](https://docs.docker.com/compose/how-tos/networking/): services on a Compose network resolve by service name; custom aliases are network-scoped.
- [Docker Compose network aliases](https://docs.docker.com/reference/compose-file/services/#aliases): a network alias provides an additional DNS name for a service on that network.
