# Proposed journal and research-course submission

**Proposed venue:** ACM Journal of Experimental Algorithmics (JEA).
The work is about exact discrete algorithms, engineering effective implementations, and measuring their behavior across distinct structural graph regimes. JEA is an appropriate specialist research venue because its focus is the empirical study of algorithm design, implementation and performance. It is a better conceptual fit for a careful comparative algorithmics study than a venue requiring a new general complexity bound or a production-scale network analysis application.

- Journal home and author information: https://dl.acm.org/journal/jea
- ACM manuscript preparation: https://www.acm.org/publications/authors/submissions
- Official ACM LaTeX source template and format instructions: https://www.acm.org/publications/proceedings-template and https://www.ctan.org/pkg/acmart

The article uses the actual ACM `acmart` class, `acmsmall` single-column layout, ACM Reference Format and ACM CCS descriptions. JEA is an `acmsmall` journal. The `nonacm` option suppresses invented publication metadata: this is a course manuscript, not an accepted or published ACM article. Prior to submission, consult the journal's live author instructions for any manuscript-format, anonymity, review, artifact, disclosure and submission requirements; use the prescribed review mode (ACM's generic review manuscript option is `manuscript`) rather than presenting the course-format PDF as an accepted version.

## Lab 9–12 deliverable crosswalk

| Requirement | Location |
|---|---|
| Problem, contribution and findings in abstract | Abstract |
| ACM and AMS classifications | First page |
| Introduction, related work, gaps, questions and outline | Sections 1–2 |
| Formal model, original approach and algorithms | Sections 3–5 |
| Step-by-step small example | Section 6, four-cycle |
| Artificial and real benchmark validation, data provenance | Sections 6–8, data/ and results/ |
| Comparisons, research questions, conclusions, future directions | Sections 8–10 |
| Complete bibliography | References |
| Prestigious venue and justification | This note; ACM formatting in PDF |
| Code and manuscript in version control; history | Git bundle and GIT_HISTORY.txt |

## Before a real submission
This is a substantial first research manuscript, not evidence that the paper meets a journal's acceptance standard. The screening timings were obtained on concurrent pinned lanes, and not every configuration was repeated. Full-size sparse real-world graphs beyond 256 vertices remain unsupported by the current engine; the Enron experiments use induced subgraphs. Further literature review is necessary to establish originality relative to the complete exact-counting literature. Repeat all main experiments on a controlled system and extend the comparator suite and support-budget study. The journal's submission policies should be checked with the supervisor. The source and history should be reviewed and pushed by the researcher to the intended repository; the local bundle is provided without a remote push. The history is not a fabricated record of weekly work.
