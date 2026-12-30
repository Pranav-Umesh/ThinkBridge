# Development decision log
Date: 30 December 2026. This is a record of choices made during the AI-assisted implementation, not a fictional record of user research. Pranav should review, run and challenge the implementation before representing it as his submission.

| Decision | Rationale / rejected option | Consequence |
|---|---|---|
| Choose problem 1 | Closely matches Wysa's conversational product focus; avoids needing a Slack workspace and permissions. | Enables a local full-stack, two-role review. |
| Start with work/study/everyday scenarios, one skill per plan | Avoid sensitive self-disclosure and a sprawling programme editor. | Limited flexibility; more contexts can be reviewed and added later. |
| Structured coach objectives rather than arbitrary coach prose | An open instruction channel could hide messages, bias or answer suggestions. An AI summarizer could drift. | No direct channel; intent reduced to selected catalog skill and context. |
| Allowlisted question selection, not a general chatbot | A generative chatbot could hallucinate, produce answers or say something unrelated. | AI only reorders three approved prompts; substantially less flexible but testable. |
| Fallback ordered by brief/detailed response signal | Avoid blocking the demo on API credentials or latency, and avoid sending raw text. | Length is a limited adaptation signal; not semantic interpretation. Label every source. |
| Single-use invite | Avoid a directory containing personal data; a code provides minimal coordination. | Sharing a code externally is a necessary setup artefact. No messaging inside the app. |
| No coach access to raw learner text | The learner should not feel monitored; Wysa context calls for minimizing data. | Coach can see stage, aggregate coverage, intent-check results. No individual qualitative feedback. |
| Coverage proxy rather than fake quality metrics | Word-count completeness is reproducible and quick but insufficient to measure thinking quality. | Explicitly label proxy; no invented accuracy or efficacy. |
| Add blinded independent review export | Compare baseline/follow-up reasoning against fixed anchors without revealing order. | Manual, optional consent-based step; no calibrated rater or actual trial yet. |
| SQLite + cookie sessions + same-origin compiled React app | Local startup is simpler than separate services or cloud infrastructure. | Suitable for demo; production security/privacy work remains. |
| No reminders, retries, chat, therapist persona or custom model training | Out of scope for the core problem. | Less polish, more focus on an end-to-end workflow. |
| Tests include mocked Gemini | Live key not supplied. Validate the trust boundary and fallback deterministically. | No claim that a real account/provider request was validated. |

## AI assistance and verification
AI helped compare problems, propose the product, scaffold full-stack source, create a constrained selector, write test cases and documentation. The implementation was inspected for role checks, state transitions, data disclosure and incorrect use of self-reported improvement. Generated code was run and test outcomes were recorded in test-results.txt. The initial suggestion of AI-generated free-form questions and a 0–100 quality score was rejected in favour of an allowlisted question index and explicitly limited completeness proxy. A blinded manual rubric was added because proxy changes cannot establish independent reasoning improvement. No interviews, real human scoring or live Gemini evaluation took place. The reviewer should see this conversation and the tests, not artificial claims of a wholly unaided build.

## Implementation checkpoints
1. Built backend authentication, ownership checks, schema, plan state machine and constrained question selector.
2. Built accessible role-specific React pages and connected real API calls. Compiled production assets.
3. Executed nine API tests, including privacy, role checks, invalid input, retries, state transitions, deletion and mocked Gemini validation.
4. The first browser launch failed because the system Chromium binary was absent; the official Playwright browser download was blocked (HTTP 403). Obtained a separate Chromium binary through the available npm package. Initial server connection failed in separate command sessions; starting the local test server in the same command fixed it.
5. Ran the full fictional two-session browser workflow, inspected the rendered coach dashboard, added a visible refresh control and sticky desktop navigation, and added an optional blinded export. Rebuilt, reran nine API tests and the browser workflow including export/key separation. All final checks passed.
6. Prepared one-page brief, reproducible setup directions, limitations, proposed pilot and recording script.

## Subsequent applicant checks
The applicant ran the application locally, completed both role workflows using AI-assisted sample inputs, and confirmed the dashboards displayed completion and 5/5 coverage at both assessment stages. A live-key attempt triggered fallback. The key was removed; the local rules remain the dependable review path. These are functional checks, not evidence of improved reasoning.
