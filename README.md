# Axio Analyst

Axio Analyst is a plugin for [Binary Ninja](https://binary.ninja). It lets you
ask Claude Code, Codex or Ollama Cloud about the function you are looking at, and
shows you exactly which text it takes from your binary before you ask. It only
reads: it never changes your analysis database.

**Status:** `0.9.1` is the first release. It was checked in Binary Ninja 6.1 on
macOS; older versions, Windows and Linux are not tested yet.

## What it does

- **Explains a function** or answers your question about it, in a sidebar.
- **Shows the context first.** By default that is the decompiled code (HLIL) of
  the current function, with addresses. You can add your selection, direct
  callers and callees, referenced strings and imports, and types. A size limit
  applies to all of it together, and cuts are marked.
- **Links to addresses.** Addresses from the answer that exist in your binary are
  listed below it as links. Other links in an answer do nothing, and pictures
  are never loaded.
- **Compares two providers** on the same context, one after the other.
- **Exports** a conversation as Markdown, if you choose to.

An answer is a guess by a language model. Check it against the code; the plugin
marks its findings as unverified.

## What it sends, and what it never does

When you ask, the plugin starts the provider's own command-line program on your
computer and hands it:

- your question;
- the file name of the binary, without its folder;
- the function's name, address and type, the architecture and the platform;
- the context you can see with **Build preview**.

That program sends it to its service, under your account and that service's
rules. Names and strings in the code can be sensitive, and the plugin does not
filter them. Use a provider you may use for this binary.

The plugin itself never

- sends anything before you ask, or sends the whole binary;
- renames, comments, retypes or writes anything in your database;
- reads or stores your provider's login or keys;
- keeps conversations on disk, unless you turn on **Local history**.

If you choose Ollama Cloud, it also fetches the public list of models from
`ollama.com`. That request contains nothing about you or your binary.

> **Codex may see more than this.** Claude Code is started without any tools.
> We found no option in Codex that limits what it can read, so it may be able to
> read other files on your computer and send them to its service. Axio Analyst
> turns off its shell, image and web search tools and starts it read-only, but
> that is not proof. Don't use Codex if that is a problem.
> [Details](docs/providers.md#codex)

## Install

You need Binary Ninja with its Qt6 interface, Git, and one of these programs,
already signed in: Claude Code (`claude`), Codex (`codex`) or Ollama (`ollama`).

Close Binary Ninja and clone this repository into its plugin folder. On macOS:

```sh
git clone https://github.com/umbra-ninja/analyst.git \
  "$HOME/Library/Application Support/Binary Ninja/plugins/axio_analyst"
```

[Setup](docs/development/setup.md) has the commands for Windows and Linux, and
explains updating and removing. Nothing else needs to be installed.

## First use

1. Start Binary Ninja and open a binary. The harmless
   [demo program](samples/demo/README.md) is a good first one.
2. Click inside a function and choose **Plugins > Axio Analyst > Open sidebar**.
3. Open **Settings** in the sidebar, choose a provider and a model, and choose
   **Apply**. If the program is not found, enter its full path under
   **Executables**.
4. Choose the button with the function's name below the question field, then
   **Build preview**, to read what would be sent.
5. Go back, and choose a suggested question or type your own.

While an answer is running, the send button becomes **Stop**.

If something does not work, see [troubleshooting](docs/development/troubleshooting.md).
To try the plugin without an account, use the stand-in program from the
[first release check](docs/development/first-release-check.md).

## Limits

- It looks at one function and its direct neighbours, not at the whole program.
- It has been loaded in Binary Ninja on macOS while this version was being
  prepared. This version has not been tried on Windows or Linux, or with every
  provider. [What was checked](docs/gui-verification.md)
- **Stop** ends the provider's program and what it started, as far as the system
  allows. It is not a security sandbox. On Windows this part is untested.
- Saved conversations are matched to a binary by samples of its content. Two very
  similar binaries can share one saved conversation.

The [security policy](SECURITY.md) describes the boundaries in full and says how
to report a problem privately.

## Documentation

- [All documents](docs/README.md)
- [Settings and limits](docs/development/configuration.md)
- [Providers: exact commands and errors](docs/providers.md)
- [Architecture](docs/architecture.md) and [roadmap](docs/roadmap.md)
- [Changelog](CHANGELOG.md) and [contributing](CONTRIBUTING.md)

## Maintainer and license

Maintained by **Kian (Zenco)** — [GitHub](https://github.com/notzenco) ·
[kian.pw](https://kian.pw).

Axio Analyst is independently implemented and is not affiliated with or based
on proprietary Binary Ninja Sidekick code, prompts, or data. It is available
under the [MIT License](LICENSE).
