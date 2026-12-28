# Release preparation

What has to be true before Axio Analyst `0.9.1` is released, and the commands
to do it. The version is chosen; there is no release date and no tag. Releasing
needs the owner's explicit yes.

The text for the release page is in [the release notes draft](release-notes-draft.md).

## Proved

These run without Binary Ninja, on macOS:

| What | How |
| --- | --- |
| Provider programs are started, limited, cancelled and cleaned up | Unit and integration tests with harmless local programs |
| Prompts go through stdin, never the command line | Unit tests of the provider commands |
| Pictures in an answer load nothing: web, file, share and data addresses | Native Qt tests with Binary Ninja's own Qt, without starting it |
| HTML in an answer stays plain text | Native Qt tests |
| The installer copies exactly the listed files | Contract test with a temporary folder |
| Metadata has the format the plugin manager expects | Contract test; [audit](../../plans/community-submission-audit.md) |

On October 16 an earlier state of `0.9.1` loaded in Binary Ninja 6.1 on macOS,
opened its sidebar and built context previews. See
[GUI verification](../gui-verification.md).

## Open

| What | Needed before the tag? |
| --- | --- |
| [First release check](../development/first-release-check.md) in Binary Ninja on the final commit | **Yes** |
| Owner's yes to tag and publish | **Yes** |
| Oldest supported Binary Ninja. `plugin.json` says build `4911`; that is not tested | Decide: test it, or raise it to a tested build |
| Windows and Linux. `plugin.json` lists both; this version is not tested there | Decide: test, or name it as a limit in the notes, as the draft does |
| A request with each real provider in this version | No; named as a limit in the notes |
| Codex seeing only the prompt | No; cannot be proved with its options, and is stated wherever Codex can be chosen. See [the contract](../providers.md#codex) |
| Screenshots | No; [capture plan](../../plans/capture-plan.md) |
| Entry in Binary Ninja's plugin manager | No; after the release, see [the draft](../../plans/community-submission-draft.md) |

## Before the tag

1. Finish the first release check on the commit you want to release, and keep
   its filled-in result.
2. In `CHANGELOG.md`, replace `pending release` with the date.
3. Remove the sentences that say `0.9.1` is not released: "Status" in
   `README.md`, "Supported version" in `SECURITY.md`, and the introductions of
   `CHANGELOG.md`'s `0.9.1` entry and of `release-notes-draft.md`.
4. Commit, get the commit onto `main`, and run the checks there:

   ```sh
   python3 -m unittest discover -s tests -t .
   python3 -m compileall -q __init__.py application core host providers ui tools tests
   python3 tools/runtime_manifest.py --check
   git diff --check
   ```

   This skips the tests that need Qt, and so does the check on GitHub.
5. **Required:** run those tests on the same commit, with Binary Ninja's own Qt.
   Only they prove that text from a binary or an answer loads nothing. The command
   for macOS, which opens no window:

   ```sh
   AXIO_QT_TESTS=1 QT_MAC_DISABLE_FOREGROUND_APPLICATION_TRANSFORM=1 \
   PYTHONPATH="/Applications/Binary Ninja.app/Contents/Resources/python3" \
     python3.13 -m unittest discover -s tests -t . -p "test_*_qt.py"
   ```

   It must end with `OK` and without `skipped`. Other systems are in
   [the development guide](../development/development.md#local-verification).

If only the texts from steps 2 and 3 changed after the check in Binary Ninja,
it does not need to be repeated. This shows nothing in that case:

```sh
git diff CHECKED_COMMIT HEAD -- __init__.py plugin.json application core host providers ui
```

## Tag

Run this in the repository, on `main`. Put the full commit in the first line. It
stops if the version, the branch, the working tree or the remote is not as
expected, or if the tag exists.

```sh
(
  set -eu
  commit='REPLACE_WITH_THE_FULL_COMMIT'
  version='0.9.1'

  test "$(git rev-parse HEAD)" = "$commit"
  test "$(git branch --show-current)" = 'main'
  test -z "$(git status --porcelain)"
  python3 -c 'import json, sys; sys.exit(json.load(open("plugin.json"))["version"] != sys.argv[1])' "$version"
  git remote get-url origin | grep -Eq '[:/]umbra-ninja/analyst(\.git)?$'
  git fetch origin main
  test "$(git rev-parse origin/main)" = "$commit"
  existing_tag="$(git ls-remote origin "refs/tags/v$version")"
  test -z "$existing_tag"

  git tag -a "v$version" "$commit" -m "Axio Analyst $version"
  git push origin "refs/tags/v$version"
)
```

Then create the release on GitHub from the tag `v0.9.1`, with the title
`Axio Analyst 0.9.1` and the text from the draft. If the push fails, look at the
real state first; never force-push or move a tag that is already public.

## After the release

Install it once from the release in a fresh plugin folder, and only then send
the [plugin manager entry](../../plans/community-submission-draft.md).
