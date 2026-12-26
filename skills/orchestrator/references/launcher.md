# The launcher

The orchestrator starts, resumes, finds, lists, focuses, stops and removes
its implementers with `scripts/launcher.py` in this skill's directory. An
implementer is a `crew:project-lead` session in its own git worktree. It
waits for a goal that the orchestrator sends as a cross-session message. This
file owns the subcommands, their arguments, the start output and the exit
codes. One more caller exists: the watcher of a delivered run starts each
window session with `window` (see "window").

Run the script from the plugin with `python3 <skill dir>/scripts/launcher.py`.
It needs Python 3.9 or newer and no package. On iTerm2 it runs
`scripts/iterm2-tabs.py` with `uv run --with iterm2`. On Herdr it runs `hc`,
and `herdr-app` when the machine has it.

The launcher writes no record file. The orchestrator stores the start
output, unchanged, as the item's `launch` object.
`orchestrator-record.md`, beside this file, owns the record and its command
line.

## Terminals

The launcher supports iTerm2, tmux and Herdr. It takes the first rule that
holds:

1. `--terminal iterm2`, `--terminal tmux` or `--terminal herdr`.
2. `$TMUX` is set: tmux. A tmux inside Herdr uses tmux.
3. `$TERM_PROGRAM` is `iTerm.app`, or `$ITERM_SESSION_ID` is set: iterm2.
4. `$__CFBundleIdentifier` is `dev.herdr.app`: herdr.
5. `$HC_TERMINAL_ID` is set: herdr. A terminal of herdr-core with no Herdr
   window sets it.
6. Otherwise the command exits 4.

`groups` and `find` take `--terminal` too, so rule 1 holds for them. With no
flag they use rules 2 to 6.

## Herdr

Herdr is a macOS terminal app. herdr-core holds its terminals, and it also
runs on Linux with no app. Two programs control them. `herdr-app` controls
the window: spaces, tabs and focus. `hc` controls the terminals: keys, text
and the state of each one. The launcher finds each one on `PATH`, and else in
`~/.local/bin`. With `hc` and no `herdr-app`, see "Without `herdr-app`". Every
other text of this section that names `herdr-app` holds only with `herdr-app`.

| Launcher term | On Herdr |
|---|---|
| tab | one Herdr tab with one terminal. Its handle is `herdr:<terminal address>`, such as `herdr:t9` or `herdr:t1j`. The address is the letter `t`, then one or more letters and digits |
| group | a Herdr space |

**The tab.** `start` and `resume` run `herdr-app do tab.new` with the space,
the session name as the tab name, the worktree as the folder, and `--focus
false`. The argv is `["/bin/sh", "-c", <command>]`, where `<command>` is the
command of the tmux path. `tab.new` has no environment argument. The tab
gets its environment from the Herdr core, not from the launcher. So no
`CLAUDECODE` or `CLAUDE_CODE_*` variable of the caller reaches it. The one
variable that the launcher sets is `CREW_RECORD_ROOT`, in the command itself
(see "The record root").

**The space.** With `--group <name>`, the tab goes into the first space of
that name, in `herdr-app ls` order. With no such space, `do space.new` makes
it without focus, with `--tab` set to the session name. Its first tab is the
implementer's. With no `--group`,
the tab goes into the space of the caller: the `herdr.space` label that `hc get
$HC_TERMINAL_ID --json` gives. With neither, the command exits 2.
`--group-color` has no Herdr equivalent. The launcher ignores it and prints one
line on stderr that says so.

**Limits.**

- The Herdr window must run for `start`, `resume`, `groups`, `focus` and
  `stop`. A window that does not answer exits 6. Only a `herdr-app` error that
  names "no Herdr window" means that. Any other `herdr-app` failure, such as a
  usage error, exits 6 with its own text. `find` needs only `hc`.
- A `herdr-app` timeout during `tab.new` or `space.new` exits 6. The tab may
  have opened. The line says so, and the caller runs `find` for the session
  before a retry. The worktree stays.
- A Herdr space has no color.
- `focus` shows the tab in Herdr. It does not raise the macOS window.
- The shell of a Herdr terminal stays open after `claude` ends. So `stop`
  closes the tab.
- The tab takes its environment from the Herdr core. See "The tab", above.
- A handle after a restart. The Herdr core keeps a terminal address. After a
  crash or a reboot, a lost terminal gets a shell in its last folder with the
  same address, and its original command does not run again. So after a
  restart the old handle can name a terminal with no `claude`, and `find` and
  the target check of `stop` see no match.

### Without `herdr-app`

The sessions live in herdr-core and survive a closed terminal.

- **Open.** `start`, `resume` and `window` run `hc run --bg --json
  --no-parent --no-notify --cwd <folder> -- /bin/sh -c <command>`. `<command>`
  is the command of the tmux path. The terminal has no parent, so it does not
  end with the terminal of the caller. It gets no `hc` name: an `hc` name has
  at most 32 characters and is unique, and a session name need not be.
- **Environment.** The terminal gets the environment of the herdr-core login,
  not of the caller.
- **Label.** The launcher adds `--label herdr.space=<id>` with the label of
  `$HC_TERMINAL_ID`, so that a Herdr window shows the tab in the space of the
  caller. With no `$HC_TERMINAL_ID`, no label, or a failed `hc get`, it adds
  no label and does not fail.
- **Groups.** `tab_group` is `null`. The launcher ignores `--group` and
  `--group-color`, each with one line on stderr. `groups` prints no group and
  one line on stderr, and exits 0.
- **Focus.** `focus` exits 4 and names `herdr-app`.
- **Stop.** `stop` sends the keys of "focus and stop", then ends that one
  terminal with `hc kill <address>`, in place of `tab.close`. A failed `hc
  kill` is no failure when the terminal has ended. Else it exits 6, and the
  line names the handle.
- **Failure.** When `hc run` fails, times out or prints no address, the
  command exits 6. The terminal may have opened. So the line says to run
  `find` for the session before a retry. It names the worktree, which stays.

## start

The orchestrator runs `start` through `crew-orch.py launch`, which gives it
the arguments below (`orchestrator-record.md` owns that command).

```
launcher.py start --name <session-name> [--model <model>] [--settings <file-or-json>]
                  --principal <orchestrator current session name>
                  [--repo <owner/repo>] [--checkout <path>]
                  [--group <name>] [--group-color <#rrggbb>] [--terminal iterm2|tmux|herdr]
                  [--prompt-file <file>] [--extra <name>]... [--record-root <path>]
```

| Argument | Meaning |
|---|---|
| `--name` | the session name. It matches `[a-z0-9][a-z0-9-]*` and holds no `eval`, because a worktree-isolated session refuses a shell command that holds `eval`. It names the worktree, the branch, the `claude` session and the tab or window |
| `--model` | the `--model` value of the new `claude`. The default is `opus`, never the machine's default model |
| `--settings` | a path to a file that holds one JSON object, or a JSON object as a string. The new `claude` gets it as `--settings`, read as below |
| `--principal` | the orchestrator's current session name, read from the first line of `ListAgents`. It is not the record name. The wait prompt names it |
| `--repo` | `<owner>/<repo>`. Without `--checkout`, it selects the `Checkouts` line |
| `--checkout` | the principal's checkout. It wins over `--repo`. Then `--repo` sets only the `repo` field |
| `--group` | the iTerm2 tab group, the tmux session, or the Herdr space. The tmux default is `crew`. iTerm2 with no `--group` puts the tab in no group. Herdr with no `--group` uses the space of the caller. Without `herdr-app`, Herdr ignores it |
| `--group-color` | `#rrggbb`, the color of a new iTerm2 group. Without it, iTerm2 picks one. iTerm2 rounds colors, so never compare one for exact equality. Herdr ignores it |
| `--terminal` | `iterm2`, `tmux` or `herdr`. It wins over the environment |
| `--prompt-file` | a file that holds the first prompt of the session, in place of the wait prompt. The tab command passes the text of the file, as `window` does. `crew-orch.py launch` passes it for a slice item. A value that is no file exits 2, and no worktree is made |
| `--extra` | the name of an extra of the launch base. The session starts without the entries of the base that the extra does not lift. Give one flag for each extra. See "The launch base" |
| `--record-root` | the record root of the new session. An empty value exits 2. See "The record root" |

Give `--repo` or `--checkout`, or both.

**The checkout.** Without `--checkout`, the launcher reads the `## Checkouts`
section of the machine file. The file is `$CREW_CONFIG` when set, and
`~/.claude/crew/config.md` otherwise. Set `CREW_CONFIG` only for a test or a
probe. The section ends at the next heading with exactly two `#`. A `###`
subheading does not end it. Each line is `<owner>/<repo>:
<path>`, with an optional `- ` before it, and a leading `~` is the home
directory. The launcher never clones a repo.

**The worktree.** The launcher runs `git fetch origin` in the checkout and
reads the remote default branch with `git ls-remote --symref origin HEAD`,
never from a local ref. It adds the worktree at
`<checkout top level>/.claude/worktrees/<name>`, on the new branch
`worktree-<name>`, at `origin/<default>`, with no upstream. An existing
worktree path or branch stops the command before the fetch.

The worktree path is known before `start` runs. `<checkout top level>` is the
real path of the checkout's top level: the output of `git rev-parse
--show-toplevel` in the checkout, with every symlink resolved. Compute the
path this way when a `--settings` value must name the worktree. The
orchestrator builds the `--settings` value before it runs `start`. The
reference of the usage part owns how.

**The tab.** The command that runs in the tab is:

```
cd <worktree> && [<env>] exec <claude> [<tools>] --name <name> --session-id <uuid> --model <model> --settings <json> --plugin-dir <plugin root> <wait prompt>
```

With `--prompt-file`, the text of the file takes the place of `<wait prompt>`.
`<env>` and `<tools>` come from the launch base. With no base, neither is
there.

**The plugin.** `<plugin root>` is the real path of the plugin that holds
the `launcher.py` that runs: the directory three levels above the script,
with each symlink resolved to its target. A session started with
`claude --plugin-dir <checkout>` runs the scripts of that checkout, so each
session that it starts loads that checkout too. A session on the installed
plugin passes its own cache directory, so a new session in another
directory loads the same version, not the version that its directory
installs. When that directory holds no `.claude-plugin/plugin.json`, the
command has no `--plugin-dir`.

`<uuid>` is a new random UUID (version 4). It is the id of the new
conversation, and the `session_id` field of the output.

Every value is shell-quoted. `<claude>` is `$CREW_LAUNCHER_CLAUDE` when set,
and `claude` otherwise. It names one program; a test or a probe sets it to a
harmless one. Do not make that program add a `--plugin-dir` of its own for
crew. When a session gets two `--plugin-dir` values of crew with different
paths, it loads the skills and hooks of the first one and the agents of the
last one (Claude Code 2.1.336). A wrapper that puts its own value before the
arguments it gets wins for the skills and hooks. Two equal values load one
plugin.

`<json>` is the `--settings` object with `"remoteControlAtStartup": false`
added when it has no `remoteControlAtStartup` key, and
`{"remoteControlAtStartup": false}` without `--settings`. Remote Control is
off for an implementer by default, whatever the user's own settings say, as
issue 150 rule 16 decides. The user reaches the work through the orchestrator
only. An implementer session with Remote Control on adds one more session to
the session list of the mobile app. A value that is not a JSON object exits 2.
The launch base adds its keys to `<json>` too.

The wait prompt tells the session that the orchestrator is its
principal, that a later message from the orchestrator can come from a new
name, to answer with one line, and to wait for the goal.

**Limit: the trust dialog.** `claude` shows its trust dialog when it starts
in a directory that it does not trust yet. The session waits until a person
answers that dialog. Its status line waits too.

- **tmux.** One new window, named `<name>`, in the tmux session `--group`.
  The launcher creates that session detached when it does not exist. The
  new window is not selected. A session target is always `=<session>`.
  Every tmux call runs with no
  `CLAUDECODE` and no `CLAUDE_CODE_*` variable. A tmux server that the
  launcher starts passes its environment to every window, so an implementer
  must not get the session variables of the orchestrator.
- **iTerm2.** One new tab in the window that holds the session
  `$ITERM_SESSION_ID` names, or in the current window. The tab is not
  selected. The session takes `<name>` as its name. With `--group`, the tab
  joins the open group of that name in that window, or starts a new group.
  When the helper fails, `osascript` opens the tab with no group, and one line
  on stderr says why. The `osascript` tab is selected when it opens, so the
  fallback selects the tab of before again. The launcher never opens a second
  tab:
  - The helper failed after it typed the command: the launcher reports the
    helper's tab with no group, and one line on stderr says why. No fallback
    runs.
  - The helper failed before it typed the command: the helper closes its tab
    first. When that close failed, the launcher closes the tab with
    `osascript`. Then the fallback opens the only tab.
  - That tab did not close: the command exits 6, and the line names the tab
    and the worktree.
  - The helper did not end in 120 seconds: the launcher kills the helper and
    every process the helper started. Then the steps above apply. The helper
    gets a deadline 20 seconds shorter, and it stops itself at that deadline.

  **The typed line and its file.** In iTerm2, the launcher types a short
  line, not the command. macOS keeps at most 1024 bytes of one line when the
  tty is in line mode, and a longer command loses its end and its newline.
  So the launcher writes the command to a new file in `/tmp`, with
  `mkstemp`: the name is `crew-launch-<random>.sh`, and the mode is 0600. The
  file has two parts. Its first line removes the file itself. The rest is the
  command above. The typed line sources the file in the shell of the tab:
  ` . <file>`, with the path shell-quoted. The line, with its newline, is at
  most 1024 bytes in UTF-8. When it is longer, the command exits 6 before a
  tab opens. The helper and the `osascript` fallback type the same line. The
  person's `PATH` and shell set-up apply as before, and the `exec` replaces
  the shell of the tab as before. A good start leaves no file, because the
  command removes it before `claude` starts. When the launcher fails after it
  wrote the file, it removes the file.

  **The process check.** After the line is typed, the launcher reads the tty
  of the new tab (the `osascript` listing of the sessions) and waits until a
  `claude` process runs on that tty. It reads the processes every 0.5
  seconds. The wait is 60 seconds by default. `CREW_LAUNCHER_START_WAIT` sets
  another wait, in seconds: a positive integer or decimal, such as `90` or
  `2.5`. An absent variable gives 60. Any other value, an empty one included,
  exits 2 before a worktree or a tab exists. Each read has a timeout of the
  time that is left, and at least 1 second. The tab close has 10 seconds. `start` prints its
  JSON line and exits 0 only when that process is there. Otherwise:
  - No `claude` process in the wait: the launcher closes the tab, removes the
    file, keeps the worktree, and exits 10. One line on stderr names the tab,
    the tty and the wait. A caller that tries again leaves no dead tab. A
    warning of the helper fallback joins that line.
  - No `claude` process in the wait, and the tab does not close: the launcher
    removes the file, keeps the worktree, and exits 6, not 10. One line on
    stderr names the tab, says that no `claude` process started, and says that
    the tab did not close. The tab stays open. Close it by hand before a retry.
  - The tty or the processes cannot be read: the launcher closes the tab,
    removes the file, and exits 6.

  The caller timeouts (`crew-orch.py launch` and `resume`, and
  `window-watch.py`) are 300 seconds. They allow for the helper timeout, the
  default wait and the short reads. A longer `CREW_LAUNCHER_START_WAIT` needs
  a longer caller timeout.

  tmux and Herdr pass the command as an argument. They type nothing, and they
  run no process check.

**The output.** Stdout carries one line: one JSON object with these
ten fields. It holds an eleventh field, `record_root`, only when a root is set
(see "The record root").

| Field | Value |
|---|---|
| `session_name` | the `--name` value |
| `repo` | `<owner>/<repo>`, from `--repo`, or else from the checkout's origin URL. `null` when that URL names no owner and repo |
| `worktree` | the absolute worktree path |
| `branch` | `worktree-<name>` |
| `base` | `origin/<default branch>` |
| `model` | the `--model` value |
| `terminal` | `iterm2`, `tmux` or `herdr` |
| `tab` | the handle: `iterm2:<session unique id>`, `tmux:<pane id>`, such as `tmux:%7`, or `herdr:<terminal address>`, such as `herdr:t9`. Treat it as one opaque string |
| `tab_group` | the iTerm2 group, tmux session or Herdr space name, or `null` |
| `session_id` | the conversation id: the `--session-id` value of `claude` |

Two fields have fixed readers. The board of issue 155 focuses an implementer
with `tab`. The resume of `resume-and-close.md` finds an implementer again
after a restart with `session_name`, `worktree`, `branch` and `session_id`.

**The record root.** A tab of any host gets no environment from the caller,
so the launcher sets `CREW_RECORD_ROOT` in the command itself, as
`CREW_RECORD_ROOT=<root> exec claude`. One command string serves the three
hosts, so the one rule holds on each of them. The root is the value of
`--record-root`. An empty `--record-root` is a usage error: `start`, `resume`
and `window` exit 2 with their usage line, and they never read it as "inherit".
Without the flag, the root is the value of `CREW_RECORD_ROOT` in
the environment of the caller, when that value is not empty. With neither,
the command holds no assignment, and the session takes the default root
(`record-commands.md`, "Where the record is"). The launcher makes the path
absolute: it expands a leading `~` and resolves a relative path against its
current directory. It shell-quotes the path. `start` and `resume` print the
root as `record_root` in their output line.

`crew-step.py park` and `window-watch.py` give `window` no flag. They run in
a session that holds the root, so `window` writes that root into the new
command by the rule above. A session that `crew-orch.py launch
--record-root` starts passes its root to each window session of its run in
this way.

## resume

```
launcher.py resume --name <session-name> --worktree <path> [--session-id <id>]
                   [--model <model>] [--settings <file-or-json>] [--repo <owner/repo>]
                   [--group <name>] [--group-color <#rrggbb>] [--terminal iterm2|tmux|herdr]
                   [--extra <name>]... [--record-root <path>]
```

`resume` opens one tab or window that resumes an implementer's conversation
in its existing worktree. It makes no worktree and no branch. `--name`,
`--model`, `--settings`, `--repo`, `--group`, `--group-color`, `--terminal`,
`--extra` and `--record-root` have the meanings and the checks of `start`. The `--model`
default is `opus`, and `<json>` gets `"remoteControlAtStartup": false` as in
`start`.

| Argument | Meaning |
|---|---|
| `--worktree` | the implementer's worktree: the `worktree` field of its start output |
| `--session-id` | the conversation to resume: the `session_id` field of its start output |

**The conversation.** Without `--session-id`, `resume` takes the newest
transcript of the worktree. That is the `*.jsonl` file with the latest
modification time directly in `<config dir>/projects/<encoded worktree>/`.
A file in a subdirectory does not count. `<config dir>` is
`$CLAUDE_CONFIG_DIR` when set, and `~/.claude` otherwise. `<encoded
worktree>` is the real worktree path with each character outside
`[A-Za-z0-9]` changed to `-`. The id is the file name without `.jsonl`.

**The checks.** In this order:

1. The worktree does not exist, or is not in a git work tree: exit 5.
2. No `--session-id` and no transcript: exit 5.
3. The base cannot be read: exit 5.
4. The launch base has a bad line, or an `--extra` that it does not hold:
   exit 2. No tab opens.
5. `find` sees an open tab or pane for `--name`, for the session id or for the
   worktree, in the terminal that `resume` chose: exit 8. The line names each
   handle. No tab opens. Focus that tab, or stop it first.

**The tab.** The command that runs in the tab is:

```
cd <worktree> && [<env>] exec <claude> [<tools>] --resume <id> --name <name> --model <model> --settings <json> --plugin-dir <plugin root>
```

It has no wait prompt. `<plugin root>` is as in `start`: the plugin of the
session that runs `resume`, which can be another plugin than at the first
start. The tab rules of `start` apply whole: the tmux window,
the iTerm2 helper, the `osascript` fallback, the Herdr tab, the one-tab rule,
and on iTerm2 the typed line with its file and the process check (exit 10).

**The output.** The ten fields of `start`, with these values:

| Field | Value |
|---|---|
| `worktree` | the real worktree path |
| `branch` | the branch that the worktree has checked out, or `null` when its `HEAD` is detached |
| `base` | `origin/<default branch>`, read with `git ls-remote --symref origin HEAD` as `start` reads it |
| `repo` | from `--repo`, or else from the worktree's origin URL |
| `session_id` | the resumed id |

The other fields are as in `start`.

## window

```
launcher.py window --name <session-name> --cwd <path> --prompt-file <file>
                   [--model <model>] [--settings <file-or-json>]
                   [--group <name>] [--terminal iterm2|tmux|herdr] [--lean]
                   [--record-root <path>]
```

`window` opens one interactive tab or window for a window session of a
delivered run (`crew:delivered-window`). It makes no worktree and no branch,
and it takes no `--checkout`. The watcher of `window-watch.py` runs it. The
rule that only the launcher and `crew-usage.py` start a `claude` process
holds. `--name`, `--model`, `--settings`, `--group`, `--terminal` and
`--record-root` have the meanings and the checks of `start`. The `--model` default is `opus`. With no
`--settings`, the `<json>` is `{"remoteControlAtStartup": false}`. With or
without `--settings`, the launcher adds the plugin values of the paragraph
"The plugins" below, only when `--lean` is given. The watcher gives no
`--settings`. `crew-step.py park` (`park.md`) gives the value of
`crew-usage.py settings`. `window` takes no `--group-color` and no `--extra`.
The launch base applies, with no extra. A window session and a waiter start
without each entry of the base. An extra of the item does not survive a park
and a wake. A restart with `crew-orch.py resume` gives the stored extras back.

| Argument | Meaning |
|---|---|
| `--cwd` | the directory the session runs in: `run.repo` of the delivered run |
| `--prompt-file` | a file that holds the first prompt of the session. The tab command passes the text of the file as the prompt. It names the record directory and the event file |
| `--lean` | start with only the crew plugin of the user's plugins. The watcher gives it when `window.start` is `lean` (`record-format.md`). `crew-step.py park` gives neither it nor any other plugin flag, because a wake makes the waiter the project lead. Without `--lean`, the session loads every plugin of the user |

**The plugins.** With `--lean`, a window session starts with only the
crew plugin of the user's plugins. The launcher reads `enabledPlugins` from
the user settings (`$CLAUDE_CONFIG_DIR/settings.json`, else
`~/.claude/settings.json`), then from `<cwd>/.claude/settings.json` and
`<cwd>/.claude/settings.local.json`. It skips a file that is absent or holds
no JSON object. Each plugin that a file sets `true`, except a plugin whose
name before `@` is `crew`, gets `false` in the `enabledPlugins` of the
`<json>`. A value that `--settings` gives for a plugin stays. Only the launch
base changes the user's MCP servers, tools and permission rules. `start` and
`resume` turn off no plugin.

**The tab.** The command that runs in the tab is the command of `start`, with
`--cwd` for the worktree, a new `--session-id`, and the text of
`--prompt-file` in place of the wait prompt. Its `--plugin-dir` is the
plugin of the watcher or the `crew-step.py park` that runs `window`, so a
window session and a waiter load the plugin of the run. The tab rules of `start` apply
whole, and on iTerm2 that includes the typed line with its file and the
process check (exit 10).

**The output.** Stdout carries one line: one JSON object with seven fields:
`session_name`, `model`, `terminal`, `tab`, `tab_group`, `session_id` (the new
id) and `cwd` (the `--cwd` value). It has no `repo`, `worktree`, `branch` or
`base`. The watcher writes `tab` and `session_id` to `run.window.session`, and
closes the tab later with `stop`.

## The launch base

The launch base is a deny list. It names what a session that `start`,
`resume` or `window` opens starts without. A tool, server or skill that the
base does not name stays. The launcher builds the flags from the section
alone.

**Where it is read.** The launcher reads a `## Launch base` section from the
repo file `.claude/crew.md` of the session directory. When that file has no
such section, it reads the section of the machine file (`$CREW_CONFIG`, else
`~/.claude/crew/config.md`). The section of the repo file wins whole. With
neither, the session starts with no base, and the tab command is as before.

| Subcommand | The repo file |
|---|---|
| `start` | `.claude/crew.md` at the commit of the new worktree: `git show <sha>:.claude/crew.md`, read after the fetch and before `git worktree add` |
| `resume` | `<worktree>/.claude/crew.md` |
| `window` | `<cwd>/.claude/crew.md` |

**The section.** It ends at the next heading with exactly two `#`. Each entry
is one line that starts with `- `:

| Line | The session starts without | What the launcher adds |
|---|---|---|
| `- tool: <name>, <name>` | each built-in tool | `--disallowedTools <name>,<name>`, one value. It comes right after `<claude>`, before every other flag |
| `- mcp: <server>, <server>` | each MCP server | `"mcp__<server>"` in `permissions.deny` of `<json>` |
| `- connectors` | all claude.ai connectors | `ENABLE_CLAUDEAI_MCP_SERVERS=false` before `exec` |
| `- skill: <name>, <name>` | each skill | `"<name>": "off"` in `skillOverrides` of `<json>` |

A comma splits the values, and a backtick around a value is removed. Only the
first `:` splits the kind from the value, so `- skill:
anthropic-skills:computer-use` names one skill. Each other line without `- `
is prose, and the launcher ignores it.

**The merge.** The base adds to the `--settings` value of the caller. It
removes no key. A `permissions.deny` rule of the caller stays, and the base
adds each of its rules once. A `skillOverrides` value of the caller stays,
also for a skill that the base names. A `permissions` that is no object, a
`deny` that is no list, or a `skillOverrides` that is no object exits 2.

**Extras.** A `### Extra <name>` heading inside the section starts an extra.
The name matches `[a-z0-9][a-z0-9-]*`. Its prose line says when a task needs
it. Its entry lines name the base entries that it lifts. An entry that the
base does not hold lifts nothing. `start --extra <name>` and `resume --extra
<name>` start the session without the lift entries. The flag can repeat.

**The recommended section.** Copy this section into `.claude/crew.md` or into
the machine file. Design finding 15.218 holds the reason.

```
## Launch base

What each session that the orchestrator starts runs without.

- tool: Artifact, Workflow, ReportFindings, SendFeedback, ScheduleWakeup, AskUserQuestion
- mcp: claude-artifacts
- connectors
- skill: docs, google-workspace, pptx, xlsx, anthropic-skills:computer-use, docx, built-in-browser
- skill: chrome-browser, anthropic-skills:deep-research, pdf, morning, anthropic-skills:skill-creator, import-memory

### Extra artifacts

A task that makes or edits an artifact page, or adds a new feature to a user
interface.

- tool: Artifact
- mcp: claude-artifacts
```

Adjust it for your account and your repo:

- The `skill:` lines name the claude.ai skills that one account syncs.
  Another account has other names. Replace them with the skills of your
  account that your tickets never use.
- When most tickets of a repo need a connector or the `claude-artifacts`
  server, remove that line from the section of the repo. You can also move
  it into an extra.

**Exit 2.** A `- ` line with no known kind or with an empty value, a `###`
heading that is not `### Extra <name>`, and an `--extra` that the section
does not hold each exit 2. The line names the file. For a bad line it names
the line too. For an extra it names the known extras, or `none`. `start`
then leaves no worktree and no branch, and no subcommand opens a tab.

## groups

```
launcher.py groups [--terminal iterm2|tmux|herdr]
```

It prints one JSON line per group, with exactly the fields `window_id`,
`group_id`, `name` and `color`. On iTerm2 a group is an open tab group, and
`color` is `#rrggbb`. On tmux a group is a tmux session: `group_id` is its id,
such as `$3`, and `window_id` and `color` are `null`. On Herdr a group is a
space: `group_id` is its id, and `window_id` and `color` are `null`. Without
`herdr-app`, see "Without `herdr-app`". When the iTerm2 Python
API is not available, it prints one line on stderr, no group line, and exits
0.

## find

```
launcher.py find <session-name> [--worktree <path>] [--session-id <id>]
                [--terminal iterm2|tmux|herdr]
```

`find` reads the tabs or panes of one terminal, chosen as "Terminals" says.
Pass `--terminal` with the terminal that `start` used, so that a caller in
another terminal finds the implementer. `find` prints one line for each open
tab or pane that holds this implementer, and exits 0. With no such tab or
pane, it prints no line. A tab or pane holds the implementer when a `claude`
process on its tty has:

- the two arguments `--name <session-name>`, next to each other, or
- with `--session-id`, the two arguments `--resume <id>` or `--session-id
  <id>`, next to each other, or
- with `--worktree`, its working directory equal to the real worktree path.

Each line is `<handle> <match>`. `<match>` is the first kind in this list
that holds for a `claude` process on the tty:

| Match | The process |
|---|---|
| `name` | has `--name <session-name>` |
| `id` | has `--resume <id>` or `--session-id <id>`. A tool such as `cc-restore` starts a session again this way, with no `--name` |
| `cwd` | has its working directory in the worktree, and neither argument above. A person can start such a session |

Each match is exact. `find a` never matches the session `a-2`, and a working
directory below the worktree does not match. A `claude` process is one of
these:

- a process whose program name is `claude`, or the program name of
  `$CREW_LAUNCHER_CLAUDE`;
- `node` whose first argument, the script, ends in `/claude` or in
  `@anthropic-ai/claude-code/cli.js`. That is an npm install of Claude Code.

The launcher reads the tty of each tab and pane:

- **iTerm2.** `osascript` lists the `unique id` and the `tty` of each
  session. A failed `osascript` exits 6.
- **tmux.** `tmux list-panes -a -F '#{pane_id} #{pane_tty}'`. With no tmux
  server, `find` prints no line.
- **Herdr.** `hc ls --json` lists the live terminals. `hc get <address>
  --json` gives the pid of each one, and `ps` gives the tty of that pid. A
  failed `hc` exits 6.

It reads the processes with `ps` and their working directories with `lsof`.
A failed `ps` or `lsof` exits 6. It never reads a tab title, because Claude
Code changes the title of its tab.

## focus and stop

```
launcher.py focus <handle>
launcher.py stop <handle> [--name <session-name>] [--session-id <id>]
```

`<handle>` is the `tab` value of the start output.

**The target check.** A tmux pane id is unique only while its tmux server
runs. After a restart of the machine, a new server gives its panes the ids
from `%0` again, so an old handle can name another pane. With `--name` or
`--session-id`, `stop` first reads the tty of the tab or pane. It sends no
key and closes nothing unless a `claude` process on that tty has the match
`name` or `id`, as `find` matches it. A `cwd` match never counts, because a
person can start a `claude` in the worktree. When no process matches,
`stop` prints one line on stdout and exits 0, as for a tab that is already
gone. Without either flag, `stop` does no check. Give a flag every time the
caller knows the session.

- `focus iterm2:<id>` selects the tab, brings its window to the front and
  activates iTerm2. `focus tmux:<pane>` selects the window that holds the
  pane. When a tmux client is attached, it switches that client to the
  window. `focus herdr:<address>` runs `herdr-app do agent.focus --terminal
  <address>`, which shows the tab in Herdr. A terminal that Herdr names as
  unknown (`no running terminal`), or that `hc get` does not find, exits 7.
  Any other `herdr-app` failure exits 6, and the line names the handle.
- `stop` first ends the `claude` session in the tab. It sends these keys to
  the tab, in this order:
  1. Escape. It rejects a permission dialog, and it interrupts a turn. Enter
     on a permission dialog would approve the command.
  2. Ctrl-U, half a second later. It clears the input line, so that text
     already there does not go to the model with `/exit`.
  3. `/exit` and Enter, half a second later.

  On iTerm2, `write text` sends each key: Escape and Ctrl-U with `newline
  NO`. On tmux, `send-keys` sends `Escape`, `C-u`, `-l /exit` and `Enter`. On
  Herdr, `hc keys` presses each key: `hc keys <t> esc`, `hc keys <t>
  ctrl+u`, `hc keys <t> / e x i t` and `hc keys <t> enter`. `stop` never
  runs `hc send`. `hc send` puts the text in an `<hc from="...">` tag, and
  the session then gets `/exit` as a message to the model, not as a command.
  On Herdr, an `hc keys` call for `/exit` or for Enter that fails is no
  failure when `hc get` shows that the terminal is gone or not live: `stop`
  goes on and closes the tab. When `hc get` fails too, or the terminal is
  live, the failure stands with exit 6. On iTerm2, an exit script that fails
  is no failure when the session is gone: `stop` exits 0 with no line. It
  reads the tty of the session before the keys, so it still waits for a
  `claude` that stays on that tty, as the other stops do.
  Then `stop` waits up to 15 seconds until no `claude` process has the tab's
  tty. It reads the pid and the argv of each one. When one is still there,
  one line on stderr says so, and the stop continues.
- During that wait, `stop` answers the exit dialog. A session with a live
  background task, such as a `Monitor` or a background Bash command, does
  not end on `/exit`. It shows a dialog with the title `Background work is
  running`. The first option, `Exit and stop tasks`, has the focus, and the
  last option is `Stay`. `stop` reads the screen one time before the first
  key, and then at each poll while a `claude` process still has the tty:
  `tmux capture-pane -p`, `hc read <t>`, or the `contents` of the iTerm2
  session. When the screen ends with that dialog, `stop` presses Enter one
  time: `send-keys Enter`, `hc keys <t> enter`, or `write text ""`. Then the
  15 seconds start again. The session ends with the reason
  `prompt_input_exit`, as after `/exit` with no dialog.

  The screen ends with the dialog when all of these are true. A line with
  text is a line with a letter or a digit.
  - A line holds the title and no other word.
  - A later line holds `Exit and stop tasks` and no other word. An option
    number and a pointer can come before a label.
  - The next line with text holds `Stay` and no other word. One line that
    holds `Move to background and exit` can come between the two.
  - At most 6 lines with text come after the `Stay` line.
  - None of those lines starts with a numbered option, such as `1. Yes`.

  `stop` sends Enter only to that dialog, never to another prompt:
  - A permission dialog has numbered options, and Enter on it would approve
    the command. So a screen with a permission dialog under the words of the
    exit dialog gets no Enter.
  - A session can print the words of the dialog. When the first read, before
    the keys, already shows the dialog, `/exit` did not cause it, and `stop`
    presses no Enter in that stop. A first read that fails does the same.
  - A sentence that has a label in it is not a line of the dialog.

  A later screen read or an Enter that fails is no failure of `stop`: the
  next poll tries again. In each case with no Enter, the wait ends as it
  does with no dialog, and the tab closes.

  One gap stays. Text that looks like the whole dialog, printed after the
  first read and above a prompt with no numbered option, gets one Enter.
  Escape comes before `/exit` and interrupts the turn, so the session
  prints nothing in that time unless a new turn starts.
- Then `stop iterm2:<id>` closes the tab, and `stop tmux:<pane>` kills the
  pane, and its window closes with it. `stop herdr:<address>` runs
  `herdr-app do tab.close --id <tab> --confirmed true`. The tab id is the
  `herdr.tab` label of the terminal. With no such label, `stop` reads the tab
  that holds the terminal from `herdr-app ls`, before it sends a key. When no
  tab holds it, `stop` sends no key and exits 6. When the close fails, `stop`
  reads `herdr-app ls` again: a tab that is gone counts as closed, and any
  other tab stays a failure with exit 6. The close is required, because the
  shell stays open after `claude` ends. A tab or pane that closed when
  `claude` ended is not an error. A close that fails on iTerm2 or tmux is
  not an error either when the tab or pane is gone at that moment: `stop`
  reads the session or the pane again. A failure on a tab or pane that still
  exists, or a read of the iTerm2 sessions that fails, exits 6. On tmux, the
  pane is gone when the list of panes does not show it, or when no tmux
  server runs. Any other failed read keeps the failure.
- After the close, `stop` waits up to 15 more seconds until each `claude`
  pid that was still there is gone. A pid is gone when `ps` does not show
  it, or shows it with another argv, because a new process can get the pid.
  When one still runs at the end, one stderr line names each pid, and `stop`
  exits 0. `stop` sends no signal to a process. So after `stop` returns, the
  session no longer holds its worktree, and `remove` can run at once.
- A tab or pane that is already gone before the stop prints one line on
  stdout and exits 0.

**Limit: the keys.** The seeded test checks only the order of the keys. These
parts can fail on a live session:

- Escape, Ctrl-U and `/exit` on iTerm2.
- On Herdr, the typed `/exit` can show on the screen and not run as a
  command.
- The exit dialog. The lines that the screen check reads come from the code
  of Claude Code, and can differ from the screen. A check that does not match
  sends no key, and the tab closes over the live session as before.
- Enter on the exit dialog, and the screen read, on any terminal.

`stop` does not answer the other exit dialog of that code, which a session
gets when Claude Code made its worktree.

`/exit` makes Claude Code end the session with the reason
`prompt_input_exit`. A tool that restores closed sessions, such as
`cc-restore`, then does not start the session again. A closed tab gives
another reason, and such a tool restores the session at the next start of
iTerm2.

Neither changes the worktree or the branch.

On iTerm2, both run `osascript` and need no Python API.

## remove

```
launcher.py remove <worktree> [--delete-branch [--pr <number>]] [--stop-processes]
```

`remove` removes a worktree. With `--stop-processes`, it first stops what
the implementer left running in it. With `--delete-branch`, it then deletes
each branch of the item that it can prove is kept elsewhere. It never forces
a step that can lose work. It has no force flag. Stop the implementer's tab
with `stop` first: a `claude` in a tab has its working directory in the
worktree, so `remove` refuses while it runs.

1. It finds each process whose working directory is the real worktree path
   or below it. It reads the processes with `ps` and their working
   directories with `lsof`. A failed `ps` or `lsof` exits 6. It finds a
   process by its working directory only. A process with its working
   directory outside the worktree, such as a container or a server started
   from another directory, stays running. The implementer stops that
   process itself.
2. It refuses, and changes nothing, when one of these holds:
   - `git status --porcelain` in the worktree prints a line: a changed or
     untracked file. An ignored file does not count.
   - Without `--stop-processes`: a process is in the worktree. Nothing tells
     a person's GUI editor or language server from a server that the
     implementer left. Each has no terminal.
   - With `--stop-processes`: a process in the worktree has a controlling
     terminal. That is a person's shell or editor, or a live session in a
     tab. `remove` never stops it.
   - The process that runs `remove`, or a process above it, has its working
     directory in the worktree.
   - The worktree has a lock that `remove` cannot prove dead. See "The
     lock", below.

   **An ending session.** When no file refuses, and each process that
   refuses is a `claude` process with no terminal, `remove` reads the
   processes again every half second, for up to 15 seconds. A session that
   `/exit` is ending still has its working directory in the worktree. When
   no process refuses any more, `remove` goes on. Otherwise it refuses, from
   the last read. No other refusal waits.

   **The lock.** `remove` reads the lock after that wait, from the `locked`
   line of the worktree's block in `git worktree list --porcelain`. A lock
   reason can name the pid of its owner, such as `claude session <id> (pid
   <n> start <t>)`.
   - No lock: no refusal.
   - A reason that names exactly one pid, as the word `pid`, a space and 1
     to 10 digits, where no process has that pid: the owner is dead. Step 4
     unlocks the worktree.
   - Any other lock refuses: a lock with no reason, a reason with no pid or
     with more than one, or a pid that runs. A pid that another user owns
     counts as running. A pid that the system cannot test, such as one too
     large, refuses too. A new process with the owner's pid refuses, because
     `remove` cannot prove the owner dead.
3. With `--stop-processes`, it stops each process in the worktree. Each has
   no terminal. `resume-and-close.md` says when to give the flag.
   - Right before each signal, it reads `ps` and `lsof` again. It sends the
     signal only to a pid with the same command and the same working
     directory as in step 1. A pid can go to a new process at any time, and
     `remove` never signals that process.
   - It sends `TERM` and waits up to 10 seconds. Then it sends `KILL` to each
     process that is still there, and waits up to 2 seconds.
   - It reads `ps` and `lsof` again, and finds each process in the worktree
     by the rule of step 1, whatever its command. This finds a process that
     did not stop, a process that `remove` could not signal, a process that
     changed its command, and a new process that started during the wait.
     A pid of step 1 that `ps` shows with no working directory that `lsof`
     can read counts too. When one such process runs, `remove` refuses with
     exit 9 and runs no git step. The stderr line names each pid.
   - A failed `ps` or `lsof` in this step exits 6. `remove` runs no git
     step.
4. With a dead lock owner, it tests the pid again. When a process has the
   pid now, it refuses with exit 9 and unlocks nothing. Otherwise it runs
   `git worktree unlock <path>`.
5. It runs `git worktree remove <path>`, with no force. Then it runs
   `prune-installs.py <path>`, which removes the `crew@crew` install records
   of that path. The lines of the script go to stderr when it has a record to
   handle or it fails. A failure or a hang of the script does not change the
   exit code of `remove`. Each uninstall has a limit of 30 seconds, and the
   script has a limit of 90 seconds.
6. With `--delete-branch`, it deletes the branches of the item that it can
   prove are kept: "The branches", below.

**The branches.** Step 6 runs in this order.

1. **The candidates.** Each name below, once, in this order:
   1. the branch that the worktree had checked out;
   2. `worktree-<basename of the worktree path>`, the branch of `start`;
   3. each branch that a goal record of the worktree names: each
      `deliverables[].branch` of its `state.json`, then each `branch` value
      of the `worktrees.json` beside it. A goal record of the worktree is a
      `<record-root>/*/state.json` with all three of these:
      - its `run.repo`, with each symlink resolved, is the worktree path;
      - its `run.kind` is absent or not `review`;
      - its `run.created_at` is at or after the time git made the worktree:
        the mtime of `commondir` in the worktree's git dir, read before the
        removal. git writes that file once, at `worktree add`. An older
        record is of an earlier item at the same path, and its branches are
        not this item's.

      The record root is `$CREW_RECORD_ROOT`, else `~/.claude/crew`. A
      record file that cannot be read or parsed is skipped, with one stderr
      line that names it. So is a record of the worktree with no
      `run.created_at`, or one that does not parse.

   A name is a candidate only when `refs/heads/<name>` exists. The default
   branch is never a candidate: the branch that `refs/remotes/origin/HEAD`
   names, else the one that `git ls-remote --symref origin HEAD` names.
   When neither names one, `main` and `master` are never candidates, and one
   stderr line says so.
2. **The fetch.** `git fetch -q --no-prune origin`. A failed fetch is not an
   error: one stderr line says so, and the proof uses the commits that are
   already in the local object store.
3. **The keepers of origin.** `git ls-remote origin` lists the branches and
   the tags that origin holds now. Each sha under `refs/heads/` or
   `refs/tags/` is a keeper when its commit is in the local object store.
   For an annotated tag, the keeper is the peeled `^{}` sha. A failed
   `ls-remote` gives no keeper from origin, and one stderr line says so.
4. **The PR head.** With `--pr <number>`, `git ls-remote origin
   refs/pull/<number>/head` gives a sha. When that commit is not in the
   local object store, `remove` runs `git fetch -q origin
   refs/pull/<number>/head`, and checks again with `git cat-file -e
   <sha>^{commit}`. A sha that is then present is a keeper. Any failure
   gives no keeper, and one stderr line says so.
5. **The proof by sha.** A candidate commit is proven when `git rev-list
   refs/heads/<candidate> --stdin` does not print it, with one `^<keeper
   sha>` line on stdin for each keeper. Stdin holds a long list that the
   argument list cannot. No local ref is a keeper: not a local branch, not a
   remote-tracking ref and not a local tag. A remote-tracking ref of a
   branch that origin deleted is no copy elsewhere, and the next prune
   drops it. So one candidate never proves another.
6. **The proof by patch.** After a rebase merge, the default branch of
   origin holds the change of each merged commit with another sha. The
   base is the sha that the `ls-remote` of "The keepers of origin" lists
   for the default branch, when that commit is in the local object store. Never use the
   remote-tracking ref for it: after a failed fetch, it can hold a change
   that origin no longer holds. `git cherry <base> refs/heads/<candidate>`
   marks each commit with `-` or `+`. A commit with the mark `-` is proven.
   When origin names no default branch, or the base is not in the local
   object store, or `git cherry` fails, no commit is proven by patch, and
   the proof is the proof by sha. Whitespace counts. `git cherry` ignores
   it, so a `-` mark is not enough. A commit is proven only when its
   verbatim patch id equals that of a commit of the base that the branch
   does not hold. The id is `git patch-id --verbatim`, from `git diff-tree
   -p`. A failed git step gives no proof by patch, and one stderr line says
   so. A merge commit has no patch, so only a keeper proves it. The proof
   does not see a revert. A commit whose patch is on the default branch and
   was reverted there later counts as proven, and its branch is deleted.
7. **The delete.** It reads `git worktree list --porcelain` again. It
   deletes each candidate that has no unproven commit and that no worktree
   has checked out, with `git branch -D`. Each commit is on a keeper, or
   its change is on the default branch of origin, so the delete loses no
   change. `git branch -d` is not enough: it refuses a branch after a
   rebase merge, because the merged commits have other shas.

Every other candidate stays. A candidate with a commit that no keeper holds
and that has no equivalent on the default branch gets one stderr line that
names it and the count. A candidate that another worktree has checked out
stays, and that is not an error. It gets one stderr line that names it and
that worktree. A branch that was changed after a rebase stays when a
changed commit has no equivalent. Push the branch or merge the commits,
then delete the branch yourself.

**The output.** Stdout carries one line: one JSON object with exactly these
eight fields. A refusal prints it too.

| Field | Value |
|---|---|
| `worktree` | the real worktree path |
| `removed` | `true` when the worktree is gone |
| `stopped` | one `{"pid", "command"}` object for each process of step 1 that step 3 stopped: the pid is gone, or its working directory is now outside the worktree |
| `kept` | one `{"pid", "tty", "command"}` object for each process that `remove` did not stop. On a refusal in step 2: each process in the worktree, because that refusal stops none. On a refusal in step 3: each process that the last read of step 3 found. On a failed `ps` or `lsof` in step 3: each process in the worktree, because `remove` cannot tell which ones stopped. `tty` is `null` for a process with no terminal. An empty list when `remove` removed the worktree |
| `changed` | each line of `git status --porcelain`, unchanged |
| `branch` | the branch that the worktree had checked out, or `null` when its `HEAD` was detached |
| `branches` | one `{"name", "deleted", "unproven_commits", "checked_out"}` object for each candidate, in the order of "The candidates". `deleted` is `true` when step 7 of "The branches" deleted it. `unproven_commits` lists the sha of each commit that no keeper holds and that has no patch-equivalent commit on the default branch of origin. `checked_out` is the real path of the worktree that has it checked out, or `null`. An empty list without `--delete-branch`, and when `remove` stops before step 6 |
| `lock` | `null` when the worktree has no lock. Else `{"reason", "pid", "unlocked"}`: the lock reason, `""` for no reason; the one pid that it names, or `null`; and `true` when step 4 unlocked the worktree |

A refusal exits 9, and one line on stderr names each reason. A refusal in
step 2 names only the processes that caused it, not each process in `kept`.
Remove each reason, then run `remove` again. A path that is not the top
level of a linked worktree exits 2: a missing path, a plain directory, or the
main worktree. `--pr` without `--delete-branch`, or a `--pr` value that is
not a positive integer, exits 2. A failed git step exits 5: `git worktree
unlock`, `git worktree remove`, `git rev-list` or `git branch -D`. The
stdout line still prints, with what `stopped` and `branches` hold. A branch
that step 7 of "The branches" keeps is not a failure: `remove` exits 0.

## Exit codes

Each failure prints one line on stderr. Each subcommand runs its checks in
a fixed order, and the first check that fails decides the exit:

- `start`: 2, 4, 3, 5, then 2 for the launch base, then 5, 6, then 10 on
  iTerm2. On Herdr, 4 means a missing
  program. With `herdr-app`, 2 and 6 come from the space check before any
  worktree. On
  iTerm2, 2 includes a bad `CREW_LAUNCHER_START_WAIT`, before any worktree.
  Then 6 when the tab does not open, and 10 when no `claude` process starts.
- `window`: 2 (the launch base too), 4, 6. Then 6 when the tab does not open, then 10 on iTerm2
  when no `claude` process starts.
- `resume`: 2, 4, 5, then 2 for the launch base. Then 6 when `ps`, `lsof`, `osascript` or `hc` cannot list
  the tabs, then 8. Then 6 when the tab does not open, then 10 on iTerm2 when
  no `claude` process starts.
- `find`: 2, 4, 6. Exit 2 includes a `--terminal` value that is not `iterm2`,
  `tmux` or `herdr`.
- `groups`: 2, 4. Exit 2 includes a `--terminal` value that is not `iterm2`,
  `tmux` or `herdr`. On Herdr, then 6 when the window does not answer.
- `focus` and `stop`: 2, 7 for an unknown prefix. Then the terminal step: 6
  or 7. `stop` with `--name` or `--session-id`: 6 when `osascript` or `ps`
  fails in the target check.
- `remove`: 2, 5 when `git status` fails. Then 6 when `ps` or `lsof` fails,
  then 5 when `git worktree list` fails, then 9 for a refusal in step 2.
  Then, in step 3, 6 or 9. Then 9 in step 4. Then 5 when a git step fails.

| Code | Meaning |
|---|---|
| 0 | done |
| 2 | usage: a missing or bad argument, a bad line of the launch base or an unknown extra, or with `herdr-app` no `--group` from a terminal with no Herdr space. No worktree. `remove`: a path that is not a linked worktree, or a bad `--pr` |
| 3 | no `Checkouts` line for `--repo`. The line names the repo and the section. No worktree |
| 4 | unsupported terminal, or on Herdr no `hc`, or `focus` with no `herdr-app`. The line names `$TERM_PROGRAM` and the supported terminals, or the missing program. No worktree |
| 5 | git failure, or the worktree path or branch exists. No tab. `resume`: a missing worktree, or no transcript and no `--session-id` |
| 6 | the terminal step failed. `start` on tmux: the window did not open. `start` on iTerm2: the helper and the `osascript` fallback both failed, or a tab the helper opened did not close. `start`, `resume` and `window` on iTerm2: no `claude` process started and the tab did not close (the line names the tab), the launch file cannot be written, the typed line is longer than 1024 bytes, or the tty of the new tab or the processes cannot be read. For `start`, the worktree stays, and the line names its path. `focus` or `stop` on iTerm2: `osascript` failed. `stop` on tmux: `tmux kill-pane` failed. On Herdr: the window does not answer, `tab.new`, `space.new`, `hc run` or `hc kill` failed or timed out, `hc` failed, `herdr-app` failed in any other way (`focus`), no tab holds the terminal (`stop`), or `tab.close` failed and the tab is still there. For `focus` and `stop`, the line names the handle and no worktree. `find`, and `resume` on iTerm2: `osascript` could not list the sessions. `ps` or `lsof` failed |
| 7 | `focus` or `stop`: a handle with an unknown prefix. `focus`: a tab, pane or Herdr terminal that does not exist (on Herdr, one that Herdr names as unknown or that `hc get` does not find) |
| 8 | `resume`: `find` sees an open tab or pane for this session. The line names each handle. No tab |
| 9 | `remove` refused: changed or untracked files, a process in the worktree (with `--stop-processes`, only a process with a terminal), the caller's own working directory in the worktree, or a lock that `remove` cannot prove dead. Nothing changed. With `--stop-processes`, also a process in the worktree after `TERM` and `KILL`: one that did not stop, that `remove` could not signal, that changed its command, or that started during the stop. Also a dead lock owner whose pid runs again right before the unlock. The worktree, its lock and the branches stay |
| 10 | `start`, `resume` and `window` on iTerm2: no `claude` process ran on the tty of the new tab in `CREW_LAUNCHER_START_WAIT` seconds (60 by default). The launcher closed the tab and removed the launch file. The worktree stays. The line names the tab, the tty and the wait. No other failure uses 10. When the tab does not close, the exit is 6 |

## Test

`bash scripts/test-launcher.sh` runs the seeded test with stub `tmux`,
`osascript`, `uv`, `herdr-app`, `hc`, `claude`, `ps` and `lsof`. It ends with `N of M checks
passed` and exits 0 when every check passes.
