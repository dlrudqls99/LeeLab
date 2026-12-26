<p align="center">
  <img src="assets/leelab-mark.png" alt="LeeLab" width="146">
</p>

# LeeLab

LeeLab helps Codex review code using experiments from [Kyungbin’s Lab](https://dlrudqls99.github.io/).

For example, a review of `POST /orders` can use the [FAQ retry experiment](https://dlrudqls99.github.io/fde/w01-idempotent-faq-ingestion/) to check for duplicate orders.

## Install

Requires Git, Python 3.10+ and the Codex CLI. Run this command in your terminal.

```sh
codex plugin marketplace add dlrudqls99/LeeLab && codex plugin add personal-living-harness@kyungbin-lab
```

Review and trust the SessionStart hook in Codex, then start a new session. The bundled Lab index is ready for your first review.

## Use

Ask Codex to review a change. For writes and retries, it can search the Lab and cite a relevant experiment. A single match includes the evidence and a link. Multiple matches show up to 12 ranked options. No match returns `SKIP`.

To try the CLI directly, clone this repo and run the example from its root.

```sh
printf 'POST /orders' | python3 harness.py review --suggest --risk 'duplicate orders on retry'
```

From a local clone, run `python3 harness.py upgrade` to fetch the latest posts. Only this command fetches the public Lab. Searches run locally and leave no record of your code or queries.

## Updates

LeeLab works across projects without a per-project setup. The hook provides review instructions at session start.

To refresh the bundled index before a release, run `python3 harness.py upgrade` and copy the generated `recall.json` from `~/.cache/personal-living-harness/lab.git/` to `assets/`.

Run `python3 -m unittest -v` to check LeeLab.

## License

The LeeLab code is available under the [MIT License](LICENSE). Lab excerpts and the LeeLab logo are separate from the code license.
