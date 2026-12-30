# Bami

Bami is my personal AI assistant: a fork of [Titan OS](https://github.com/thevicuka/titan-os) by Victor Ukachukwu (AGPL-3.0), renamed and extended for how I work.

Everything in `titan/` and `ui/` is Titan OS, with small hooks. My additions live in `bami_ext/`:

| File | What it adds |
|---|---|
| `facts.py` | Gives the assistant my day: morning priorities, my job-application pipeline and content drafts, plus house rules (it drafts, I send; it never answers eligibility or salary questions for me) |
| `claude_list.py` | A hand-off list: jobs Bami can't do itself get filed for my Claude Code terminal to pick up and tick off |
| `inbox.py` | Gmail digest for the daily briefing |
| `tts.py`, `kokoro_server.py` | Voice: ElevenLabs when a key is set, otherwise a free local Kokoro voice, generating the next sentence while the current one plays |

**Product decisions**

- **Human in the loop by default.** The assistant prepares; a person approves anything that sends, submits or spends.
- **Free and local first.** Paid services (like ElevenLabs) are optional upgrades, never requirements.
- **Hand-off, not dead ends.** When the assistant can't do a job, it routes it to a tool that can instead of just saying no.

Personal data (database, briefs, `.env`, models) is git-ignored and never leaves my machine.

Licence: AGPL-3.0, same as Titan OS. See [LICENSE](LICENSE).
