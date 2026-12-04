# Submission checklist

The [independent ChatGPT audit](SubTrack_Phase3_Independent_AI_Audit.md) passed the static review of the frozen Phase 3 DDL. Use [the acceptance matrix](REQUIREMENTS_MATRIX.md) for the status of the remaining checks.

## Workbench on the defense laptop

Follow the [one-script procedure](WORKBENCH_VERIFICATION.md), save a screenshot of the result grid and Action Output, then rehearse the lock with [two independent connections](../sql/concurrency_demo/README.md). Keep the screenshots under the ignored `.local/` directory for private report assembly.

## Publish the separate GitHub repository

Choose the GitHub owner and the visibility required by the instructor. Use private visibility with confirmed grader access if the course permits it. Create an empty repository named `SubTrack` under the chosen owner. Leave initialization options for README, license and .gitignore unselected. [GitHub's existing-code guide](https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github?platform=windows)

Open a regular Windows PowerShell in your SubTrack checkout. The managed session can preview the 63 candidate files with a temporary index, while writes to the normal Git index are restricted. Use your approved public author identity and GitHub-provided noreply address. The existing Git author email has not been cleared for public attribution. Use Git Credential Manager's normal sign-in if prompted. [GitHub commit email guidance](https://docs.github.com/en/account-and-profile/concepts/email-addresses)

```powershell
git config --local user.name "<approved author name>"
git config --local user.email "<GitHub noreply address>"
git add -- .gitignore .env.example AGENTS.md README.md requirements.txt app docs scripts sql tests
git diff --cached --check -- . ':(exclude)docs/SubTrack_Phase3_Independent_AI_Audit.md'
git diff --cached --name-only
git commit -m "Prepare SubTrack coursework submission"
git remote add origin https://github.com/OWNER/SubTrack.git
git remote -v
git push -u origin main
```

Run the commit and push only after the staged list contains the reviewed project files. If files changed since the Phase 4 scan, verify the changes before publishing. Open the GitHub link as the intended reviewer and confirm that README, SQL, ERD and audit are accessible. For a private repository on a personal account, invite the grader's GitHub account if required. [GitHub collaborator instructions](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/repository-access-and-collaboration/inviting-collaborators-to-a-personal-repository)

## Collect reflections and finish the submission

Share the audit and [four role prompts](REFLECTION_QUESTIONS.md) inside the squad. Each person returns one original paragraph under their assigned role. Collect the four in one private document using the order BO, DD, AID and CED. Keep signatures, names and course identifiers in the private submission materials as applicable. Ask the instructor whether email masking and internal receipt numbering meet the rubric for SubTrack's scope. Record the actual answer.

Provide the four paragraphs, published URL, Workbench evidence, and any instructor response for [final report assembly](REPORT_ASSEMBLY.md). Verify the repository link on page 1, submit the PDF through the course channel, and rehearse the [defense](PRESENTATION_GUIDE.md).
