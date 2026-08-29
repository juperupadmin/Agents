# Error handling in tools

`agent.py` never lets a tool exception escape the loop: `Agent._call_tool`
catches it and feeds `Error: tool 'x' failed (...)` back to the model as an
observation, so the model can recover or explain the failure.

Reproduce the same behaviour in Copilot Studio.

## Power Automate flows

1. Open the flow that backs the tool.
2. Put the risky action inside a **Scope** named `Try`.
3. Add a second **Scope** named `Catch` and set its *Configure run after* to
   **has failed**, **is skipped**, and **has timed out**.
4. In `Catch`, respond to Copilot Studio with a plain-language error string,
   for example:
   `Error: could not read the order record (the source system returned 503).`
5. Ensure both scopes converge on a single **Respond to Copilot** action so the
   flow always returns successfully with a readable message rather than
   surfacing a raw platform fault.

## Connector and MCP tools

- Where the tool type does not allow try/catch, wrap the call in a topic and add
  a **Condition** node on the returned status code, producing a readable message
  on failure.
- Keep the message actionable: what failed, and what the user can do next.

## Why plain text matters

The orchestrator reasons over the tool output as text. Returning a stack trace,
an HTML error page, or a raw HTTP payload wastes context and usually causes the
agent to retry blindly. Return one short sentence starting with `Error:`.

## Fallback topic

Also configure **Topics → System → Fallback** so unrecognised input is handled
gracefully: acknowledge, state what the agent can do, and offer to escalate.
This is the conversational counterpart of the `unknown tool` branch in
`Agent._call_tool`.
