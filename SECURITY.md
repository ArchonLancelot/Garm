# Security Policy

## Reporting a vulnerability

Please report security issues privately through GitHub's private
vulnerability reporting for this repository (Security tab -> Report a
vulnerability), rather than opening a public issue.

Include what you found, how to reproduce it, and the version affected.
You will get an acknowledgement, and fixes will be credited in the
release notes unless you ask otherwise.

## Scope

Garm runs locally: no account, no server, no telemetry. The relevant
surface is the local package, its MCP server, and the files it reads
and writes on your machine. Dossier content is treated as data, not
instructions; `garm check` does not execute dossier-declared commands
unless you pass `--run-commands` explicitly.

## Supported versions

Only the latest release on PyPI receives security fixes.
