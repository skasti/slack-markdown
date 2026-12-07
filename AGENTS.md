# Agent guidance

Read README.md before changing this repository. This is an intentionally small single-user experiment, not a production Slack app.

- Keep the original message target and ownership checks explicit.
- Never commit, log or request real Slack tokens.
- Never silently fall back to posting or deleting messages when an update fails.
- Keep experiment logic independent of Slack so it can be unit tested.
- Run `python -m unittest -v` after changes. Report separately whether live Slack integration was tested.
- Do not expand into a Markdown parser or multi-user OAuth until in-place rendering has been verified and the user requests it.
