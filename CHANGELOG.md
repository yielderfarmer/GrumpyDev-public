# Changelog

## 0.3.1

- Promotes the beta.3 installer, Claude Code hooks, Paco persona and visual pet to the stable release.
- Links directly to both stable downloads and keeps the release history available.
- Retry transient HTTP 429 and 5xx responses in persona evaluation. Report recognized provider error types and codes.
- Show a case-by-case summary in GitHub Actions, with optional comparison to a previous run.
- Schedule weekly dependency update PRs for GitHub Actions, Pillow, Ruff and the Claude Code test runner.

## 0.3.1-beta.3

- Validate the native pet manifest and all 57 atlas frames in CI.
- Reduce the bundled WebP size with high-quality encoding and preserve its alpha channel. Regenerate the repository preview from the shipped atlas.
- Build both portable ZIPs and SHA-256 checksums automatically on version tag pushes.
- Harden the Windows installer and make Claude Code's mood and tone hooks work without a fixed Python command.
- Add an optional multi-provider persona evaluator and tone-filtered example exports.
- Reduce idle pet redraws and align tool failure moods across the animated band and status line.

## 0.3.1-beta.2

- Includes the lossless native Paco atlas, its manifest, an animated preview and a downloadable native pet ZIP.

## 0.3.1-beta.1

- Uses the same burnout defaults in the skill, output style, plugin settings, installer and project adapters. Gentler settings and serious mode are still available.
- Restores the original bluntness setting and combines both sets of persona scenarios into one 42-case evaluation suite.

## 0.3.0
- One Paco persona source with generated instructions for the skill, output style, installer and project adapters.
- An opt-in burnout profile with stronger profanity, contextual roasting and Castilian Spanish, Irish and Scottish language guidance.
- Retains the Claude Code animated pet and tone settings, with the custom name from main available in the standalone pet and status line.
- Behavioural reasoning and philosophical modules inspired by Dostoevsky and Kafka.
- 54 approved examples and two rejected Claude regression examples.
- Adds native pet integration notes. The 0.3.0 candidate shipped the persona and integration instructions.
- Includes structural checks and 22 persona scenarios for interactive evaluation.

## 0.2.0
- Burnout profile and 32 approved examples.

## 0.1.0
- Initial portable persona and 25 approved examples.
