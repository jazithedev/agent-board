# Jazi's Agent Board

A terminal board over Claude Code sessions and the pull requests they produce. This glossary fixes the words for what a session shows about its work.

## Language

**Tag**:
A short marker beside a session's title. The board adds some itself, and the user adds others by hand.
_Avoid_: Label, badge

**Worked on**:
How a session relates to a **Pull Request** it opened, reviewed or merged, or to a **Pull Request** or **Ticket** it was started for or made a branch for. Only this relation earns a **Tag**.
_Avoid_: Mentioned, linked, related

**Mentioned**:
How a session relates to a **Pull Request** or **Ticket** that only appears in its text, such as a link in a pasted log. It earns no **Tag**.

**Ticket**:
A unit of planned work in a tracker: a Jira issue, a GitLab work item or a GitHub issue.
_Avoid_: Issue, work item, task

**Pull Request**:
A proposed change in the session's own repository, on GitHub or GitLab. One in another repository earns no **Tag**.

**Category**:
The one heading a session is listed under, saying what it needs next.
_Avoid_: Group, status, section

**Draft**:
A **Pull Request** that is not published: it asks nobody for a review yet.
_Avoid_: Unpublished, WIP

**Self-reviewed**:
How a **Pull Request** stands once a session ran the user's code review skill on it. Commits made after that review do not undo it.
_Avoid_: Checked, reviewed

**Approved**:
How a **Pull Request** stands once its reviewers said yes. Being **Self-reviewed** does not make it **Approved**.
_Avoid_: Ready to merge

**Ready for pull request**:
The **Category** of a session that delivered commits and still needs its **Pull Request** opened or **Self-reviewed**.

**Ready to merge**:
The **Category** of a session whose **Draft** is **Self-reviewed**.
_Avoid_: Approved
