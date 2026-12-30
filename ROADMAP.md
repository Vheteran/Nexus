# NEXUS Release Roadmap

NEXUS will develop through five progressive releases. Each release adds capability to a stable foundation; later versions do not replace the original purpose of the project.

## Release principles

1. **Finish the current version before starting the next major version.**
2. A version may be refined while it is in progress, provided the changes support its agreed objectives.
3. Each release needs working features, passing tests, completed acceptance scenarios, documented limitations and demonstrated stability.
4. Keep the implementation as lightweight as reasonably possible for the current requirements.
5. Preserve candidate control: explicit approval is required before every consequential external job submission.
6. Never invent candidate information or bypass website security controls.
7. Learning and adaptation must be controlled, testable and reversible; NEXUS must not silently rewrite its own source code.

---

## V1.0 — Lightweight Foundation

**Target: 31 January 2027**  
**Status: In progress**

### Objective

Deliver the first genuinely useful version of NEXUS: a lightweight agent that can support a complete job application workflow with essential AI assistance and controlled automation.

### Planned capabilities

- Candidate profile and fact management.
- Job discovery from supported sources.
- Duplicate detection and job storage.
- Job matching and skill-gap analysis.
- CV-content proposals and cover-letter drafting.
- Recruitment-question answering based on candidate-provided facts.
- Clarification when information is missing, ambiguous or outside the agent's supported capabilities.
- A defined, permitted application route, with a safe fallback for unsupported workflows.
- Explicit candidate approval before every final external submission.
- Application status tracking.
- A basic user interface for the core workflow.

### V1 acceptance scenarios

V1 must demonstrate that a candidate can:

1. Add and review their profile information.
2. Discover or add a job and avoid creating a duplicate.
3. See an understandable assessment of job suitability and skill gaps.
4. Generate and review application materials grounded in their profile.
5. Get truthful answers to supported recruitment questions, with uncertain questions escalated for input.
6. Review a completed application before submission.
7. Explicitly approve the final submission, or decline it.
8. Have the application outcome/status recorded.

At least one supported real-world application route must be exercised end to end. If a website or workflow cannot be handled safely or permissibly, NEXUS must stop and explain the limitation rather than bypass controls.

### V1 completion gate

- All agreed V1 acceptance scenarios pass.
- Automated tests pass.
- The end-to-end workflow has been exercised.
- Submission approval is enforced and tested.
- No critical defects remain open.
- Setup instructions and known limitations are documented.

**V2 work starts only after this gate is met.**

---

## V2.0 — Enhanced Intelligence

**Status: Planned — starts after V1 completion**

### Objective

Improve the quality of NEXUS's reasoning and its ability to understand application context.

### Direction

- Better interpretation of job descriptions and candidate requirements.
- More capable contextual recruitment-question handling.
- Improved reasoning across multi-step application workflows.
- Better confidence handling and explanations for decisions.
- More robust handling of varied job and application formats.

V2 improves the intelligence of the existing agent; it does not change NEXUS into a different product.

---

## V3.0 — Adaptive Learning

**Status: Planned**

### Objective

Enable NEXUS to improve from corrections, feedback and application outcomes in a controlled and measurable way.

### Direction

- Capture candidate corrections and preferences.
- Reuse approved answers and workflow knowledge where appropriate.
- Learn from application outcomes without treating correlation as proof.
- Evaluate changes against test cases before adopting them.
- Keep learned information reviewable, versioned and reversible.

---

## V4.0 — Advanced Automation

**Status: Planned**

### Objective

Expand the range and reliability of recruitment workflows NEXUS can handle.

### Direction

- Support additional permitted job platforms and application routes.
- Improve browser-based workflow handling where allowed.
- Recover safely from expected workflow variations.
- Escalate CAPTCHAs, security checks, ambiguous declarations and unsupported steps to the candidate.
- Improve workflow observability and recovery.

Automation must remain within platform rules and candidate-approved permissions.

---

## V5.0 — Mature Agent

**Status: Planned**

### Objective

Bring the system's intelligence, adaptation and automation together into a mature, dependable job application agent.

### Direction

- More consistent end-to-end performance across supported workflows.
- Stronger reliability, monitoring and recovery.
- Well-tested integrations and modular provider support.
- Clear controls over candidate data, permissions and learned behaviour.
- Evidence-based evaluation of application workflow quality.

---

## Scope discipline

The five releases describe a progression, not five separate products. Improvements within a release are welcome when they help meet that release's objectives. New capabilities that belong to a later release should be recorded for that release rather than continually expanding the current one.

Dates for V2–V5 will be set when the preceding release is complete and the next release is properly scoped.
