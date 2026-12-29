# Release notes for 0.9.1

Text for the release page of `0.9.1`. Copy everything below the line. The steps
are in [release preparation](release-preparation.md).

---

Axio Analyst lets you ask Claude Code, Codex or Ollama Cloud about the function
you are looking at in Binary Ninja. You see the text it takes from your binary
before you ask, and it never changes your analysis database.

This is the first release.

## What you can do

- Have a function explained, or ask your own question about it.
- Read exactly what would be sent, and add callers, callees, strings, imports,
  types or your selection if you want to.
- Click an address below an answer to go there.
- Compare the answers of two providers.
- Stop an answer at any time, and export a conversation as Markdown.

## Good to know

- **Your text goes to the provider you choose**, through its own program and your
  account there. The plugin never reads your login or keys.
- **Codex may be able to read other files on your computer** and send them to its
  service. The plugin cannot prevent that. Claude Code is started without tools.
- **Answers can be wrong.** Check them against the code.
- Links and pictures in an answer do nothing. Pictures are never loaded.
- Conversations are kept in memory only, unless you turn on local history.

## Requirements

- Binary Ninja with its Qt6 interface.
- One of these programs, signed in: Claude Code, Codex or Ollama.

This version was checked in Binary Ninja 6.1 on macOS, with a stand-in program
in place of a provider. It has not been tried on Windows or Linux, with an older
Binary Ninja, or with each real provider. Please tell us if something does not
work there.

## Install

Close Binary Ninja, then on macOS:

```sh
git clone --branch v0.9.1 https://github.com/umbra-ninja/analyst.git \
  "$HOME/Library/Application Support/Binary Ninja/plugins/axio_analyst"
```

For Windows and Linux, see the
[setup guide](https://github.com/umbra-ninja/analyst/blob/v0.9.1/docs/development/setup.md).
Then start Binary Ninja, open a binary, click inside a function and choose
**Plugins > Axio Analyst > Open sidebar**.

## More

- [What it sends, first use and limits](https://github.com/umbra-ninja/analyst/blob/v0.9.1/README.md)
- [All changes](https://github.com/umbra-ninja/analyst/blob/v0.9.1/CHANGELOG.md)
- [Security, and how to report a problem privately](https://github.com/umbra-ninja/analyst/blob/v0.9.1/SECURITY.md)
