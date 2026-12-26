<p align="center">
  <img src="assets/leelab-mark.png" alt="LeeLab" width="146">
</p>

# LeeLab

LeeLab helps Codex review personal projects using experiments from [Kyungbin’s Lab](https://dlrudqls99.github.io/).

For example, a review of `POST /orders` can use the [FAQ retry experiment](https://dlrudqls99.github.io/fde/w01-idempotent-faq-ingestion/) to check for duplicate orders.

## Install

Requires Git, Python 3.10+ and the Codex CLI. Clone this repo and run these commands from its root.

```sh
mkdir -p ~/.config/personal-living-harness
touch ~/.config/personal-living-harness/projects
if ! grep -Fxq 'github:dlrudqls99' ~/.config/personal-living-harness/projects; then
  printf '\ngithub:dlrudqls99\n' >> ~/.config/personal-living-harness/projects
fi
codex plugin marketplace add "$PWD"
codex plugin add personal-living-harness@kyungbin-lab
python3 harness.py upgrade
```

Review and trust the SessionStart hook in Codex, then start a new session. No project-specific setup is needed.

## Use

Ask Codex to review a change. For writes and retries, it can search the Lab and cite a relevant experiment. A single match includes the evidence and a link. Multiple matches show up to 12 ranked options. No match returns `SKIP`.

Try it from the LeeLab folder.

```sh
printf 'POST /orders' | python3 harness.py review --suggest --risk 'duplicate orders on retry'
```

Run `python3 harness.py upgrade` after publishing a new post. Only this command fetches the public Lab. Searches run locally and leave no record of your code or queries.

## Project scope

The hook checks local Git remotes. Every fetch and push URL must belong to `dlrudqls99`. Other owners are skipped. For a repo without a remote, add its absolute root path to `~/.config/personal-living-harness/projects`.

Run `python3 -m unittest -v` to check LeeLab.
