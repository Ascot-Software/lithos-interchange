# Security Policy

Lithos Interchange is a specification and its vocabulary. The code in this repository builds and
checks them; none of it runs in a Lithos service.

## Reporting a vulnerability

Report a flaw in the standard that could let one app read or change another's data without the
access it was granted through this repository's
[GitHub Security Advisories](https://github.com/Ascot-Software/lithos-interchange/security/advisories/new).
Do not open a public issue.

## Dependencies

`uv.lock` pins the build tools and `package-lock.json` the release tool. The Security workflow
scans both every week and on every push to `main`.
