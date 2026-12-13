# Streaming stack

## Meilisearch database upgrades

Meilisearch can reject a database created by a different engine version. For
example, a 1.59.0 database requires migration before it can run with 1.60.1.
The Compose setting `MEILI_UPGRADE_DB` defaults to `false` and uses Meilisearch's
native variable name. Keep automatic migrations off during normal use.

For a planned upgrade through Komodo:

1. Confirm the actual deployed image and repository revision. The image in the
   checked-in Compose file may differ from an image selected by another update
   mechanism. Select a reviewed target version and immutable digest before
   migrating. Preserve the previous image reference for recovery.
2. Stop only the `meilisearch` service and confirm it stays stopped. Back up the
   entire `/mnt/docker-data/streaming/meilisearch-data` directory while stopped
   to a separate backup location, preserving ownership and permissions. Verify
   the backup completed and there is enough free space for migration. Keep the
   backup outside the live data directory and protect it as sensitive data.
3. With this Compose revision deployed, set **`MEILI_UPGRADE_DB=true`** in
   the streaming Komodo stack environment, then recreate only Meilisearch using
   the chosen target image. A plain container restart does not apply environment
   changes. This migrates the existing database in place; do not delete it.
4. Monitor startup and the `UpgradeDatabase` task through the authenticated
   Meilisearch API. Require successful task completion and test Jellyfin search;
   merely starting or accepting health requests does not prove migration success.
   Do not paste the master key into logs or shell commands shared for debugging.
5. Set `MEILI_UPGRADE_DB=false` again and recreate only Meilisearch after
   successful migration. Keep the backup until search and indexing are verified.

Do not simply start an older image against the upgraded database. For a full
rollback, stop Meilisearch, preserve the failed/upgraded directory separately,
restore the consistent pre-upgrade backup at the original path, and use the
matching original image. Confirm exact backup/restore paths before replacing
any data. If the supported in-place migration fails, follow upstream's
dump/export-and-import procedure using the appropriate engine versions.

Repository validation covers Compose syntax and the opt-in environment setting;
it does not run a migration against production data.

Reference: [Meilisearch update and migration guide](https://www.meilisearch.com/docs/resources/migration/updating).
