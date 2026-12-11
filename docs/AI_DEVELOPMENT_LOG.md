# Genuine AI development record

| Stage | Prompt/source | Recorded response and decision |
| --- | --- | --- |
| Lab 1 | The original prompt in the Lab 1 PDF asks for 6–8 entities, relationships and important rules for a university subscription tracker. | Lab 1 records a seven-entity response, six relationships and ten initial rules. The team added Notifications and expanded the rules. The source contains a summary of the response. |
| Lab 2 | Lab 2, page 8, records the November 22, 2026 prompt to check PKs, FKs, Crow's Foot, constraints, duplicate billing periods and another user's payment. | The recorded feedback retained eight tables at that stage, required paid_at for Paid and recommended an ownership-gated confirmation that corrects amount/currency for Pending. The final implementation uses those safeguards in MySQL. |
| Final implementation | The December 4, 2026 master prompt in the project chat asked Codex to read the three PDFs and implement and verify SubTrack. It supplied the instructor's four comments and the required deliverables. | This development session generated the final implementation and genuine CLI, integration and browser evidence. The first integration run exposed a Connector/Python result iterator assumption. After repairing the harness, a fixture interaction revealed that an earlier reminder refresh had delivered the row selected for fault injection. The fault test now uses an independent pending reminder. Actual successful results are in the evidence directory. |

The private references and full master prompt contain personal information. The public log retains a provenance summary. The [genuine final DDL audit by independent ChatGPT](SubTrack_Phase3_Independent_AI_Audit.md) is retained verbatim. The squad representative confirmed that all four members approved their own individual critiques of the independent audit. The four approved paragraphs are included in the private final report. The public record retains the AI prompts and outcomes below and the complete independent audit.

## Prompt and response excerpts

**Lab 1 prompt.** “We are planning a database project called SubTrack for our Database Systems I course. The system will help users manage their subscriptions, track payments, and monitor renewal dates. Suggest 6–8 relational database entities, explain their relationships, and identify important business rules. Keep the design realistic and suitable for a university database project. Avoid unnecessary complexity.”

**Lab 2 prompt.** “Can you review the ER diagram we made for SubTrack? We have eight tables from Assignment 1. Please check the primary keys, foreign keys, Crow's Foot relationships and the NOT NULL, UNIQUE and CHECK rules. Also check two payment problems: paying twice for the same billing period and a user trying to confirm another person's subscription payment. Explain the mistakes in simple terms and suggest fixes without adding unnecessary tables.”

**Final implementation prompt excerpt.** “Execute a real concurrency test using two independent database connections attempting to confirm the same subscription and billing period.” It also requested that the app preserve already-confirmed records and roll back partial changes.

**Codex progress response after that test.** “The nine live MySQL integration cases passed. Two independent confirmation requests contended for the same subscription row. One confirmed the payment and issued receipt 98, and the other returned duplicate.” The original result is in [mysql-integration.txt](evidence/mysql-integration.txt).
