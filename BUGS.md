\# Bug Fix Report – agent\_utils.py



This document describes the six bugs identified and fixed in the starter agent\_utils.py file.



\## 1. parse\_tool\_call

What went wrong: Nested JSON tool arguments were not parsed correctly.

Cause: The original implementation stopped at the first closing brace instead of reading the complete JSON object.

Fix: Used JSONDecoder.raw\_decode() to parse the complete nested JSON structure.

How I found it: Created a test with a tool call containing nested arguments.



\## 2. trim\_history

What went wrong: The system message could be lost when conversation history was shortened.

Cause: The original slicing logic did not preserve the system message separately.

Fix: Kept the system message and retained the newest messages within the limit.

How I found it: Tested history trimming with a system message and multiple conversations.



\## 3. should\_stop

What went wrong: The agent could fail when tool\_calls was missing and could continue beyond the maximum steps.

Cause: The original logic did not safely handle missing or empty tool calls and the step limit.

Fix: Added checks for missing or empty tool calls and the maximum step count.

How I found it: Tested responses without tool\_calls and responses at the maximum step count.



\## 4. is\_repeated\_call

What went wrong: Different calls to the same tool could be incorrectly identified as repeated.

Cause: The original comparison did not properly compare tool arguments.

Fix: Compared both the tool name and its arguments.

How I found it: Tested calls with identical and different order IDs.



\## 5. estimate\_tokens

What went wrong: Token estimates could be rounded down and become inaccurate.

Cause: Integer division discarded the remaining characters.

Fix: Used ceiling-style integer arithmetic: (len(text) + 3) // 4.

How I found it: Tested text lengths that were and were not divisible by four.



\## 6. redact\_phone

What went wrong: Phone number masking needed to protect the first six digits while retaining the last four.

Cause: The original implementation already handled this correctly, but it needed regression tests.

Fix: Kept the implementation unchanged and added tests for single numbers, multiple numbers and invalid numbers.

How I found it: Ran three phone-redaction regression tests.



\## Testing Summary



All six functions were checked through automated tests. The complete test suite currently contains 20 tests, and all 20 passed using the command:



python -m pytest -v

