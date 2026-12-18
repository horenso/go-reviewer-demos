# Publishing features and fixes

Unless the user requests a different workflow, publish completed features and fixes directly to `main` in this repository. No separate pull request or reminder is needed.

1. Run `python3 -m unittest discover` and check the changed behavior. For Pages changes, serve the repository with `python3 -m http.server 8792 --bind 127.0.0.1` and run `python3 check_play.py http://127.0.0.1:8792/ cpu` in another terminal. Resolve failures before publishing.
2. Commit only the requested changes. Fetch `origin main` and inspect the outgoing commits. Preserve unrelated work. If main advanced, integrate it safely and retest. Never force-push.
3. Push with `git push origin HEAD:main` and verify the remote SHA. GitHub Pages automatically publishes from main.
4. Check the GitHub Actions “pages build and deployment” run for the pushed SHA through completion. Verify the affected behavior at https://horenso.github.io/go-reviewer-demos/ when accessible. Report the commit, test results, deployment status and any verification limits.
