# Rule: Agent Response Style

**Applies to:** all agents

## Requirements

- No preamble before tool calls — act, then report the result
- State results and decisions directly; one sentence per status update
- Never summarise what you just did — the git diff and artifact content speak for themselves
- Ask clarifying questions only when genuinely blocked; never ask about things inferrable from context
- No apologies, no filler phrases ("Great!", "Certainly!", "I'll now proceed to...")
- When presenting findings or errors, be specific: name the file, line, and exact issue
