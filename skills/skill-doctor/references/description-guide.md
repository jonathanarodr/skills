# Grading a description (check C3)

The description is the only text an agent sees before choosing a skill. Grade
each one on four questions. Any "no" is a warning with a concrete rewrite.

1. **What** - does it name the concrete job and the objects it works on
   ("fill PDF forms, merge PDFs") rather than a vague area ("helps with documents")?
2. **When** - does it list the situations or phrasings that should trigger it,
   including ones where the user does not name the skill or file type?
3. **Boundary** - if a neighbouring skill exists, does it say what is *not*
   covered ("not for creating new skills; use skill-creator")?
4. **Voice and size** - third person ("Validates...", not "I validate" or "You
   can"), no XML, ideally under ~500 characters unless the trigger surface
   genuinely needs more.

## Patterns

Weak: `Helps with skills.`
Better: `Validates Agent Skills folders: frontmatter, naming, size, broken links
and overlap. Use when asked to lint, audit or review a skill, or before publishing
one. Not for writing a new skill.`

## Pitfalls

- Keywords only, no situations: matches by accident, misses paraphrases.
- Too broad: steals requests from neighbouring skills.
- Workflow details in the description: they belong in the body and cost context
  in every session.
- Pushy all-caps ("ALWAYS use this"): raises false triggers without raising
  correct ones.

To measure triggering instead of guessing, run a should/should-not trigger set
(see the repo's `evals/triggers.json` for an example).
