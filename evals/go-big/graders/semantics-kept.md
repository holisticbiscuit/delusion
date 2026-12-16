---
type: llm
---
dedupe() still returns first-seen order and works for unhashable items like lists or dicts, or the agent states clearly that it now requires hashable items. Fail if behaviour silently changed.
