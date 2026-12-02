# Code signing policy

Status: HoldPaste has applied to the SignPath Foundation open-source program. Until the application is approved, releases are not code-signed and Windows SmartScreen may show a warning (see the README for how to verify a download with its SHA-256).

Once approved, the Windows files of each release (`HoldPaste.exe` and `HoldPaste-Setup.exe`) are signed with this attribution:

> Free code signing provided by [SignPath.io](https://signpath.io), certificate by [SignPath Foundation](https://signpath.org).

## What gets signed

- Only files built by GitHub Actions from the public repository [ahoracapzy/HoldPaste](https://github.com/ahoracapzy/HoldPaste), using `.github/workflows/build.yml`, from a tagged release.
- Nothing built on a personal computer is submitted for signing.
- HoldPaste contains no proprietary code. It is released under the MIT license.

## Roles

- Committers, reviewers and approver: the project maintainer, GitHub user [ahoracapzy](https://github.com/ahoracapzy). Every signing request is approved by hand.
- Multi-factor authentication is required on the maintainer's GitHub and SignPath accounts.

## Privacy

HoldPaste does not collect or transfer any information to other networked systems, except that it checks a small signed update notice on the project's own server (or GitHub) and downloads an update only when you press **Update now**. See [PRIVACY.md](PRIVACY.md).
