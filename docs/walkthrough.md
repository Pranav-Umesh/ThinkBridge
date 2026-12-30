# Walkthrough recording script (approximately 4 minutes)
Use a clean browser with a fresh local database and fictional accounts. Show the URL and both independent sessions. If using local rules, say so; if using Gemini, demonstrate its displayed source only after confirming an actual live call worked. Do not claim that synthetic comparison values are genuine outcomes.

**0:00–0:25 — Problem and decision**
“I chose coaching without a conversation. ThinkBridge separates the coach's intention from the learner's private reasoning. Coaching should help a person think for themselves, not make the choice for them. I chose a structured platform instead of an open chatbot.”

**0:25–1:05 — Coach**
Create/sign in as Coach. Create Reason with evidence → Work decisions. Explain objective locking, single-use invite and the absence of a message composer. Copy code and explain it is shared separately as an access artefact.

**1:05–2:10 — Learner**
Switch to a separate private browser window. Create learner, join with the code. Complete baseline using fictional answers. Show practice scenario and selected question; complete all three reflections. Explain the AI selector can only pick an approved unused index; local fallback works without a key. The learner writes their own reasoning, no generated answers. Finish follow-up.

**2:10–3:00 — Coach return / privacy**
Refresh coach view. Show progress, coverage baseline and follow-up, and intent audit. Clarify that 0–5 coverage is simply a response-length threshold, not a quality or clinical result. Show that raw answer text is absent. Switch back to learner and download optional blinded assessment packet, showing the private key is separate. Explain why an independent rater and transfer test are needed.

**3:00–3:35 — Technical proof**
Show architecture briefly: React + Tailwind; FastAPI; SQLite; hashed passwords and expiring cookie sessions; validation and role access; optional server-side Gemini. Show test output. Mention mock provider path vs live provider status and actual browser verification status from test-results.txt.

**3:35–4:00 — Trade-offs and next steps**
“I intentionally constrained adaptation and didn't build chat or therapy. The next iteration would test with consenting users and independent raters, add a comparison group, measure transfer, and harden security before deployment. AI helped scaffold, review and test; I checked the results and identified the limits.”

Record the real completed workflow, not a slideshow alone. Upload screen recording as unlisted or viewer-accessible and verify access in a signed-out window. Submit the repository or recording link, one-page PDF, and shared AI conversation. Only say you performed any additional testing after actually doing it.
