# Rule: Branch Naming Convention

**Applies to:** requirements-analyst, new-story skill

## Convention

```
feat/{story-id}    ← new story work     e.g. feat/EPMCDMETST-99999
fix/{story-id}     ← bug fix on a story e.g. fix/EPMCDMETST-71038
chore/{topic}      ← pipeline / tooling e.g. chore/per-story-folders
```

## Requirements

- Every story or change must be on a named branch before Stage 1 begins
- The `requirements-analyst` must check the current branch name at startup
- If the branch is `main`, `master`, or does not follow the convention above, the agent must prompt the human to switch or create the correct branch before proceeding
- Never commit SDLC artifacts directly to `main` or `master`
