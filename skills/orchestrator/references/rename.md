# A rename of the orchestrator session

This file owns what the orchestrator does when the principal renames its
session. The record name never changes: `orchestrator-record.md` owns it.

The principal can rename your session at any time, with `/rename <new name>`.
Only the principal can tell you the new name, because no event tells you.
When the principal says that the session has a new name, do these steps:

1. Run `ListAgents`. Its first line shows your current name. Do not use a name
   from your context.
2. Send one message to each item whose implementer is alive (`ListAgents`
   shows its name) and whose goal you already sent. A `shipped` or `closed`
   item that is still in its close handshake counts. Send none to an
   implementer that has not got its goal: its wait prompt cannot tell it
   about a name, and the goal's envelope gives the name. Send none for a
   subagent item.
3. Send each message with `send`. It carries the line `Orchestrator: <record
   name>, item <id>` for that item, and says that your session has the new
   name and that the implementer sends to the new name from now on.

Keep the record name in every `crew-orch.py` call. `orchestrator-report.md`
says what the implementer does with the message.
