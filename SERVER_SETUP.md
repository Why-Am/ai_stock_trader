# Server Setup

## SSH Deploy Key

A **Deploy Key** is an SSH key scoped to a single repository, minimizing blast radius if the server is compromised.

1. **Generate a dedicated key** (with no passphrase for unattended scripts):
   ```bash
   ssh-keygen -t ed25519 -f ~/.ssh/github_deploy_key -N ""
   ```
2. **Add the public key to GitHub:**
   Go to your repo's **Settings > Deploy keys > Add deploy key**, paste `~/.ssh/github_deploy_key.pub`, and check **Allow write access**.
3. **Push from your bash script** using `GIT_SSH_COMMAND` so it doesn't interfere with your default SSH keys:
   ```bash
   #!/usr/bin/env bash
   set -euo pipefail

   export GIT_SSH_COMMAND="ssh -i ~/.ssh/github_deploy_key -o IdentitiesOnly=yes"

   git add .
   git commit -m "Automated update" || true
   git push git@github.com:USERNAME/REPO.git main
   ```

## Systemd Timers

Put the files in `systemd/` in `~/.config/systemd/user/`.

Start the timer:

```
systemctl --user daemon-reload
systemctl --user enable --now ai_stock_trader_daily_run.timer
```

Check upcoming run times:

```
systemctl list-timers --all
```

View logs:

```
journalctl -u ai_stock_trader_daily_run.service
```