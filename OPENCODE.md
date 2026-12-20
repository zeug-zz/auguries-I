# OpenCode and Ableton MCP

## Recorded configuration

The checked-in project configuration pins:

- OpenCode plugin: `opencode-gpt-live@0.3.0`
- Ableton MCP package: `ableton-studio-mcp@2.6.1`, launched with `uvx`

These are project configuration pins, not a report of independently observed
installed package versions. The project file does not establish the active
OpenCode model or effective permission scope. Both remain **unverified**;
neither is inferred from the authoring session. Therefore this edition makes
no complete-reproducibility claim for the conductor environment.

## Safe local setup

1. Install OpenCode and `uv` using the official distribution channels for the
   local machine. No credentials or machine-specific configuration belongs in
   this edition.
2. Copy `opencode.example.json` to a local `opencode.json` and review it before
   use. It uses `uvx` from `PATH` and preserves the documented project pins.
3. If performing offline, first populate a local `uv` cache from an authorized
   source. The original project configuration used offline mode and a
   machine-local cache, neither of which is included or published here.
4. Configure only the minimum permissions needed for the conductor and
   inspect the effective permissions in the local OpenCode environment. This
   guide does not prescribe or claim a permission profile.
5. Enable and use the Ableton MCP server only when a compatible Live setup is
   intentionally available. Its project pin does not establish that the
   package is installed, that Live is running, or that the Remote Script
   version matches.

Minimum conductor capabilities are limited to the approved project files,
conductor instructions, and the specifically required Ableton MCP actions for
the performance. Development capabilities such as arbitrary shell execution,
repository-wide writes, test/build tools, or unrelated integrations are
optional and are not required for conducting. Keep local permissions as
narrow as the available controls allow; do not weaken set identity, allowlist,
isolation, or safety checks.

For any complete reproducibility record, separately verify the active model,
effective permissions, plugin version, and actual MCP package version from
authorized non-secret local sources. Never publish credentials or local
machine paths.
