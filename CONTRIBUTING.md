# Contributing

OboloLang is maintained so the Obolo community can keep and search its own recordings. You can help as a speaker, a keeper, a translator, or a developer. Read [GOVERNANCE.md](GOVERNANCE.md) first. Language data and software are not the same kind of contribution.

## Community members

You do not need to write code.

- Record a story, a word list, a song, or a conversation through the app, with the speaker's consent. Use a pseudonym if the speaker wants one.
- Correct a machine transcript. Obolo is not a language Whisper was built for. A human correction is the version the archive keeps.
- Tell the keepers when a Traditional Knowledge label is missing or wrong.
- Translate the screens or [docs/COMMUNITY_GUIDE.md](docs/COMMUNITY_GUIDE.md) into Obolo or Nigerian English that your community prefers.
- Report a confusing consent step. If a person cannot tell what they are agreeing to, that is a defect.

Recordings, transcripts, and consent notes belong in the local archive on the community's machine. Do not paste them into a code issue, a pull request, or a public chat. If a bug needs an example, use a fake sentence you wrote for the test, not someone's story.

## Developers

The program is Python 3.11 or newer (FastAPI) and a small React interface. Dependencies are open source. Do not add a proprietary library, a hosted API key, telemetry, or an account system.

1. Fork the repository and make a branch.
2. Keep changes focused. A recording fix and an unrelated redesign should be two contributions.
3. Preserve consent behavior. Storage consent stays mandatory. The server keeps the canonical consent statement. Restricted Traditional Knowledge labels stay out of search and chat.
4. Add or update a test in `backend/tests` when you change that behavior.
5. Open a pull request that says what a speaker or a keeper will notice.

Software contributions are licensed under the Apache License 2.0, the same license as [LICENSE](LICENSE). By submitting a patch you agree that the project may distribute it under that license. That agreement covers your code and documentation. It does not give the project any right in a recording, a transcript, or a model trained from community data. Do not submit those as part of a pull request.

If your employer might claim your patch, make sure they have agreed to the Apache License 2.0 terms before you open the request.

## Running the tests

From `backend`, with the development requirements installed:

```bash
python -m pytest
```

The tests use `WHISPER_BACKEND=fake` through the test settings. They do not download Whisper, and they do not need a language model. Keyword search is what they check. Embeddings stay off in the test settings so a missing model cache is not a failure.

For a local interface, run the API from `backend` and `npm run dev` from `frontend`. See [README.md](README.md).

## Review

A reviewer checks four things:

- The archive still stores consent with every recording.
- Nothing in the change sends archive content off the machine.
- The new dependency, if there is one, has a license a community can comply with, and the program still runs without it when the dependency is optional.
- The documentation still tells the truth about who controls the data.

A review that approves a patch does not approve a new use of anyone's recording.

## Security

This version has no login. A report about exposure on an open network is useful. Please describe the version and the setting, and leave real recordings out of the report.

## Conduct

Be direct and respectful. Speakers and elders are not training data. Correct a technical mistake in the open, and leave people's motives alone. A contributor who pressures someone to record, who copies an archive they were trusted with, or who tries to route the project under a company will be refused.
