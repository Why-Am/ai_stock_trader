import datetime
import os
from pathlib import Path
from subprocess import CalledProcessError, run
from sys import exit

from run_daily import daily_run

PROJECT_ROOT = Path(__file__).parent


def main(argv: list[str] | None = None):
    env = os.environ.copy()
    env["GIT_SSH_COMMAND"] = "ssh -i ~/.ssh/github_deploy_key -o IdentitiesOnly=yes"

    try:
        run(["git", "pull"], cwd=PROJECT_ROOT, env=env, check=True)
    except (CalledProcessError, FileNotFoundError) as e:
        exit(f"Error: {e}")

    time = datetime.datetime.now().isoformat()
    print(f"Starting run at {time}.")
    daily_run_exit = daily_run(argv)
    print(f"Daily run exited with code {daily_run_exit}")

    commit_msg = f"errored run ({time})" if daily_run_exit != 0 else f"run ({time})"

    try:
        run(["git", "add", "."], cwd=PROJECT_ROOT, env=env, check=True)
        run(["git", "commit", "-m", commit_msg], cwd=PROJECT_ROOT, env=env, check=True)
        run(
            ["git", "push", "git@github.com:Why-Am/ai_stock_trader.git", "main"],
            cwd=PROJECT_ROOT,
            env=env,
            check=True,
        )
    except (CalledProcessError, FileNotFoundError) as e:
        exit(f"Error: {e}")

    print("Finished run.")
    print()


if __name__ == "__main__":
    main()
