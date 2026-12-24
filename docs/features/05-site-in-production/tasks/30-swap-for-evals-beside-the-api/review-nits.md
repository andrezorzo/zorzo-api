# Review nits: F05-T30

Nits from the review rounds, not fixed in the task, for a later cleanup task.

| File | Problem | Suggested fix |
| --- | --- | --- |
| `infra/swap.sh` | The "already right" check is the file being active at the right size; it doesn't check the mode or owner, so a swap file made `0644` by hand (or restored from a backup) is kept, and the swapped-out pages of the API and the eval runs would be readable by any local user. Only root can make such a file, so no lower-trust principal reaches it (code-review high, round 1; the security step agreed). | Count the file right only when `stat -c '%a %U'` is `600 root` too, or `chmod 0600` and `chown root:root` it on every run. |
