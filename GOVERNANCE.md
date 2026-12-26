# Governance

OboloLang is a tool for the Obolo language. The software can be copied. The language data cannot be taken over.

## Who controls the project

Two kinds of authority are kept separate.

**Language authority.** The Obolo community has ultimate authority over the language data and any trained models. That includes recordings, transcripts, consent records, Traditional Knowledge labels, word lists, and any model someone later trains from those materials. Speakers decide what is recorded and what may be searched. A keeper who runs a copy follows those decisions. A software maintainer does not outrank a speaker.

**Software stewardship.** People who maintain this repository can accept patches to the program: the recording flow, the local transcriber, search, the web interface, and the documentation of the program. They do that in the open, under the Apache License 2.0. Stewardship of the code is not ownership of the Obolo language, and it is not a right to hold the archive.

No company, university, funder, or host becomes the owner of the project by paying for development, hosting a copy, or contributing code. This project must never be controlled by a commercial entity. A company may offer a patch. It may not hold a veto over language data, appoint itself the archive, or ship a version that adds required accounts, telemetry, or a proprietary service.

Until the Obolo community names particular maintainers, the people who run a deployment are the keepers of that copy. They are accountable to the speakers whose recordings they hold.

## How decisions about data are made

Every recording carries a consent record. The archive refuses a recording that lacks explicit acknowledgement and storage consent. The statement stored with the file is the statement shipped with the software, so a client cannot swap in a weaker sentence.

These choices belong to the speaker, or to a person the speaker has authorized:

- whether the recording is stored on this machine
- whether it may be transcribed here
- whether the transcript may enter local search and chat
- whether it may later be used if the community trains a model
- whether copies may be shared outside this archive
- which Traditional Knowledge labels apply

A restricted label (secret or sacred, culturally sensitive, seasonal, women-restricted, or men-restricted) keeps the recording out of general search even if search was allowed. Deleting a recording removes the audio, the transcript, and the search entry from that machine.

A keeper does not quietly widen those choices. A request to share a recording outside the machine, to train on it, or to remove a restricted label goes back to the speaker and, where the material is communal, to the Obolo community. If there is disagreement, the community's decision stands. The software does not send the material anywhere by itself.

Backups are copies. They carry the same consent. A backup stored by someone the community did not choose is not an authorized archive.

## How decisions about models are made

This version does not train or publish a model. Whisper and the optional embedding model are general tools downloaded as software dependencies. They are not Obolo models, and a transcript they produce is a draft.

Any later decision to fine-tune, adapt, or publish a model on Obolo speech or text requires all of the following:

1. The community agrees to the training, in a way it recognizes as its own decision.
2. Only recordings whose speakers allowed future training are eligible. Restricted labels remain ineligible for a general model.
3. The community can refuse, delay, or stop the work.
4. The resulting model stays under community authority. Publishing weights, sharing them with a lab, or putting them behind an API is a separate decision. The default is that they are not published.
5. A fork cannot call a model "the Obolo community model" unless the community says it is.

A maintainer who wants to add a training script still needs that community decision before any recording is used. Adding the capability to the software is a code change. Running it on community data is not.

## How software decisions are made

Changes to the program are proposed in the open, with a description of what changes for speakers and keepers. Small fixes can be merged by a steward. Changes that affect consent, what is searchable, what leaves the machine, or what is stored are discussed before they are merged, and they are rejected if they weaken community control.

A change is out of bounds if it:

- adds telemetry or a required online account
- adds a proprietary dependency that the archive cannot run without
- uploads recordings, transcripts, or consent records
- treats the Apache license as a license for the language data
- lets a client overwrite the consent statement with a weaker one

## Forks and local deployments

Forks and local deployments are encouraged. A community should be able to run this on hardware it controls, change the interface, translate the screens, and keep its archive private.

A few conditions keep that from becoming a takeover:

- A fork should keep this governance with the code, or a stricter promise that language data stays with the speakers and the Obolo community.
- A fork should say who runs it. It should not present itself as the community archive unless the community has said so.
- Local deployments are normal, not second-class. A private copy held by a family or a language committee is a success.
- Improvements that help every deployment, such as a transcription fix or a clearer consent screen, should be offered back. Language data should not be offered back unless the speaker and the community agreed to share it.
- Someone who disagrees with a software decision may fork. They may not take the archive with them.

## Changing this document

Changes to this file are themselves governance changes. They need an open proposal and time for the community to object. A change that removes the Obolo community's ultimate authority over language data and models, or that hands control to a commercial entity, is invalid even if it is committed to a fork. People should treat that fork as a different project and should not give it recordings.
