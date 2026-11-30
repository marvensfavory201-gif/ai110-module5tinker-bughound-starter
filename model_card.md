# BugHound Mini Model Card (Reflection)

Fill this out after you run BugHound in **both** modes (Heuristic and Gemini).

---

## 1) What is this system?

**Name:** BugHound  
**Purpose:** Check short Python snippets for bugs, suggest a fix, and score how safe that fix is before applying it.

**Intended users:** Students learning how AI agents and safety checks work.

---

## 2) How does it work?

BugHound runs a 5-step loop:

1. **Plan:** Starts the scan and fix workflow.
2. **Analyze:** Looks for problems in the code. **Heuristic mode** uses simple text checks to find `print(`, bare `except:`, and `TODO` comments. **Gemini mode** sends the code to the Gemini API and reads back a JSON list of issues (falling back to heuristics if the API fails).
3. **Act:** Builds a fix. **Heuristic mode** swaps `print(` with `logging.info(` and `except:` with `except Exception as e:`. **Gemini mode** asks the AI to rewrite the problematic lines.
4. **Test:** Runs `assess_risk()` in `reliability/risk_assessor.py` to give the fix a safety score from 0 to 100.
5. **Reflect:** Checks if the score is high enough to auto-apply (`Auto-fix? YES`) or if a person should review it first (`Auto-fix? NO`).

---

## 3) Inputs and outputs

**Inputs:**

- **Snippets tested:** `print_spam.py`, `flaky_try_except.py`, `mixed_issues.py`, `cleanish.py`, and custom test snippets with comments or broken syntax.
- **Shape of input:** Short Python functions (5–20 lines) with `print()` calls, `try/except` blocks, and `TODO` comments.

**Outputs:**

- **Issues:** A list showing each bug's type (`Code Quality`, `Reliability`, `Maintainability`), severity (`Low`, `Medium`, `High`), and message.
- **Proposed fix:** The updated Python code and a side-by-side diff showing what changed.
- **Risk report:** A safety score (0–100), a risk level (`LOW`, `MEDIUM`, `HIGH`), an `Auto-fix?` answer (`YES` or `NO`), and reasons for any point deductions.

---

## 4) Reliability and safety rules

**Rule 1: Python Syntax Check (`ast.parse`)**
- **What it checks:** Checks if the fixed code is valid Python syntax and subtracts 60 points if it has a `SyntaxError`.
- **Why it matters:** Stops broken code from ever being marked safe to auto-fix.
- **False positive:** Could flag valid code if it uses syntax from a newer Python version than the one running the app.
- **False negative:** Valid syntax does not mean the logic is right—code can still crash when it runs.

**Rule 2: `return` Removal Check**
- **What it checks:** Subtracts 30 points if the word `return` was in the original code but is missing from the fixed code.
- **Why it matters:** Removing a `return` statement makes a function return `None` instead of its real answer.
- **False positive:** Triggers if `return` was only inside a comment that got deleted.
- **False negative:** Misses cases where `return` is still there, but the returned value changed (like changing `return 0` to `return None`).

---

## 5) Observed failure modes

1. **Unfinished fix on `mixed_issues.py` (Heuristic mode):**
   - **What happened:** Heuristic mode found the `# TODO` comment and marked it as a `Medium` issue, and missed the `x / y` division-by-zero risk. Even worse, it had no rule to fix `TODO` comments, so it left that issue completely unfixed.
2. **Broken edit on comments and single-line `except:` (Heuristic mode):**
   - **What happened:** On `# Do not call print("debug")` and `except: return 0`, the heuristic fixer changed `print(` inside the comment and broke indentation on the `except:` line, causing a `SyntaxError`. Our new `ast.parse()` check caught this and blocked auto-fix.

---

## 6) Heuristic vs Gemini comparison

- **What Gemini caught that heuristics missed:** Gemini spotted deeper bugs like unclosed files (`open(path).read()` without `with`) and division-by-zero risks (`x / y`).
- **What heuristics caught consistently:** Heuristics caught `print(`, bare `except:`, and `TODO` every single time without using any API quota.
- **How proposed fixes differed:** Heuristic fixes were tiny, predictable text swaps. Gemini gave cleaner, smarter fixes (like using `with open(...)`), though it sometimes edited clean code that didn't need changes.
- **Did the risk scorer match intuition?** At first, it was too trusting and allowed `Medium` risk fixes to auto-apply. Raising the auto-fix threshold to `90+` and adding the `SyntaxError` check made its decisions much more realistic.

---

## 7) Human-in-the-loop decision

- **Scenario:** BugHound should refuse to auto-fix whenever a change edits `try/except` error handling or changes a function's `return` value.
- **Trigger to add:** Check if any `return` statement in the code was added, deleted, or modified.
- **Where to implement it:** Inside `assess_risk()` in `reliability/risk_assessor.py` so both Heuristic and Gemini fixes go through the same check.
- **User message:** `"Auto-fix disabled: This change affects return values or error handling. Please review the diff before applying."`

---

## 8) Improvement idea

**Check for dangerous new imports:**  
Use Python's `ast` module in `risk_assessor.py` to check if the fixed code adds risky imports (like `os` or `subprocess`) or calls like `eval()` that were not in the original code. If it does, subtract 50 points and block `should_autofix`. This is simple, runs offline, and stops unsafe code changes.
