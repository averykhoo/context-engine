---
type: Runbook
title: "Release: tag, publish, confirm, and the fresh-user install trial"
source: FRAMEWORK §7.5, §6.8
created: 2026-10-13
mode: replaced
liveness: LIVING
---

# Release

How a version reaches its users and is shown to work for a stranger. **A release is its own
session**, after the work it ships: the working session closes and pushes as
[procedures.md § Push and CI](procedures.md#push-and-ci-68) says, and its watcher reports
green. The release session then tags that pushed commit. Its tag push is still a push (asked
for, gated, watched), and the one push a session makes while open: the tag names a commit
older than the session, already on `main` and green on CI, never `HEAD`, which holds the
release session's own open stub. This file adds only what a release needs on top. The repo's
values (its version file, build and publish steps, package index, distribution name and
declared floor) are in its `CLAUDE.md`. A repo that publishes nothing keeps this file unused.

## The release session, in order

| # | Do | Why |
|---|---|---|
| 1 | The working session closes and pushes ([procedures.md § Push and CI](procedures.md#push-and-ci-68)); wait for its watcher's verdict | a tag on an unverified commit releases it |
| 2 | The release session starts as any session does ([procedures.md § Session start](procedures.md)); the owner's ask for the tag push is its permission | a tag push reaches users; it is the owner's call |
| 3 | Pick the commit: the pushed one, green on CI, on `main`, older than this session; never `HEAD` | `HEAD` holds this session's open stub, which nobody should pull yet |
| 4 | Tag, publish, confirm (below) | the version must be live before anyone is told |
| 5 | The fresh-user install trial (below), then the verifier, the evidence and the board items (§ After the trial) | a release is not done until a stranger can install and use it |
| 6 | Close the release session and push `main` as procedures.md § Push and CI says: the close carries the evidence and the working push's verdict; the tag's verdict is in the digest | the evidence reaches others closed, like any other push |

## Tag, publish, confirm

| Do | Why |
|---|---|
| Before tagging: CI is green on exactly the commit to be tagged, an older commit already on `main`, never `HEAD` | a tag on an unverified commit releases it |
| The version is new. A version already on the index is never reused, and a pushed tag is never moved | users and caches already hold what that version meant |
| Tag that commit by hash (`git tag <name> <sha>`) and push only the tag (`git push origin <name>`), with the session still open; key the watcher on the tagged commit and the tag name, and have it follow the release run through its upload step | a release run that fails at upload can look like success from the tag |
| Where the repo has a release workflow (optional) and a tag cannot be pushed from here, as from some hosted sessions: with the same permission, start it with the version and the full hash (`gh workflow run <file> --ref main -f <input>=<value> ...`, or the Actions web page) in place of the row above. It checks the commit, then waits for the owner's approval and creates the tag. The owner creates the environment it names, with a required reviewer, before its first run | the approval is in the environment, not the workflow file, and GitHub creates a missing environment with no protection |
| Where the commit's workflow files differ from those at the tip of `main`: tag by hand with the two `git` commands above, from a machine that can push a tag | GitHub is reported (not proven) to refuse a tag pushed there by a workflow's own token |
| After a tag that such a workflow made: start by hand whatever workflow publishes on a tag | a tag pushed by a job's own token starts no other workflow |
| Confirm the version is live on the index (PyPI: `https://pypi.org/pypi/<dist>/<version>/json` returns 200) | a green run is not yet a published release |

## The fresh-user install trial

Every published release, once it is live, gets a background agent that installs the published
artifact the way a stranger would. Its brief says:

- **A blank environment** at the declared floor (the oldest supported runtime); install
  `<dist>==<version>` from the index and nothing else, and record what the installer pulled in.
- **Outside the repo,** and confirm the package loads from that environment, not the checkout.
- **Only what a user has:** the index page, the README, `--help` or `help()`, docstrings and
  error messages. Run the quickstart verbatim, then a realistic first hour: the main uses, saving
  and reopening, bad input, the documented options. Reading the repo is allowed only to confirm a
  suspected bug, and is labelled.
- **Probes as files,** kept beside a report written as it goes ([fan-out.md](fan-out.md)).
- **Every finding classed** `BROKEN` (with a minimal repro), `CONFUSING / DOC GAP`, or `WORKS`.
- **Clean up:** remove the environment, confirm it is gone, delete the temp directory, and leave
  nothing running.

## After the trial

| Do | Why |
|---|---|
| Have a verifier agent (not the trial agent) re-run every `BROKEN` repro against the source; the coordinator reads its report and makes the call | an agent's report is evidence, not a finding (FRAMEWORK §6.6) |
| Put the trial in a tracked evidence doc the same hour, and file a board item for each `BROKEN` or `CONFUSING` finding | scratch is throwaway space: anything kept only there is lost (P10) |
| Fix everything `BROKEN` and release it as the next patch version | a published version cannot be repaired in place |

## Freeze a framework version

Only the engine's own repo does this; any other repo skips it. The freeze is not a release: it
makes no tag and leaves the package version alone.

| Do | Why |
|---|---|
| 1. Have the owner's word for it, recorded as their decision, after a trial of the beta on one repo whose findings are fixed or filed | it is the point after which the contract cannot change under this version |
| 2. Drop `-beta` from the `framework:` line of the kit's `contract.md`, copy that file over `docs/framework/contract.md`, and drop it from the banner of `FRAMEWORK.md` | the kit block, `CLAUDE.md` and the package version never carried it |
| 3. In `RELEASE-NOTES.md`, make the version's heading `## <version>, frozen <date> (contract sha256 <12>): ...`, with the first 12 characters of `sha256sum docs/framework/contract.md`, taken after step 2 on a file with LF line ends | the hash is what a test holds the contract to |
| 4. Add a bullet that says the version is frozen. Run the gate and commit, the task's id leading | the notes tell an adopter |
| 5. In a second commit, open that bullet's upgrade step with the first commit's hash, and list it in the kit README's Steps by pin. The step is one copy | a repo finds the step by ancestry, and a commit cannot name itself |
| 6. Push as any other push of `main`: the owner's permission, on a green gate | a push of `main` is the owner's |
| 7. From then on a contract change opens the next version: the package's major.minor, the kit block and its markers and every copy of that block, the contract's line as `<next>-beta`, the spec's banner, a new section in the notes | a frozen contract never changes |
