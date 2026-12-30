# ThinkBridge — Coaching without a conversation
Wysa Technical Product Intern assignment | Problem 1 | Pranav Umesh

**Problem:** Coaching often requires an ongoing conversation, and a coach or AI can inadvertently tell a learner what to think. ThinkBridge aims to make the learner practise a chosen reasoning skill independently while preserving coach intent.

**What I built:** A local multi-user prototype with React, Tailwind, FastAPI and SQLite. A coach selects a reasoning objective and context, creates a single-use invite, and sees only structured progress. The learner claims it separately, answers a baseline scenario, completes three guided reflections and tackles a matched follow-up. There is no chat, free-form coach messaging or direct answer generation. The optional Gemini selector receives only catalog information and a brief/detailed signal; it returns a validated unused question index. Local rules work when the key is unavailable.

**Key decisions:** Fixed objectives keep intent auditable and prevent disguised coach messages. Question selection instead of generation limits drift and answer-giving; it sacrifices personalization. Role-separated sessions and API ownership checks keep raw reflections private to the learner; text is not sent to Gemini. I chose a minimal local workflow, rather than public deployment or a therapist persona. The tool is for fictional thinking-skills practice, not mental-health treatment.

**Measurement:** Track task completion and a transparent 0–5 response-coverage proxy (one point per answer of at least five words). It is not a quality metric. A learner can export baseline/follow-up responses in randomized order, with a separate private key and anchored 0–2 rubric across five reasoning dimensions. An independent rater can assess quality without knowing order. No real-user data or efficacy claims are presented.

**Assumptions and next steps:** One learner per plan, one skill at a time, fictional scenarios and consenting adults; matched scenarios are not validated. Next, test usability with consent, introduce counterbalanced scenarios and a control group, measure blinded quality on delayed transfer tasks, and harden privacy, security and retention before hosting. Gemini was tested via mocks, not live credentials. AI helped ideate, scaffold and test; I replaced unconstrained generation and invented quality scores with explicit guardrails and transparent measurement.

**Review:** Run the source locally with the README, inspect test-results.txt and watch the recorded walkthrough. Verify your own understanding and update this draft before submission.
