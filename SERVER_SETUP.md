# Server Setup

## Setup GitHub Auth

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

## Setup Daily Run

1. Make a .env file with `FINNHUB_API_KEY` and `OPENROUTER_API_KEY` in the project root

1. Copy `run_daily_and_sync.sh` (note `.sh`) to `/usr/local/bin/`

1. Copy the files in `systemd/` to `~/.config/systemd/user/`.

1. Start the timer:

```
systemctl --user daemon-reload
systemctl --user enable --now ai_stock_trader_daily_run.timer
```

## Helpful commands

Check upcoming run times:

```
systemctl --user list-timers --all
```

Manually run:

```
systemctl --user start ai_stock_trader_daily_run.service
```

Check status:

```
systemctl --user status ai_stock_trader_daily_run.service
```