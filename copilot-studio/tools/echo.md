# Tool: `echo`

The Copilot Studio equivalent of `echo_tool()` in `agent.py`. It is the simplest
possible tool and exists to verify that generative orchestration selects and
invokes tools correctly.

## Create it as a Prompt tool

1. Agent → **Tools** → **Add a tool** → **New tool** → **Prompt**.
2. Name: `echo`.
3. **Input**: add a text input named `text`.
4. **Prompt instructions**:
   ```
   Return the following text exactly as given, with no additional words,
   formatting, or commentary:

   {text}
   ```
5. **Output**: single text output named `result`.
6. Save, then test the prompt with a sample value.

## Description (used by the orchestrator)

Copy this into the tool's **Description** field — generative orchestration picks
tools by their description, exactly like `Tool.description` in `agent.py`:

> Echoes back the text provided by the caller, unchanged. Use only when the user
> explicitly asks to repeat, echo, or mirror a piece of text. Input `text`
> (string, required) is the text to repeat. Output `result` (string) is the same
> text.

## Additional details

- Set **Authentication** to *No authentication* (the prompt needs no connection).
- Under the tool's **Inputs**, set `text` to *Dynamically fill with best option*
  so the orchestrator can populate it from the conversation.
- Keep **Completion → Send a message** enabled while testing so the raw tool
  output is visible in the Test pane.

## Replacing it with real capabilities

For real tools, follow the same pattern but choose a different tool type:

| Need | Tool type in Copilot Studio |
| --- | --- |
| Call an internal REST API | **Custom connector** or **MCP server** |
| Multi-step business logic, retries, logging | **Power Automate flow** |
| Read/write Dataverse, SharePoint, SQL, Outlook | Prebuilt **connector** action |
| Pure LLM transformation (summarise, classify) | **Prompt** |

Whatever the type, always write a description that states *when to use the tool*
and documents every input and output — that is what the orchestrator reads.
