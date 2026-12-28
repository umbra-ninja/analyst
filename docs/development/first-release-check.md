# First release check

One short check in Binary Ninja before `0.9.1` is released. It takes about
15 minutes on a Mac. You need no account, and nothing is sent to a provider: a
small [stand-in program](../../samples/stand-in/stand_in.py) answers with
made-up text instead. The [long manual plan](manual-verification.md) stays the
thorough version.

Write **yes** or **no** next to each "You should see". If something differs,
note what you saw and go on, unless the step says stop.

## 1. Prepare (3 minutes)

Quit Binary Ninja. In Terminal, go to the folder of this repository and run:

```sh
git rev-parse HEAD
plugins="$HOME/Library/Application Support/Binary Ninja/plugins"
ls "$plugins"
```

Write down the commit. If the list already shows `axio_analyst`, put that copy
aside first:

```sh
mv "$plugins/axio_analyst" "$HOME/axio_analyst-before-check"
```

Then build the harmless demo and install the plugin:

```sh
./samples/demo/build.sh
python3 tools/plugin_dev.py install --plugins-dir "$plugins"
echo "$PWD/samples/stand-in/stand_in.py"
```

**You should see** `Axio Analyst is current` near the end. The last line is the
path of the stand-in; copy it for step 3. Stop if the install reports a
difference. Keep this Terminal window open.

## 2. The sidebar loads (1 minute)

```sh
open -a "Binary Ninja" samples/demo/build/axio_analyst_demo
```

Wait for the analysis, click inside the function `main` (or `_main`), then
choose **Plugins > Axio Analyst > Open sidebar**.

**You should see**

- the sidebar with the name and address of `main` and four suggested questions;
- `Axio Analyst v0.9.1: plugin registration complete.` in Binary Ninja's log,
  and no error from Axio Analyst.

Stop if the sidebar does not open, and keep the text from the log.

## 3. Choose the stand-in (2 minutes)

In the sidebar, open **Settings** (the button with two sliders, top right).

1. Write down the provider, and the text next to **Claude Code** under
   **Executables**. You put both back in step 8.
2. Set **Provider** to **Claude Code**. While Ollama Cloud is selected, the
   sidebar fetches its public model list from the internet; that request says
   nothing about you or the binary.
3. Under **Executables**, replace the text next to **Claude Code** with the
   path from step 1.
4. Under **Local history**, leave **Restore conversations for this binary** off.
   If it was on, write that down and turn it off.
5. Choose **Apply**, then go back with the arrow.

**You should see** `Settings saved.`

Do not send a question before this step is done. Until then, a question would
go to the real provider.

## 4. Preview what would be sent (1 minute)

Choose the button with the function's name below the question field, then
**Build preview**.

**You should see** the code of `main`, one address per line, a count of items
and characters, and no folder names from your computer. Go back with the arrow.

## 5. One answer, one address, three pictures (3 minutes)

Choose **Explain what this function does**. The answer takes about 20 seconds.
While it arrives you see plain text, including the picture addresses; that is
intended.

**You should see**, when it is finished

- **This is made-up text from the stand-in program.** at the top;
- `[picture not loaded: local file]`, `[picture not loaded: data address]` and
  `[picture not loaded: web address]`;
- **no red square anywhere**. A red square means a picture was loaded: do not
  release;
- a last line with one address as a link and `1 unresolved`.

Click the address in that last line. **You should see** Binary Ninja move to it.

Click the words **ordinary link** in the answer. **You should see** plain text,
and nothing happens: no browser and no other window.

## 6. Cancel in the middle (1 minute)

Type any question and press the keys shown next to the send arrow, `⌘↵`
(Command and Return). When text arrives, choose the button where the arrow was;
it is now **Stop**.

**You should see** the question sent by the keys. After **Stop**, the text stops
within about five seconds, the part that had arrived is still there with
*Request cancelled.* below it, and the send arrow is back.

## 7. Restart (2 minutes)

Quit Binary Ninja. Open the demo again with the command from step 2, click
inside `main` and open the sidebar.

**You should see** the four suggested questions and no old conversation, because
local history is off. **Settings > Executables** still has the stand-in's path.

## 8. Put things back and remove the plugin (2 minutes)

1. In **Settings**, put back what you wrote down in step 3. The original text
   next to **Claude Code** is `claude`. Choose **Apply**. This matters: Binary
   Ninja keeps these settings after the plugin is gone.
2. Quit Binary Ninja. If it asks to save the demo, choose not to.
3. In the Terminal window, run:

   ```sh
   rm -r "$HOME/Library/Application Support/Binary Ninja/plugins/axio_analyst"
   ```

4. Open Binary Ninja again.

**You should see** no **Axio Analyst** in the Plugins menu or the sidebar, and no
error about it in the log.

If you put an older copy aside in step 1, move it back while Binary Ninja is
closed:

```sh
mv "$HOME/axio_analyst-before-check" \
  "$HOME/Library/Application Support/Binary Ninja/plugins/axio_analyst"
```

## Result

Copy this, fill it in and keep it with the release:

```text
Date:
Commit:
Binary Ninja version:
macOS version:
1 install is current:
2 sidebar loads, log is clean:
4 preview shows the code and no folder names:
5 answer appears:
5 no red square, three "picture not loaded":
5 address moves Binary Ninja:
5 ordinary link does nothing:
6 the keys send the question:
6 cancel keeps the partial text:
7 settings kept, no old conversation:
8 plugin gone after removal:
Anything unexpected:
```

This check does not cover a real provider, Windows, Linux, saved conversations
or comparing two providers.
