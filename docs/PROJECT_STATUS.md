# Project status

The SubTrack application and schema are frozen. The private final report is assembled, and the squad representative confirmed that all four members approved their own audit critiques. Course submission and the live defense have yet to be confirmed. Instructor acceptance of the privacy and internal receipt-numbering scope remains unconfirmed.

## Completed verification

- Phase 3 passed 11 MySQL integration cases and five Streamlit workflow groups against a fresh schema. The seed and analytical queries ran, the physical ERDs were generated from MySQL metadata, and the migration preserved existing payment and receipt records. [Test report](TEST_REPORT.md)
- The independent ChatGPT audit passed its static review of the final DDL and reviewed the recorded test evidence. [External audit](SubTrack_Phase3_Independent_AI_Audit.md)
- On December 4, 2026, the manual Workbench 26 check matched the expected fresh-schema counts and produced Paid and duplicate results in two independent GUI sessions, with one receipt issued. The final grid and visible output were captured. The full intermediate output and GUI wait duration were not captured. Separate recorded tests measured the lock wait. [Workbench procedure and evidence summary](WORKBENCH_VERIFICATION.md)
- The repository is public and was verified by an anonymous clean clone. [GitHub repository](https://github.com/alibiten/SubTrack) and [publication evidence](evidence/phase5-publication.txt)

Use the [README](../README.md) to reproduce setup, the [requirements matrix](REQUIREMENTS_MATRIX.md) to locate evidence and the [submission checklist](SUBMISSION_CHECKLIST.md) for the remaining academic steps.
