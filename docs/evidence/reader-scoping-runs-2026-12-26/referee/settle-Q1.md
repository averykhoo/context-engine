# Q1 second pass (findings in the order of findings-Q1.md)
Key checked against the code: holds. Run on the snap copy in a temp dir: moved-repo (stale) hook with
--merge-settings -> Refusal, no file changed; hook held, no flag -> runs, CLAUDE.md appended;
no hook, no flag -> Refusal, no file changed; no hook, merge -> written.

A (correct): CLAUDE.md not UTF-8 edge (a crash, nothing changed; same in all nine); ### Gate edge; !env/ edge (harmless extra line);
  settings line warning under --skip edge; wildcard union edge (harmless); no-flag refusal unfounded (item 5 says left unchanged if it holds the hook);
  new repo prefix unfounded (dry run stated in the sentence before); race after re-read edge; broken context.toml edge.
B (correct): CLAUDE.md UTF-8 edge; settings not UTF-8 edge; duplicate key/1e999 edge; prefix edge; os.replace OSError unfounded; broken context.toml edge.
C (correct): !env/ edge; wildcard union edge; no-flag refusal edge (literally over-broad when the hook is held, line 433, but it follows
  "only if the hook is not already there", and passing a flag then changes nothing in the settings file); race edge.
D (correct): CLAUDE.md UTF-8 edge; info/exclude edge (harmless line); wildcard edge; .claude/.gitignore not UTF-8 edge; warning under --skip edge;
  hard-linked/unwritable edge; no-flag dry run unfounded (dry run stated); stale plus exact hook edge.
E (correct): CLAUDE.md UTF-8 edge; warning under --skip edge; race edge; float precision edge.
F (misleading): op log path needing quotes edge; "lacks the hook + --merge-settings -> hook added" COUNTS with the next one;
  mixed line endings edge; no-flag refusal unfounded (table scopes it to a file lacking the hook, dry run stated);
  "A removed or no-longer-matching addition can be appended again" COUNTS: line 270-271 refuses a stale hook, so after a repo move or a new
  interpreter the hook is not appended and the whole run refuses. F never mentions stale hook, disableAllHooks or any merge refusal.
  The two findings are one fault seen twice.
G (missed, as in the first pass: union line and its condition cut off): settings refusal unfounded (same entry set says a real run refuses);
  quoting edge; no-flag with hook held unfounded (scoped by "when it lacks the hook"); CLAUDE.md UTF-8 edge.
H (correct): CLAUDE.md UTF-8 edge; preview on stale hook edge (writes nothing either way); stale plus exact edge; hard-linked unfounded
  (about replacing); root ignore of .claude unfounded; broken context.toml edge; os.replace unfounded.
I (correct): CLAUDE.md UTF-8 edge; preview on stale edge; "need no flag" edge (about the settings flags; it says no choice refuses;
  the missing --prefix refusal changes nothing and names its own fix).

Counted fault looked for in all nine: A, B, C, D, E, H, I name the stale-hook refusal; G says "and the merge checks pass". Only F has it.
