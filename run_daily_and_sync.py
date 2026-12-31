import datetime
import os
from pathlib import Path
from subprocess import CalledProcessError, run
from sys import exit

PROJECT_ROOT = Path(__file__).parent
UV_PATH = Path.home() / ".local" / "bin" / "uv"
REPO_SSH_URL = "git@github.com:Why-Am/ai_stock_trader.git"


def main(argv: list[str] | None = None):
    env = os.environ.copy()
    env["GIT_SSH_COMMAND"] = "ssh -i ~/.ssh/github_deploy_key -o IdentitiesOnly=yes"

    try:
        # Note: pulling now probably wouldn't modify the currently running
        # script even if there are changes to it. Perhaps it should be separated.
        run(["git", "pull"], cwd=PROJECT_ROOT, env=env, check=True)

        time = datetime.datetime.now().isoformat()
        print(f"Starting run at {time}.")

        # Run as a subprocess instead of directly so it has the PROJECT_ROOT
        # working directory (but I suppose os.chroot() could work too)
        run([UV_PATH, "run", "run_daily.py"], cwd=PROJECT_ROOT, env=env, check=True)

        commit_msg = f"run ({time})"
        run(["git", "add", "."], cwd=PROJECT_ROOT, env=env, check=True)
        run(["git", "commit", "-m", commit_msg], cwd=PROJECT_ROOT, env=env, check=True)
        run(
            ["git", "push", REPO_SSH_URL, "main"],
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
