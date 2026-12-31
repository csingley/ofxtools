# Notes for coding agents

Read `docs/contributing.rst` first. Its rules apply to your work, and its
section on AI coding assistants applies to the person you work for.

- **Follow the OFX spec.** Where files break it, fail with a clear error and
  give callers a way to override, such as `encoding=`, rather than guessing.
  The specs are on the FDX OFX Work Group page:
  https://financialdataexchange.org/about-fdx/ofx-work-group/
- **Run every check in `docs/contributing.rst` before pushing.** Write new
  tests in pytest style.
- **One pull request does one thing.** Add a `CHANGELOG.md` entry if users
  would notice the change.
- **Write the description for the maintainer:** what changed, why, and what
  you ran and didn't run. Check that it matches the code, and preview it as
  GitHub renders it. Character references and markup in prose render as
  characters.
- **Don't post anything on GitHub** (pull requests, comments, replies to
  review) unless the person you work for has read it and asked you to.
