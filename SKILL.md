---
name: deepseek-delegate
description: Use in a notes vault when processing reading-heavy files (lecture slides, chapters, readings, research papers, seminar decks, long .md conversions) or when the user types /deepseek-delegate, says "use deepseek" or asks to save Claude usage. Hands long text (300 KB of .md or more) to DeepSeek (local script) so Claude does not read it all, then Claude checks and files the result. Not for graded calculations or final answers, and never for anything outside the vault or this machine.
argument-hint: "[file in raw/ or .fulltext/ | topic + what to do] (empty = process everything in raw/)"
---

# DeepSeek delegation (notes vault, local machine only)

Claude and DeepSeek work together to cut Claude usage while Claude keeps quality.
DeepSeek reads and drafts; Claude sees images, checks and files.
Run the whole thing without asking for confirmation, unless the vault's own rules (for example its `CLAUDE.md`) say to stop and ask (unclear chapter number, would overwrite a different note).

User input: $ARGUMENTS

## Size check first (cost rule)

Delegation only saves money on big files. Measured in December 2026 on two textbook chapters (81 KB and 122 KB of .md): the skill cost 41–55% more than Claude reading the chapter itself, because the checking calls and context re-sends outweighed the reading saved. DeepSeek itself cost about 1 cent per chapter.

- For a file in `raw/`, convert it first (workflow step 1). Then run `wc -c` on every .md involved, in one call.
- **Under 300 KB in total:** do not delegate. Read the file yourself and follow the vault's normal workflow. Say in one line that it is below the delegation threshold.
- **300 KB or more:** delegate with the workflow below.
- If the user insists on delegating a smaller file, do it.

## Vault layout this skill assumes

Adapt these folder names to your own vault; the workflow only needs the four roles.

| Folder | Role |
|---|---|
| `raw/` | Inbox: new files not processed yet |
| `.fulltext/<course>/` | Markdown conversions (hidden from the note graph) |
| `wiki/` | One short note per chapter, linked from `wiki/Map of Content.md` |
| `output/<course>/` | Processed source files and deliverables |

## Pick the job from the input

| Input | Job |
|---|---|
| empty | Process every file in `raw/` (ignore `.DS_Store`, `~$*`) with the workflow below, one by one |
| a path or file name in `raw/` | Process that file with the workflow |
| a `.md` in `.fulltext/` or a course + chapter | Find the `.md` (`ls .fulltext/<course>/`), send it with the user's task, or a summary task if none |
| a question or task about course material | Find the matching `.md` files, send them with that task, check the answer, reply in chat. File nothing unless asked |

## How to call DeepSeek

Use the MCP tool `deepseek_ask` if it is in this session. Otherwise run the same script from Bash (identical behaviour):

```bash
python3 -B ~/.deepseek-mcp/deepseek_mcp.py --task "<task>" [--model deepseek-v4-pro] ".fulltext/<course>/<file>.md"
```

`deepseek-flash` by default; `deepseek-v4-pro` for dense math, research papers, or chapters over ~40 pages. Paths relative to the vault work from any folder. The Bash form needs `DEEPSEEK_VAULT` set in the shell.

- **Wait time.** A long answer takes minutes: about 7 minutes for 22,000 output tokens on `deepseek-v4-pro`. The Bash tool stops a command after 2 minutes unless told otherwise, so run the Bash form with `run_in_background: true` and wait for the notification (or set `timeout: 600000` for a short task).
- **Several files.** Send independent files as separate calls in the same message, so they run at the same time.
- **No answer-length cap**, and no parameter to set one. The script always asks for the API maximum (393,216 tokens). Why: both models are reasoning models, and their hidden reasoning counts against the answer limit, so a cap such as 8,000 used to return an empty answer that still cost the full 8,000 tokens.
- **Ask for the final text, at its final length.** Every word of the answer enters Claude's context, and Claude re-drafting a long answer costs more output than the reading saved. Give DeepSeek the exact structure of the note and a hard cap set 20% under the target ("at most 650 words" for an 800-word note): it overruns, returning 1,000–1,300 words when asked for "under 800". Claude then corrects facts only and never re-drafts. The footer shows input, output and reasoning tokens and the finish reason.

## Hard limits

- Local only: script `~/.deepseek-mcp/deepseek_mcp.py`, key in macOS Keychain service `deepseek-api`, MCP server registered at local scope for the vault folder.
- Never use it in cloud sessions, Remote Control sessions, artifacts, connectors or other projects. Never copy the key anywhere.
- Never read, print or log the API key. If the user pastes a key in chat, do not use it; tell them to revoke it and save a new one in Terminal.
- DeepSeek is text-only. The script accepts `.md`, `.txt`, `.csv`, `.tsv`, `.json`, `.tex` and `.html` inside `DEEPSEEK_VAULT` and refuses everything else, including PDFs and images.
- Graded work (homework calculations, exam answers) stays with Claude. DeepSeek may only summarise the source material for it.

## Workflow for one file

Follows the vault's own rules; this only changes who reads the long text.

1. **Convert.** `markitdown "<file>" -o ".fulltext/<course>/<name>.md"` (reuse it if it exists and is newer). Do not read the whole .md.
2. **Scan what DeepSeek cannot see.** For a PDF, run `python3 .claude/skills/deepseek-delegate/scripts/contact_sheet.py "<file>.pdf"`. It lists pages with garbled text (unmapped fonts), little or no text (scans, handwriting), images, or many drawings (charts, tables, typeset formulas). Then add `--render <scratchpad folder>` to get those pages as 2 × 2 contact sheets at 60 dpi, and read the sheets: one image read costs far less than four, and slide text stays legible (raise `--dpi` for small print). Write a transcription or description into the .md at the right place. When the script reports unmapped fonts across the file, the whole .md is unreliable even where it looks fine: it renders every page; type the full text from the sheets and replace the .md.
3. **Delegate.** Send the .md with a precise task that asks for the final text in the note's structure, under the hard cap above, for example:
   - Lecture or chapter: "Summarise for a wiki note: chapter number and title, main sections, key definitions, every formula exactly, lists/frameworks exactly, numbers and statistics, worked examples. Cite the slide/page for every point."
   - Exam prep: "List every exam-style problem type with its method and the slide it is on."
   - Research paper or reading: "Bibliographic details; WHY (problem, gap in prior work); HOW (method, key equations); WHAT (datasets, baselines, metrics, headline numbers with table numbers); limitations the authors state, then weaknesses you infer, labelled as inferred. Flag any place where the text and a table disagree."
   For a chapter, ask for the chapter number and title from the first slides; use it to name the note (trust the slide over the file name). For a paper, use the title from page 1.
4. **Check in one call.** Read the answer. List the formulas, numbers and definitions to verify, then check them all with ONE Bash command: `grep -n -F -e '<value 1>' -e '<value 2>' … "<file>.md"` for values, plus `sed -n '120,126p;300,305p' "<file>.md"` for cited passages, joined with `;` in the same command. Make a second call only for points the first left unsettled. Never one call per point: every tool call re-sends the whole conversation, and in the December 2026 test 8–12 single checks cost more than the reading they replaced. Fix errors in place; do not re-draft the answer. If more than two key points are wrong, read that section yourself. DeepSeek tends to copy a figure from the body text even when a table gives a different one, and it can swap the two sides of a comparison: when text and table disagree, use the table and say so in the note.
5. **File.** Write the wiki note in the vault format, move the source to `output/<course>/`, update `wiki/Map of Content.md`, per the vault's rules.

## When the tool fails

- `no DeepSeek API key`: tell the user to save it in the macOS Terminal app with `security add-generic-password -a "$USER" -s deepseek-api -w` (paste twice, nothing shows), then fall back to the normal workflow.
- `DEEPSEEK_VAULT is not set`: the MCP server or shell was started without it; see the README for registration.
- HTTP 401/402: bad key or no credit; tell the user. HTTP 400 about the model: check current names at api-docs.deepseek.com and update `MODELS` in the script.
- HTTP 400 about `max_tokens`: the script already retries once with the range the error states. If it still fails, set `API_MAX_TOKENS` in the script to the new maximum.
- `empty answer`: the call ran but returned no text. Send it again once; if it is empty again, split the files or the task.
- `WARNING: answer cut off`: the answer hit the API maximum. Split the task or the files into parts and send each part.
- The MCP tool reads the script when this session starts. After the script changes, the MCP tool keeps the old version until the session restarts. Use the Bash command above until then.

## Report to the user

Short, in the user's language: what was processed and filed where, the token counts from the footer, and what Claude corrected.
