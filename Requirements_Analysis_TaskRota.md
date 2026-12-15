# Software Engineering — Requirements Specification

## Cover Page

| Field | Details |
|---|---|
| **Course** | ISE 304 — Software Engineering |
| **Report name** | Requirements Specification |
| **Project title** | TaskRota – Shared Job & Task Manager |
| **Group name / number** | TaskRota / 6 |
| **Group members** | Kaan Gürsu — 150240201, Zeynep Sude Genç — 150230204, Ahmet Selim Çakmak — 150240702, Zümra Aydoğan — 150230202, Nehir Güneş Aydemir — 150230221, Esra Gürses — 150150213 |
| **Instructor** | Abdullah Cihan Ak |
| **Submission date** | 2026-12-15 |
| **Document version** | 2.0 |
| **Repository** | https://github.com/AhmetSCakmak/TaskRota |

---

## Change Log

| Version | Date | Author(s) | Section(s) affected | Change type | Description of change |
|---|---|---|---|---|---|
| 1.0 (v1) | 2026-11-24 | TaskRota group (all members) | 1–3 | Added | First version: introduction, FR-01–FR-51, non-functional requirements, user types, personas, SC-01–SC-11, use case diagrams and UC-01–UC-23. |
| 1.0 (v2) | 2026-11-24 | TaskRota group (all members) | 1, 2.1, 2.2, 3 | Updated | Aligned with the UI draft: effort ratings, planning horizon, turn holder, calendars, two-way swaps and clearer rules for overdue jobs, skips and request expiry. |
| 1.0 (v2) | 2026-11-24 | TaskRota group (all members) | 2.1, 2.3, 3.2, 3.4 | Added | FR-52–FR-58, SC-12, UC-24–UC-26 and the list of changes relative to the Project Plan. |
| 2.0 | 2026-12-15 | TaskRota group (all members) | Change Log; 4 User Interface Model; 5 Flow Diagrams | Added | Ten screen mock-ups with explanations, data model, data considerations and data flow diagrams for Levels 0–2, as required by the new report template. |
| 2.0 | 2026-12-15 | TaskRota group (all members) | 1 Introduction | Updated | Description of the document extended to Sections 4 and 5. |
| 2.0 | 2026-12-15 | TaskRota group (all members) | 3.2 User Scenarios | Updated | Persona table changed to the new template format. User story IDs US-01–US-41 added so that screens can refer to them. The scenario overview table is kept. |
| 2.0 | 2026-12-15 | TaskRota group (all members) | 3.2 (SC-05) | Updated | The job offered in return is now "Clean the kitchen" on Thursday; the bins job is always on Monday (SC-03). |
| 2.0 | 2026-12-15 | TaskRota group (all members) | 3.3.7 | Updated | Diagram and notes corrected to match FR-17 and FR-28: accepting a request does not change the rotation, and requests expire when the instance is done or its period ends. |
| 2.0 | 2026-12-15 | TaskRota group (all members) | 2.1 notes, 2.3 | Updated | Calculation of the effort-share preview clarified (FR-29); the new place of the weekly summary added to the changes relative to the Project Plan. |

---

## 1. Introduction

**Project overview.** Groups that share responsibilities — housemates, dorms, student clubs, university project teams, volunteer groups and small offices or shops — usually divide recurring work (cleaning, opening shifts, meeting notes) through chat messages or paper lists. As a result it is often unclear who is responsible for what, and recurring jobs fall unevenly on the same people. TaskRota is a cloud-hosted web application in which users create or join groups, define one-time and recurring jobs, see the jobs assigned to them in a list and in a calendar, and mark them as done. Recurring jobs rotate fairly and automatically among group members, and members can swap jobs with each other or ask to skip a turn. Every job has an effort rating from 1 to 5, so fairness is measured by effort as well as by the number of jobs. An AI assistant lets users create jobs by describing them in plain language, suggests a category and an effort rating for every job, and writes a short weekly summary of how fairly work is being shared. The system is a REST service (Python/FastAPI, PostgreSQL) with a React/TypeScript frontend, developed test-first and deployed on Render or Railway.

**Purpose of this document.** This Requirements Specification turns the scope agreed in the **Project Charter** and the tasks (`T-01`–`T-14`), deliverables (`D-01`–`D-07`) and work-breakdown activities (`WBS-1.1`–`WBS-14.4`) of the **Project Plan (v1.0, 2026-11-03)** into verifiable functional and non-functional requirements and use cases. It also describes the user interface with mock-ups and models the stored data and the data flows. It is aligned with the team's UI draft (*TaskRota – My Jobs*: the screens My jobs, My calendar, History & stats, Swap requests and the group page). Features that the UI draft adds to the Project Plan are specified here and listed in Section 2.3 together with the WBS activities they extend. The document is the reference for the product owner (Ahmet Selim Çakmak) and the instructor to confirm the scope, for developers to implement features test-first, and for the QA lead to derive acceptance and system tests. Optional-scope items of the Project Plan (AI swap-partner suggestion, AI checklists, push notifications, dark mode/localization, CSV export) and out-of-scope items (native mobile apps, payments, chat, external integrations, third-party login, autonomous AI actions, own model training) are **not** specified here.

**Definitions used in this document.**

| Term | Meaning |
|---|---|
| Group | A set of users who share jobs (e.g. a flat, a club). A user may belong to several groups. |
| Owner | The member who created a group (or to whom ownership was transferred); has extra management rights. |
| Job | A job definition: title, description, due date or frequency, effort rating, optional category. One-time or recurring. |
| Effort rating | An integer from 1 (very light) to 5 (very heavy) that every job carries (default 2). It is suggested by the AI, can be changed by the user, and is copied to each instance. |
| Job instance (turn) | One concrete occurrence of a job with a due date/time, an effort rating, an assignee (none for an unclaimed one-time job) and a status: *unassigned*, *assigned* or *done*. A one-time job has exactly one instance. |
| Open job | A one-time job whose instance is *unassigned*; it is shown in the group's open jobs until a member claims it. |
| Overdue | An instance whose due date/time has passed and that is not *done*. Overdue is derived whenever data is read; it is not a stored status. |
| Period | The interval of a recurring job: one day, one week or one month. |
| Current period (of a group) | The current calendar week (Monday–Sunday) in the group's time zone; used by the group page and weekly statistics. |
| Planning horizon | How far ahead instances of recurring jobs are generated and assigned (proposed: 5 weeks, so that a month view of the calendar is filled). Future instances inside the horizon appear in the calendars and can be swapped. |
| Rotation | The ordered list of group members who take turns on a recurring job. |
| Turn holder | The member the rotation gave an instance to. A swap or a skip changes the assignee of an instance, not its turn holder. |
| Swap | An accepted request in which one member takes over another member's instance, optionally giving one of their own instances in return. |
| Skip | An owner-approved request in which the assignee gives up one turn of a recurring job; the instance is reassigned and a *skipped* history entry is recorded for the requester. A skip is not an instance status. |
| Effort points / effort share | A member's effort points are the sum of the effort ratings of the instances they completed in a period. Effort share = the member's points ÷ all members' points; the fair share is 100 % ÷ the number of members. |
| AI draft | A structured job proposal produced by the LLM from free text; never saved without user confirmation. |

**Structure of the document.**
- **Section 2 — System Requirements:** functional requirements (`FR-01`–`FR-58`) linked to Project Plan tasks and deliverables, non-functional requirements (`NFR-01`–`NFR-14`) with measurable verification, and the changes relative to the Project Plan (Section 2.3).
- **Section 3 — Use Cases:** user types and actors (`UT-01`–`UT-08`), personas (`P-01`–`P-05`), user scenarios (`SC-01`–`SC-12`) and user stories for every WBS activity, use case diagrams for the whole system and for each major functionality, and detailed use cases (`UC-01`–`UC-26`) with alternative and exception flows, plus a coverage matrix showing that every Project Plan task is covered.
- **Section 4 — User Interface Model:** ten screen mock-ups (`UI-01`–`UI-10`) mapped to user stories, Project Plan components, requirements and use cases.
- **Section 5 — Flow Diagrams:** the entity–relationship model of the database, data formats and exchange mechanisms, and data flow diagrams for Levels 0, 1 and 2.

---

## 2. System Requirements

### 2.1 Functional Requirements

Priorities use MoSCoW: **Must** = required for the in-scope release, **Should** = in scope but may be simplified if the critical path is at risk (see Project Plan R-09/R-12).

| Requirement ID | Related task ID(s) | Related deliverable ID(s) | Functional requirement (natural language) | Priority | Verification / acceptance condition |
|---|---|---|---|---|---|
| FR-01 | T-01 | D-01, D-02, D-03 | The system shall allow a visitor to register an account with first name, last name, e-mail address and password, shall reject an e-mail address that is already registered, and shall store the password only as a bcrypt hash. | Must | API test: valid registration returns 201 and the user row holds a bcrypt hash, not the plain password; second registration with the same e-mail returns 409. |
| FR-02 | T-01 | D-01, D-02 | The system shall issue an expiring JWT access token when a registered user logs in with a correct e-mail and password, and shall reject wrong credentials with a message that does not reveal which field was wrong. | Must | API test: correct credentials return a token with an `exp` claim; wrong password and unknown e-mail both return 401 with the same message. |
| FR-03 | T-01 | D-01, D-02 | The system shall end the user's session when the user logs out by removing the token from the client, and shall reject requests to protected endpoints that carry a missing, malformed or expired token. | Must | E2E test: after logout, protected pages redirect to login; API test: expired/forged token returns 401. |
| FR-04 | T-01 | D-01, D-02 | The system shall allow a logged-in user to view and edit their profile (name, e-mail, e-mail reminder preferences) and to change their password after re-entering the current password. | Must | API/UI test: profile changes are persisted; password change with a wrong current password returns 400 and leaves the old password valid. |
| FR-05 | T-02 | D-01, D-02, D-03 | The system shall allow a logged-in user to create a group with a name, shall make the creator the group owner, and shall generate a unique invite code for the group. | Must | API test: new group returns an invite code; creator has role *owner*; 1,000 generated codes contain no duplicates. |
| FR-06 | T-02 | D-01, D-02 | The system shall add a logged-in user to a group as a member when the user enters a valid invite code, and shall reject invalid codes and users who are already members. | Must | API test: valid code → 200 and membership row; invalid code → 404; repeat join → 409. |
| FR-07 | T-02 | D-01, D-02 | The system shall allow a member to leave a group; an owner who is not the only member shall first transfer ownership to another member, and an owner who is the only member deletes the group instead (FR-55). | Must | API test for each case: member leaves; owner blocked until transfer; the sole owner is offered deletion instead of leaving. |
| FR-08 | T-02 | D-01, D-02 | The system shall allow a group owner to remove another member from the group. | Must | API test: owner removal succeeds; the removed user can no longer access the group (404). |
| FR-09 | T-02 | D-01, D-02 | The system shall show a logged-in user the list of all groups they belong to and, for each group, its members, their roles and the invite code. | Must | UI test: a user in two groups sees both; member list matches the database. |
| FR-10 | T-03 | D-01, D-02, D-03 | The system shall allow a group member to create a job in that group with a required title, an optional description, an optional category, an effort rating from 1 to 5 (default 2), a type (one-time or recurring) and a due date/time (one-time) or start date, due time and frequency (recurring). | Must | API test: valid job is stored with its effort rating; missing title or due date, or an effort rating outside 1–5, returns 422 with a field-level error. |
| FR-11 | T-03 | D-01, D-02 | The system shall allow the creator of a job or the group owner to edit the job's title, description, category, effort rating, due date and assignee; changes to a recurring job shall apply to future, not-done instances only. | Must | API test: edit by creator/owner succeeds, by another member returns 403; completed instances keep their old values, including effort. |
| FR-12 | T-03 | D-01, D-02 | The system shall allow the creator of a job or the group owner to delete a job after confirmation; deleting a job removes its not-done instances but keeps completed instances in the history. | Must | API test: job and its not-done instances removed; completed instances still returned by the history endpoint. |
| FR-13 | T-03 | D-01, D-02 | The system shall allow the creator of a one-time job to assign it to a specific group member or to leave it unassigned. | Must | API test: assigned job appears in the assignee's "My jobs"; unassigned job has status *unassigned* and appears in the group's open jobs. |
| FR-14 | T-03 | D-01, D-02 | The system shall list the open jobs of a group on the group page with title, due date and effort rating, shall show on "My jobs" how many open jobs the user's groups have with a link to them, and shall assign a job to the first member who claims it. | Must | Concurrency test: two simultaneous claims → exactly one succeeds, the other receives 409 "already claimed"; UI test: the open-job count on "My jobs" matches the database. |
| FR-15 | T-04 | D-01, D-02, D-03 | The system shall allow a member to define a recurring job with a frequency of daily, weekly or monthly, a start date, a due time within the period, and the rotation participants (all current members by default). | Must | API test for each frequency: job saved with the correct rotation list. |
| FR-16 | T-04 | D-01, D-03 | The system shall automatically generate one job instance for every period of every active recurring job within the planning horizon (proposed: the next 5 weeks), shall extend the horizon as time passes, and shall never create more than one instance for the same job and period, even when generation runs more than once. | Must | Scheduler test: after generation every period inside the horizon has exactly one instance per job; running the generator twice and after a simulated restart creates no duplicates. |
| FR-17 | T-04 | D-01 | The system shall make the turn holder of each new instance of a recurring job the rotation participant whose most recent turn of that job (past or already generated) is the oldest; participants without a turn come first, and ties are broken by the fewest total turns of that job, then by the order in which members joined the rotation. Swaps and skips change the assignee of an instance but not whose turn it was. | Must | Unit tests of the pure rotation function for 1–10 members over 20 periods without swaps or skips: no member gets a second turn before every member had one; with swaps and skips the turn order stays the same. |
| FR-18 | T-04 | D-01 | The system shall update the rotation when a member joins, leaves or is removed from a group: a new member is added to the rotation of every recurring job that uses all members, future instances inside the planning horizon that were not swapped are re-planned by the rule in FR-17, and future instances assigned to a departing member are reassigned by the same rule. | Must | Rebalancing tests: after join/leave/remove, no future instance belongs to a non-member and the new member gets a turn within one full rotation cycle. |
| FR-19 | T-05 | D-01, D-02 | The system shall show a logged-in user a "My jobs" page with: counts of instances due today, due this week, overdue and done this month; a list of all instances assigned to them across all groups, grouped into Overdue, Today and Later this week and sorted by due date, each showing title, group, frequency, the next member in the rotation, effort rating and due date/time; filters by group and by type (recurring / one-time); and instances done today kept in the list, struck through, with their completion time. | Must | UI/API test: a user in two groups sees instances from both, correctly grouped, sorted, filtered and counted. |
| FR-20 | T-05 | D-01, D-02 | The system shall show each group member a group page (group overview) with the group name, the user's role, the number of members and recurring jobs, the current period and its instances (in the group calendar of FR-58, or as a list if the calendar is cut), the group's open jobs with a "Claim" action, and the member list with each member's role and effort share of the current month. | Must | API test: the page data contains all and only the group's instances and members; effort shares equal hand-calculated values. |
| FR-21 | T-05 | D-01, D-02 | The system shall allow the assignee of an instance to mark it as done and shall record the completion time. | Must | API test: assignee → 200 with timestamp; any other member → 403. |
| FR-22 | T-05 | D-01, D-02 | The system shall treat an instance as overdue as soon as its due date/time has passed and it is not done, deriving this when data is read rather than in a scheduled run, and shall highlight overdue instances in "My jobs", the calendars and the group page together with how late they are (e.g. "2 days late"). | Must | Time-controlled test: an instance is returned as overdue one minute after its due time without any scheduler run; UI test shows the overdue style and label. |
| FR-23 | T-06 | D-01, D-03 | The system shall record a history entry for every completed instance (job, member, completion time, effort rating, on time or late with the number of days late, and the original assignee if the instance changed hands by a swap) and for every approved skip (job, requester, *skipped*). | Must | API test: completing an instance creates exactly one history entry with correct fields; an approved skip creates one *skipped* entry for the requester. |
| FR-24 | T-06 | D-01, D-02 | The system shall show group members the completion history of a selected group and period (e.g. last 7, 30 or 90 days or a custom range), switchable between "Everyone" and "Only me", with status labels (on time, N days late, swapped from <member>, skipped) and paging ("Load more"). | Should | API test for each filter and page; UI test displays the filtered list and labels. |
| FR-25 | T-06 | D-01, D-02 | The system shall show statistics for a selected group and period: jobs completed out of jobs due, on-time rate and number completed late, number of swaps and skips, the user's effort share compared with the fair share, each member's effort points and completed jobs against a fair-share line, and the user's completed jobs per category. | Must | Statistics test on a seeded dataset: computed numbers equal the expected values. |
| FR-26 | T-07 | D-01, D-02, D-03 | The system shall allow the assignee of a not-done instance (overdue included) to send a swap request either to one group member or to everyone in the group, optionally naming one of the target's not-done instances in the same group to take in return or leaving that choice to the target. When a target accepts, the target becomes the assignee of the requester's instance and the requester becomes the assignee of the return instance, if one was named or chosen; a request sent to everyone goes to the first member who accepts. | Must | Workflow tests: after acceptance the assignees of both instances are exchanged (or only the first, if there is no return instance); two simultaneous acceptances of a request sent to everyone → exactly one succeeds; turn holders are unchanged. |
| FR-27 | T-07 | D-01, D-02, D-03 | The system shall allow the assignee of a not-done instance of a recurring job (overdue included) to request to skip their turn with an optional reason; if the group owner approves, the instance is reassigned to the participant that the rule in FR-17 would choose next, excluding the requester, and a *skipped* history entry is recorded for the requester. | Must | Workflow test: an approved skip reassigns the instance, leaves it not done and creates a *skipped* history entry; statistics count it as a skip, not a completion. |
| FR-28 | T-07 | D-01, D-02 | The system shall allow the recipient of a swap or skip request to accept or reject it and the requester to cancel it while it is pending; a pending request shall expire automatically when its instance is done or its period ends (for a one-time job: 24 hours after the due time). | Must | Workflow tests for accept, reject, cancel and both expiry cases; the instance is unchanged after reject, cancel and expiry. |
| FR-29 | T-07 | D-01, D-02 | The system shall provide a "Swap requests" page with the requests waiting for the user (job to take and job to give, group, requester, message, time sent, and how the user's effort share for the month would change if accepted), the requests sent by the user (with "Cancel" while pending), past requests with status (accepted, rejected, cancelled, expired), and a form to send a swap or skip request; the number of requests waiting for the user shall be shown as a badge in the navigation, and the newest one also on "My jobs" with "Accept" and "Decline". | Must | UI test: lists, badge count and effort-share preview match the database state. |
| FR-30 | T-08 | D-01, D-05 | The system shall allow a user to view, create, edit or delete jobs, instances, history and statistics only in groups the user belongs to. | Must | Authorization suite: every group-scoped endpoint returns 404 for a non-member. |
| FR-31 | T-08 | D-01, D-05 | The system shall restrict marking an instance as done to its assignee, and restrict removing members, approving skip requests, transferring ownership, regenerating the invite code, renaming the group, changing group settings and deleting the group to the group owner. | Must | Authorization suite: each restricted action by a non-permitted member returns 403. |
| FR-32 | T-08 | D-01, D-02 | The system shall hide in the user interface any action the current user is not allowed to perform (e.g. "Mark as done" on another member's job, "Remove member" for non-owners). | Should | UI tests per role: forbidden buttons are not rendered. |
| FR-33 | T-09 | D-01 | The system shall send an e-mail reminder to the assignee of an instance that is not done when its due time enters the reminder window (configurable; proposed default 24 hours before the due time). | Must | Scheduler test with sandbox e-mail: exactly one reminder per instance within the window. |
| FR-34 | T-09 | D-01 | The system shall send one overdue e-mail to the assignee when an instance becomes overdue. | Must | Scheduler test: one overdue e-mail per overdue instance, none for done instances. |
| FR-35 | T-09 | D-01, D-02 | The system shall retry failed reminder e-mails and shall not send reminder e-mails to users who have turned reminders off in their profile. | Must | Test with a mocked failing provider: retries are logged; opted-out user receives no e-mail. |
| FR-36 | T-10 | D-04, D-01, D-02 | The system shall convert a plain-language job description, entered in AI quick-add on "My jobs" (with a group selector) or on the group page, into an AI draft containing title, description, type, frequency, due date/time, category, effort rating and rotation setting. | Must | Evaluation set of 50+ descriptions run in CI (see NFR-13); endpoint test with mocked LLM returns a schema-valid draft. |
| FR-37 | T-10 | D-04, D-02 | The system shall show the AI draft as an editable, AI-labelled preview and shall save the job only when the user confirms it; cancelling shall discard the draft. | Must | UI test: no job exists before confirmation; edited fields are saved as edited. |
| FR-38 | T-10 | D-04, D-01, D-02 | The system shall suggest a category (e.g. Cleaning, Kitchen, Waste, Admin, Shopping) and an effort rating for every new job, whether created manually or from text, and the user shall be able to change them (or remove the category) before saving. | Must | Endpoint test: suggestions returned for manual and AI-created jobs; user overrides are stored. |
| FR-39 | T-10 | D-04, D-01, D-02 | The system shall fall back to the normal job form, pre-filled with the user's text as description, when the LLM does not answer within the time limit, returns output that fails schema validation, or AI features are disabled. | Must | Tests with a mocked slow/failing/invalid LLM: user sees the manual form and an explanatory message; no error page. |
| FR-40 | T-11 | D-04, D-01 | The system shall compute weekly workload-balance metrics per member of a group: instances assigned, completed, skipped and swapped, effort points, and effort share compared with the fair share. | Must | Unit tests on seeded data: metrics equal hand-calculated values. |
| FR-41 | T-11 | D-04, D-01, D-02 | The system shall generate and store a short AI-written weekly summary of the fairness metrics for each group and show it on "My jobs" (one group at a time for users in several groups), labelled "AI-generated" and with each member's effort share; if generation fails, the plain metrics shall be shown instead. | Must | Test with mocked LLM: one summary stored per group and week; failing LLM shows metrics without error. |
| FR-42 | T-11 | D-04, D-01 | The system shall send the weekly summary in a digest e-mail to the members of a group whose owner has turned "Weekly AI summary email" on in the group settings, except members who turned the weekly digest off in their profile. | Should | Sandbox e-mail test: no digest while the group setting is off; with it on, every member except opted-out ones receives it. |
| FR-43 | T-10, T-11 | D-04, D-01, D-02 | The system shall allow a group owner to turn "AI suggestions" (quick add, category and effort suggestions, weekly AI summary) off for the group; while off, no data of that group is sent to the LLM provider. | Should | Test: with AI off, the LLM client is never called for that group; the manual form, the default effort rating and plain metrics are used. |
| FR-44 | T-12 | D-05 | The development system shall run linting, backend and frontend tests, coverage reporting and a dependency audit on every pull request and shall block merging into `main` when any step fails. | Must | A pull request with a failing test cannot be merged (branch protection verified). |
| FR-45 | T-12 | D-05 | The development system shall let a team member start the complete stack (API, database, frontend) locally with a single Docker Compose command. | Must | Each member runs the stack from the setup guide on a clean machine. |
| FR-46 | T-12 | D-05 | The development system shall run end-to-end tests of the core flow (register → create group → create job → complete job) in CI. | Must | E2E job runs and passes in CI on `main`. |
| FR-47 | T-13 | D-06 | The system shall be deployed automatically from `main` to the cloud platform (database, backend, scheduler worker, frontend) and be reachable over a public HTTPS URL, with smoke tests run after every deployment. | Must | Deployment log shows smoke tests passing; HTTPS URL reachable. |
| FR-48 | T-13, T-04 | D-06, D-01 | The production scheduler shall run rotation, reminder and weekly-summary jobs and, after a restart or sleep of the service, shall catch up on runs it missed. | Must | Staging test: stop the worker over a period boundary, restart it, verify missed instances and reminders are created once. |
| FR-49 | T-14 | D-07, D-01 | The system shall publish up-to-date API documentation (OpenAPI) for all endpoints, and the repository shall contain an architecture overview and setup guide. | Must | OpenAPI page lists every endpoint; a new member sets up the project from the guide alone. |
| FR-50 | T-14 | D-07, D-02 | The system shall provide a user guide with screenshots for all main flows, reachable from a help link in the application. | Should | Team review checklist: every use case UC-01–UC-20 and UC-24–UC-26 has a guide section. |
| FR-51 | T-14 | D-07 | The project shall record every AI coding-agent contribution with a GitHub label (including effort and review time) and every AI-introduced error with how it was detected and fixed, and shall compile these into the AI usage report. | Must | Report cross-check: every PR/issue with an AI label appears in the AI usage report. |
| FR-52 | T-02 | D-01, D-02, D-03 | The system shall allow a group member to invite a person by e-mail address: the system sends an e-mail with a single-use invite link, lists pending invitations on the group page with the time sent, lets the inviter or the owner cancel a pending invitation, and removes it from the list when the person joins; pending invitations expire after 7 days (proposed). | Should | Sandbox e-mail test: one invitation e-mail is sent; joining through the link adds the member; a cancelled or expired link shows "This invitation is no longer valid". |
| FR-53 | T-02 | D-01, D-02 | The system shall let members copy the group's invite code and invite link, and let the owner regenerate the invite code; after regeneration the old code and the links built from it no longer work. | Should | API test: the old code returns 404 after regeneration; the new code works. |
| FR-54 | T-02 | D-01, D-02 | The system shall show a "Group settings" section to the owner only, in which the owner can rename the group and turn "AI suggestions" (FR-43) and "Weekly AI summary email" (FR-42) on or off. | Should | UI test: the section is hidden for members; API test: changes by the owner are stored, by a member return 403. |
| FR-55 | T-02 | D-01, D-02, D-03 | The system shall allow the group owner to delete the group after confirmation; this removes the group with its jobs, instances, requests, invitations and history for all members. When the owner is the only member, "Delete group" replaces "Leave group". | Must | API test: after deletion no member can access the group (404) and its data is gone; a member's delete attempt returns 403. |
| FR-56 | T-02, T-05 | D-02 | The system shall show a navigation with "My jobs", "My calendar", "History & stats" and "Swap requests" (with the badge of FR-29), the user's groups with their member counts, a button to create a group, and the user's name with links to the profile and to log out; a newly created group is marked *new*, and its page shows a setup checklist (create the group, invite members, add your first job) and an empty calendar with AI quick-add and a link to the manual job form until the group has a second member and its first job. | Should | UI test: the navigation matches the user's groups; checklist steps are ticked as members join and the first job is added. |
| FR-57 | T-05 | D-01, D-02 | The system shall show a "My calendar" page with a month and a week view of the user's turns across all groups inside the planning horizon, previous / next / today navigation, a colour per group, check boxes to show or hide groups, an option to also show other members' turns, and a "Today" panel listing today's instances (time, group, done state) with a link to "My jobs"; overdue instances are highlighted and done ones struck through. | Should | UI/API test: calendar entries equal the user's instances for the shown range and groups; turning on other members' turns adds exactly the other members' instances. |
| FR-58 | T-05 | D-01, D-02 | The system shall show on the group page a month and a week calendar of all instances of the group inside the planning horizon with their assignee (or "open"), marking the user's own turns, other members' turns and overdue instances; past done instances are struck through, and daily jobs are left out of the month view with a note saying so. | Should | UI/API test: calendar entries equal the group's instances for the shown range; legend styles match the instance states. |

**Functional requirement notes:**
- **Roles.** Every group has exactly one owner at a time. Owner rights are: remove members (FR-08), transfer ownership (FR-07), approve skip requests (FR-27), edit/delete any job of the group (FR-11, FR-12), regenerate the invite code (FR-53), rename the group and change its settings, including AI features and the weekly summary e-mail (FR-42, FR-43, FR-54), and delete the group (FR-55). All other actions, including inviting people by e-mail (FR-52), are available to every member.
- **Job lifecycle.** An instance is *unassigned* (open one-time job) or *assigned*, and becomes *done* when its assignee marks it. *Overdue* is not a stored status: an instance is overdue while its due time has passed and it is not done (FR-22). Late completion is allowed and is recorded as *late* in the history (FR-23). A swap or an approved skip changes only the assignee; the instance stays not done.
- **Rotation rule (FR-17).** The rotation is computed by a pure, database-independent function so that it can be unit-tested; the AI never decides assignments (Project Plan scope: autonomous AI actions are out of scope). Recurring instances are generated ahead for the whole planning horizon (FR-16); this is what the calendars show and what makes future turns swappable. Turns are counted for the turn holder, so swaps and skips do not shift the order; their effect on fairness is visible in effort points and effort share.
- **Swap vs. skip.** A swap needs the agreement of another member and may exchange two different jobs, or hand over one job if nothing is taken in return; the effort-share preview (FR-29) shows the effect before accepting. The preview counts the effort of all instances assigned to each member in the month, done or not, because the instance in question is not done yet. A skip needs owner approval and is counted separately in the statistics so the fairness metrics stay honest.
- **Effort.** Effort ratings weight the statistics and fairness metrics (FR-25, FR-40, FR-41); they do not change the rotation rule.
- **Data sent to the LLM (FR-36, FR-38, FR-41).** Only job titles, descriptions, categories, effort ratings, workload metrics and member first names; never e-mail addresses, passwords or tokens (see NFR-04).
- **Dates.** Relative expressions such as "every Monday evening" are interpreted into dates in code, not by the LLM (Project Plan R-10).
- **Items to confirm with the product owner:** the default reminder window (FR-33, proposed 24 h), the ownership-transfer rule (FR-07), the rotation tie-breaker order (FR-17), the planning horizon (FR-16, proposed 5 weeks), the default effort rating (FR-10, proposed 2), the expiry rule for pending requests (FR-28) and the invitation expiry (FR-52, proposed 7 days).

### 2.2 Non-functional Requirements

All thresholds below are those agreed in Project Plan Section 1.4 and the deliverable acceptance criteria.

| Requirement ID | Quality attribute | Non-functional requirement (natural language) | Applies to | Verification / measurement |
|---|---|---|---|---|
| NFR-01 | Security — authentication | The system shall authenticate every request to a protected endpoint with an expiring JWT and shall store passwords only as bcrypt hashes. | Whole system; FR-01–FR-04 | Auth tests; database inspection shows no plain-text passwords; expired-token test. |
| NFR-02 | Security — transport and secrets | The system shall serve all traffic over HTTPS only and shall keep secrets (database URL, JWT key, e-mail and LLM API keys) only in environment variables, never in the repository. | Whole system; D-06 | HTTP request redirected/refused; secret scan of the repository in CI. |
| NFR-03 | Security — authorization and input | The system shall check group membership, ownership and assignee rights on every job-related endpoint and shall validate all input with Pydantic schemas. | FR-30, FR-31; all endpoints | Dedicated authorization test suite (cross-group access, completing other members' jobs); pip-audit / npm audit in CI; manual OWASP Top 10 checklist before release. |
| NFR-04 | Security — privacy of AI calls | The system shall send to the LLM provider only job titles, descriptions, categories, effort ratings, workload metrics and member first names, shall treat job text as data in prompts, and shall validate LLM output against a strict JSON schema and never execute it. | FR-36–FR-43 | Unit test inspecting outgoing LLM payloads; prompt-injection test cases in the AI evaluation set. |
| NFR-05 | Performance — API | The system shall answer non-AI API requests with a 95th-percentile response time below 500 ms with 50 concurrent users. | All non-AI endpoints | Locust load test against the deployed backend. |
| NFR-06 | Performance — AI | The system shall return an AI job draft in under 5 s and shall abort LLM calls at a hard timeout, then apply the fallback of FR-39. | FR-36, FR-38, FR-39 | Timing logs of AI calls; timeout test with a mocked slow LLM. |
| NFR-07 | Performance — scheduler | The scheduler shall generate the instances needed to keep the planning horizon full for 100 groups in under 1 minute. | FR-16, FR-48 | Scheduler run on seeded data with timing logs. |
| NFR-08 | Usability — efficiency | A user shall be able to create a job in under 1 minute with the manual form and in under 20 seconds with AI quick-add. | FR-10, FR-36, FR-37 | Task-based usability test with 5 users from the target groups. |
| NFR-09 | Usability — accessibility and layout | The user interface shall be responsive down to 360 px width, shall clearly highlight overdue jobs, and shall meet basic WCAG 2.1 AA criteria (contrast, labels, keyboard navigation). | Frontend (D-02); UT-01–UT-03 | Lighthouse accessibility score ≥ 90 on main pages; manual check at 360 px. |
| NFR-10 | Reliability — scheduler | Scheduled jobs shall be idempotent: restarts or repeated runs shall never create duplicate instances, reminders or summaries. | FR-16, FR-33, FR-34, FR-41, FR-48 | Tests that run each scheduler job twice and after a simulated restart. |
| NFR-11 | Reliability — degradation and backup | The system shall keep all non-AI functions working when the LLM or e-mail provider is unavailable (retrying e-mails, falling back for AI), and the production database shall be backed up daily by the hosting provider. | Whole system; FR-35, FR-39, FR-41 | Tests with mocked failing providers; uptime monitoring; backup setting verified in WBS-13.2. |
| NFR-12 | Maintainability / testability | The backend shall be developed test-first with ≥ 80 % line coverage and a layered structure (routers → services → repositories); the LLM provider shall be accessed through a single interface so it can be replaced. | D-01, D-04, D-05 | Coverage report in CI; code-review checklist on every pull request. |
| NFR-13 | AI quality and transparency | The natural-language parser shall reach ≥ 85 % field-level accuracy on an evaluation set of at least 50 job descriptions; AI-generated content shall be labelled in the UI; every AI suggestion shall require user confirmation. | FR-36–FR-41 | Evaluation set run automatically in CI; UI review. |
| NFR-14 | Cost / operational constraint | LLM usage shall be capped by a team-agreed monthly budget and rate-limited per user; hosting and e-mail shall use free or student tiers. | D-04, D-06 | Rate-limit test (excess requests receive 429 and the manual-form fallback); provider dashboards checked weekly. |

**Non-functional requirement notes / assumptions:**
- *p95 response time* is measured server-side on the deployed environment, excluding the first request after a free-tier service wakes up (Project Plan R-05).
- *Field-level accuracy* = correctly extracted fields ÷ all expected fields across the evaluation set; dates are counted as correct when they resolve to the same calendar day and time.
- *Supported clients:* current versions of Chrome, Firefox, Edge and Safari on desktop and mobile (assumption — native apps are out of scope).
- Due dates, periods, the group's current period (calendar week, Monday–Sunday) and reminder windows are evaluated in the group's time zone. The UI draft has no time-zone setting, so every group uses Europe/Istanbul in this release; the time zone is stored per group so that it can be made configurable later.
- Requirements apply to the production environment of D-06; free-tier limits (sleeping services, background workers) may affect timing and are mitigated as described in Project Plan R-05.

### 2.3 Changes Relative to the Project Plan

The UI draft and the analysis in this document add the following behaviour to Project Plan v1.0. None of it is estimated in the Project Plan; most new items are marked *Should* so that they can be cut first if the critical path is at risk (Project Plan R-09, R-12). The estimates of the affected WBS activities have not been revised yet.

| Change | Requirement ID(s) | Extended WBS activity ID(s) | Note |
|---|---|---|---|
| Effort rating per job; effort points and effort share in statistics, fairness metrics and the AI summary; AI effort suggestion | FR-10, FR-11, FR-19, FR-20, FR-23, FR-25, FR-29, FR-36, FR-38, FR-40, FR-41 | WBS-3.1, WBS-3.2, WBS-3.4, WBS-6.1, WBS-6.2, WBS-10.2, WBS-11.1 | Basis of the fairness view in the UI draft |
| Instances generated ahead for a planning horizon | FR-16, FR-18 | WBS-4.2, WBS-4.3 | Needed by the calendars and by swaps of future turns; on the critical path |
| My calendar and group calendar | FR-57, FR-58 | WBS-5.2, WBS-5.3 | New screens and date-range queries |
| Swaps of two different jobs, requests to everyone in the group, effort-share preview, request expiry | FR-26, FR-28, FR-29 | WBS-7.1, WBS-7.2 | Extends the same-job swap of the Project Plan |
| Invitations by e-mail | FR-52 | WBS-2.2, WBS-2.3, WBS-9.1 | Reuses the e-mail service |
| Invite-code regeneration, group renaming and settings, group deletion, ownership transfer | FR-07, FR-53, FR-54, FR-55 | WBS-2.2, WBS-2.3 | Owner-only actions, covered by the authorization suite (WBS-8.2) |
| Weekly AI summary shown on "My jobs" instead of the group overview | FR-41 | WBS-11.2, WBS-5.3 | Same content, different page |
| Navigation with request badge, new-group setup checklist | FR-29, FR-56 | WBS-2.3, WBS-5.3 | Frontend only |

---

## 3. Use Cases

### 3.1 User Types

| User type ID | User type / actor | Description and responsibilities | Goals / typical actions | Related requirement ID(s) |
|---|---|---|---|---|
| UT-01 | Visitor | A person who is not logged in (new or returning user). | Register, log in. | FR-01, FR-02 |
| UT-02 | Group member | A registered, logged-in user who belongs to one or more groups (housemate, club member, team member, employee). | Join groups, invite others, create jobs, claim open jobs, see "My jobs" and the calendars, mark jobs done, send and answer swap requests, request skips, view history, statistics and weekly summary, manage profile and reminder settings. | FR-03–FR-07, FR-09–FR-30, FR-32, FR-35–FR-38, FR-42, FR-52, FR-53, FR-56–FR-58 |
| UT-03 | Group owner | A group member who created or received ownership of a group; specialization of UT-02 with management rights. | Everything a member can do plus remove members, transfer ownership, approve skips, edit/delete any job of the group, regenerate the invite code, rename the group, change group settings (AI suggestions, weekly summary e-mail) and delete the group. | FR-05, FR-07, FR-08, FR-11, FR-12, FR-27, FR-31, FR-42, FR-43, FR-53–FR-55 |
| UT-04 | Scheduler (time trigger) | The APScheduler worker that acts at period boundaries and at fixed times. | Keep the planning horizon filled with recurring instances, rotate assignees, find overdue instances for e-mails, trigger reminders and weekly summaries, expire pending requests and invitations, catch up after restarts. | FR-16–FR-18, FR-28, FR-33, FR-34, FR-40–FR-42, FR-48, FR-52 |
| UT-05 | E-mail service | External transactional e-mail provider (SMTP / SendGrid). | Deliver reminder, overdue, invitation and digest e-mails; report failures. | FR-33–FR-35, FR-42, FR-52 |
| UT-06 | LLM provider | External hosted LLM API behind the provider-independent service layer. | Turn job text into structured drafts, suggest categories and effort ratings, write weekly summaries. | FR-36, FR-38, FR-41 |
| UT-07 | Development team member | A TaskRota developer, QA or documentation lead (including the AI usage reporting lead). | Run the stack locally, open pull requests, label AI contributions, log AI-introduced errors, maintain documentation. | FR-44–FR-46, FR-49–FR-51 |
| UT-08 | CI/CD and hosting platform | GitHub Actions and Render/Railway. | Run checks on pull requests, deploy `main`, run smoke tests, host the scheduler. | FR-44, FR-46–FR-48 |

**Access or role distinctions:**
Visitors can only reach the registration and login pages (an invite link leads them to registration or login first). Members can see and act only inside their own groups (FR-30) and can complete only instances assigned to them (FR-31). The owner role is per group: the same user can be the owner of their flat's group and an ordinary member of a club group; owner-only controls such as group settings, regenerating the invite code, removing members and deleting the group are not shown to other members (FR-32). Members typically use the app several times a week, mostly on a phone ("My jobs", mark as done), while owners use it less often but need management screens. Development team members do not have special rights in the product itself; their interaction is with the repository, CI and hosting (UT-08). External actors (UT-04–UT-06, UT-08) never receive users' passwords or tokens.

### 3.2 User Scenarios

#### Personas

| Persona ID | Persona name | User type ID | Goals and context | Relevant needs or constraints |
|---|---|---|---|---|
| P-01 | Elif (22) | UT-03 (UT-01 before registering) | Engineering student who shares a flat with three friends. Wants the rotation of household jobs to "just happen" instead of reminding everyone in the group chat. | Uses her phone; comfortable with apps; needs a quick setup and an easy way to invite flatmates. |
| P-02 | Mert (21) | UT-02 | Elif's flatmate and member of a photography club. Wants one list of everything he has to do in both groups. | Busy with exams and a part-time job; forgets jobs unless reminded; sometimes needs to trade a turn. |
| P-03 | Deniz (23) | UT-03 | Secretary of a university volunteering club with 15 members. Posts one-off jobs, such as poster printing and event setup, that volunteers pick up themselves. | Needs open jobs that can be claimed only once, and separate groups for single events that can be closed later. |
| P-04 | Selin (34) | UT-03 | Shift supervisor in a small café with five employees who rotate opening and closing duties. Wants to show staff that duties are shared fairly. | Opens the app less often; needs clear numbers for staff meetings and control over skips. |
| P-05 | Can | UT-07 | TaskRota developer who works with an AI coding agent. Wants to ship features without breaking `main`. | Must keep CI green and document AI usage and AI-introduced errors. |

The personas cover the human user types. The visitor (UT-01) is represented by Elif and Mert before they register. UT-04, UT-05, UT-06 and UT-08 are systems and have no persona.

#### Scenario Narratives

**Scenario overview**

| Scenario ID | Title | Persona | Related requirements |
|---|---|---|---|
| SC-01 | Setting up the flat | P-01 | FR-01, FR-02, FR-05, FR-09, FR-50, FR-52, FR-56 |
| SC-02 | Joining and finding my jobs | P-02 | FR-04, FR-06, FR-19–FR-21, FR-57 |
| SC-03 | Bins every Monday, rotating | P-01 | FR-15–FR-17, FR-36–FR-39, FR-58 |
| SC-04 | Volunteers claim open jobs | P-03 | FR-10–FR-14 |
| SC-05 | Swapping before an exam | P-02 | FR-26, FR-28, FR-29 |
| SC-06 | Skipping a turn while on leave | P-04 | FR-27–FR-29 |
| SC-07 | A flatmate moves out | P-01 | FR-07, FR-08, FR-18, FR-53 |
| SC-08 | Weekly fairness check | P-04 | FR-23–FR-25, FR-40–FR-42, FR-54 |
| SC-09 | A forgotten job | P-02 | FR-22, FR-33–FR-35 |
| SC-10 | Trying someone else's job | P-02 | FR-30–FR-32 |
| SC-11 | Shipping a feature with an AI teammate | P-05 | FR-44–FR-49, FR-51 |
| SC-12 | Closing a finished event group | P-03 | FR-54, FR-55 |

**SC-01 — Setting up the flat**  
**Persona:** P-01 — Elif  
**Related requirements:** FR-01, FR-02, FR-05, FR-09, FR-50, FR-52, FR-56

Elif has just moved into a four-person flat and the group chat is already full of "whose turn is it?" messages. She opens TaskRota on her phone, registers with her name, e-mail and a password, and is logged in. She creates a group called "Kadıköy Flat"; the system makes her the owner, marks the group as *new* in the navigation and shows a setup checklist: create the group (done), invite members, add your first job. She copies the invite code into the group chat and, because one flatmate is not in the chat yet, sends him an invitation by e-mail, which then appears under pending invites. A quick look at the help link explains how recurring jobs rotate. The scenario ends with a group owned by Elif, waiting for her flatmates.

**SC-02 — Joining and finding my jobs**  
**Persona:** P-02 — Mert  
**Related requirements:** FR-04, FR-06, FR-19–FR-21, FR-57

Mert sees Elif's message, registers and enters the invite code; he becomes a member of "Kadıköy Flat". He already uses TaskRota with his photography club, so his "My jobs" page now shows jobs from both groups, split into Overdue, Today and Later this week, with counters for today, this week, overdue and done this month. In "My calendar" he sees his turns in both groups for the coming weeks and hides the club for a moment to focus on the flat. In his profile he keeps e-mail reminders switched on. On Saturday he cleans the bathroom and ticks it off; it stays in today's list, struck through, with the completion time.

**SC-03 — Bins every Monday, rotating**  
**Persona:** P-01 — Elif  
**Related requirements:** FR-15–FR-17, FR-36–FR-39, FR-58

Elif types into AI quick-add on "My jobs", choosing "Kadıköy Flat": "Take out the bins every Monday evening, rotate between everyone". A few seconds later the system shows an AI-labelled preview: title "Take out the bins", weekly on Monday at 20:00, category *Waste*, effort 1/5, rotation among all four members. She changes the time to 21:00 and confirms. The group calendar immediately shows whose turn it is on each Monday of the coming weeks, and the system keeps giving new turns to the flatmate who had it least recently. Once, when the AI service is down, the system simply opens the normal form with her sentence in the description field and she fills it in manually.

**SC-04 — Volunteers claim open jobs**  
**Persona:** P-03 — Deniz  
**Related requirements:** FR-10–FR-14

Deniz prepares a charity event. She creates one-time jobs "Print posters" (due Wednesday) and "Set up tables" (due Friday) and leaves both unassigned, while assigning "Book the hall" directly to the club president. The two unassigned jobs appear in the club's open job list. Two volunteers try to claim "Print posters" at almost the same moment; the first one gets it, the second sees that it is already claimed and takes "Set up tables" instead. Deniz sees in the group overview that every job now has an owner.

**SC-05 — Swapping before an exam**  
**Persona:** P-02 — Mert  
**Related requirements:** FR-26, FR-28, FR-29

Mert is assigned "Vacuum the hallway" this Friday, the day of his hardest exam. On the "Swap requests" page he picks this job, chooses his flatmate Ayşe and offers to take her "Clean the kitchen" on Thursday in return, adding "My exam is on Friday, can we trade?". Ayşe sees a badge on "Swap requests" and the request on her "My jobs" page: what she would take, what she would give, and that her effort share for the month would rise from 25 % to 27 %. She accepts; the two instances change assignees, the rotation still counts each turn for its original holder, and the history later shows the hallway as "swapped from Mert". Another week Mert sends a request to everyone in the group and lets them choose what to give back; the first flatmate who accepts takes the job.

**SC-06 — Skipping a turn while on leave**  
**Persona:** P-04 — Selin (approver); a café employee (requester)  
**Related requirements:** FR-27–FR-29

A café employee will be on annual leave next week, when it is their turn to "Open the café". They request to skip that turn. Selin, as owner, sees the pending request and approves it. The instance moves to the next person in the rotation, and the history records a *skip* for the employee, so the weekly statistics stay accurate.

**SC-07 — A flatmate moves out**  
**Persona:** P-01 — Elif  
**Related requirements:** FR-07, FR-08, FR-18, FR-53

One flatmate moves out and leaves the group from his own account; a former flatmate who never left the app still appears in the member list, so Elif removes her. The system takes both out of every rotation and reassigns their future turns in the calendar to the remaining members. Because the old invite code is still in the group chat history, Elif regenerates it, and the old code stops working. A week later a new flatmate joins with the new code and is automatically added to the bins and kitchen rotations.

**SC-08 — Weekly fairness check**  
**Persona:** P-04 — Selin  
**Related requirements:** FR-23–FR-25, FR-40–FR-42, FR-54

On Monday morning Selin opens TaskRota. An "AI-generated" card on "My jobs" says that duties were shared evenly, except that one employee carried more effort after taking extra closing shifts through swaps, and shows each employee's effort share. On "History & stats" she selects the café group and the last 30 days: effort points per employee against the fair-share line, the on-time rate and the number of swaps and skips. She checks the completion history before the staff meeting. Because she turned on "Weekly AI summary email" in the group settings, employees also received the summary by e-mail.

**SC-09 — A forgotten job**  
**Persona:** P-02 — Mert  
**Related requirements:** FR-22, FR-33–FR-35

Mert is assigned "Water the plants" due Tuesday 20:00. On Monday evening he receives a reminder e-mail but forgets anyway. At 20:01 on Tuesday the job turns red and is labelled *overdue* in "My jobs" and in the group overview, and he receives an overdue e-mail. He waters the plants at 22:00 and marks the job done; the history records it as *late*.

**SC-10 — Trying someone else's job**  
**Persona:** P-02 — Mert  
**Related requirements:** FR-30–FR-32

Mert wants to tick off a job that Ayşe already did, but the "Mark as done" button is not shown on her job. Out of curiosity he pastes a link to a group from another club that someone shared online; the system shows "not found" instead of the group's jobs. Nothing is changed.

**SC-11 — Shipping a feature with an AI teammate**  
**Persona:** P-05 — Can  
**Related requirements:** FR-44–FR-49, FR-51

Can starts the stack locally with Docker Compose, writes failing tests for the history filter, and asks the AI coding agent to implement it. He labels the issue and pull request as AI-assisted and records his review time. CI runs linting, tests, coverage and dependency audit; one test fails because the generated query ignores the date range, so he fixes it and logs the AI-introduced error with how it was detected. After merge, `main` is deployed automatically and smoke tests pass; the new endpoint appears in the OpenAPI documentation.

**SC-12 — Closing a finished event group**  
**Persona:** P-03 — Deniz  
**Related requirements:** FR-54, FR-55

For the charity event Deniz had created a separate helper group. After the event she renames it to "Charity Event 2026 – done" in the group settings so that members know nothing more is coming. A month later, when everyone has looked at their statistics, she selects "Delete group" in the danger zone and confirms. The group disappears from every member's navigation, and its jobs and history are removed.

#### User Stories Linked to the Project Plan

Every WBS activity has one row with its own user story ID. Activities marked *technical* are internal and have no direct user-facing behaviour; the explanation states which user-facing requirements they enable.

| User story ID | Scenario ID | Project Plan WBS activity ID | User story | Related requirement ID(s) |
|---|---|---|---|---|
| US-01 | SC-01 | WBS-1.1 | *Technical:* user table and migration; enables registration, login and profile. | FR-01–FR-04 |
| US-02 | SC-01 | WBS-1.2 | As a visitor, I want to register and log in securely so that only I can see and change my jobs. | FR-01, FR-02, FR-03 |
| US-03 | SC-02 | WBS-1.3 | As a group member, I want to edit my profile, password and reminder settings so that my account and notifications stay right for me. | FR-04 |
| US-04 | SC-01 | WBS-1.4 | As a visitor, I want simple register, login and profile pages in my browser so that I can start using TaskRota from my phone or laptop. | FR-01–FR-04 |
| US-05 | SC-01 | WBS-2.1 | *Technical:* group, membership and invite-code tables; enables all group functions. | FR-05–FR-09 |
| US-06 | SC-07 | WBS-2.2 | As a group organizer, I want to create a group, share its invite code, regenerate the code when needed, rename the group and delete it when it is no longer used, so that I keep control over who can join. | FR-05–FR-09, FR-53–FR-55 |
| US-07 | SC-01 | WBS-2.3 | As a new member, I want to join a group with its invite code or an e-mail invitation and see who else is in it, and as an organizer I want a setup checklist for a new group, so that getting a group started takes only a few steps. | FR-06–FR-09, FR-52, FR-54, FR-56 |
| US-08 | SC-04 | WBS-3.1 | *Technical:* job, job-instance and category tables for one-time and recurring jobs, including effort ratings and turn holders; enables job management and rotation. | FR-10–FR-15 |
| US-09 | SC-04 | WBS-3.2 | As a group member, I want to create, edit and delete jobs with a title, description, due date, category and effort rating so that our shared work, and how heavy each job is, is written down in one place. | FR-10, FR-11, FR-12 |
| US-10 | SC-04 | WBS-3.3 | As a club secretary, I want to assign a job to a specific member or post it to an open list so that volunteers can claim what suits them. | FR-13, FR-14 |
| US-11 | SC-04 | WBS-3.4 | As a group member, I want a clear job form (including effort) and an open-jobs list with a "Claim" button so that creating and picking up jobs takes only a few taps. | FR-10–FR-14 |
| US-12 | SC-03 | WBS-4.1 | As a group member, I want recurring jobs to rotate fairly so that the same people do not always end up doing them. | FR-17 |
| US-13 | SC-03 | WBS-4.2 | As a group owner, I want recurring jobs to be created and assigned automatically for the coming weeks so that everyone sees their turns in advance and I never have to hand them out manually. | FR-15, FR-16, FR-17 |
| US-14 | SC-07 | WBS-4.3 | As a group owner, I want the rotation to adjust when someone joins or leaves so that no turn is lost or given to someone who is gone. | FR-18 |
| US-15 | SC-02 | WBS-5.1 | As an assignee, I want to mark my job as done and see which jobs are overdue so that everyone knows what is finished and what is late. | FR-21, FR-22 |
| US-16 | SC-02 | WBS-5.2 | As a member of several groups, I want one list of all my jobs, a group page for the current week and calendar data for the coming turns so that I do not miss anything. | FR-19, FR-20, FR-57, FR-58 |
| US-17 | SC-02 | WBS-5.3 | As a group member, I want a dashboard and calendars that highlight overdue jobs and show my turns across groups so that I notice late jobs immediately and can plan ahead. | FR-19–FR-22, FR-56–FR-58 |
| US-18 | SC-08 | WBS-6.1 | As a group owner, I want a history of who completed which job and when, with per-member effort points, so that I can check fairness with facts. | FR-23, FR-24, FR-25 |
| US-19 | SC-08 | WBS-6.2 | As a group member, I want to see the history and contribution charts with my effort share against the fair share so that I can compare my share with others. | FR-24, FR-25 |
| US-20 | SC-05 | WBS-7.1 | As a group member, I want to trade a job with a specific member or with anyone in the group, or request a skip, and have the assignments updated when it is accepted, so that I can handle busy weeks fairly. | FR-26, FR-27, FR-28 |
| US-21 | SC-06 | WBS-7.2 | As a group member or owner, I want to see incoming and outgoing requests with their effect on my effort share and accept or reject them quickly so that requests do not get stuck. | FR-28, FR-29 |
| US-22 | SC-10 | WBS-8.1 | As a group member, I want my group's jobs to be visible and changeable only by our members, and my jobs to be completable only by me, so that our data stays private and correct. | FR-30, FR-31, FR-32 |
| US-23 | SC-10 | WBS-8.2 | *Technical:* negative authorization tests; verifies that the protection promised in WBS-8.1 holds. | FR-30, FR-31, NFR-03 |
| US-24 | SC-09 | WBS-9.1 | *Technical:* e-mail provider integration and templates; enables reminders, invitations and digests. | FR-33, FR-34, FR-35, FR-42, FR-52 |
| US-25 | SC-09 | WBS-9.2 | As an assignee, I want an e-mail before a job is due and when it becomes overdue, and to be able to turn this off, so that I don't forget jobs without being spammed. | FR-33, FR-34, FR-35 |
| US-26 | SC-03 | WBS-10.1 | *Technical:* provider-independent LLM layer with schema validation, timeouts, rate limit and fallback; enables all AI features safely. | FR-39, FR-43, NFR-04, NFR-06, NFR-14 |
| US-27 | SC-03 | WBS-10.2 | As a group member, I want to describe a job in one sentence and get a filled-in job with a suggested category and effort rating so that creating jobs is fast. | FR-36, FR-38 |
| US-28 | SC-03 | WBS-10.3 | As a group member, I want to review and edit the AI's draft before it is saved so that the AI never creates a wrong job on its own. | FR-37, FR-39 |
| US-29 | SC-08 | WBS-11.1 | As a group owner, I want a short plain-language weekly summary of how fairly effort was shared so that I can spot imbalances without reading tables. | FR-40, FR-41 |
| US-30 | SC-08 | WBS-11.2 | As a group member, I want to see the weekly summary on "My jobs" and receive it by e-mail when our owner turns it on, so that I stay informed even if I rarely open the app. | FR-41, FR-42, FR-43, FR-54 |
| US-31 | SC-03 | WBS-11.3 | *Technical:* labelled evaluation set and automatic quality checks in CI; ensures the AI meets its accuracy target. | FR-36, NFR-13 |
| US-32 | SC-11 | WBS-12.1 | As a development team member, I want to run the whole stack locally with one command so that I can start working and testing immediately. | FR-45 |
| US-33 | SC-11 | WBS-12.2 | As a development team member, I want every pull request checked automatically so that broken code never reaches `main`. | FR-44 |
| US-34 | SC-11 | WBS-12.3 | As the QA lead, I want end-to-end tests of the core flow in CI so that integration problems between frontend and backend show up early. | FR-46 |
| US-35 | SC-11 | WBS-12.4 | *Technical:* system, regression, load and usability test runs on the release candidate; verifies NFR targets. | NFR-05, NFR-07, NFR-08, NFR-09 |
| US-36 | SC-11 | WBS-13.1 | As a user, I want TaskRota to be available on a public HTTPS address so that I can use it from anywhere. | FR-47, NFR-02 |
| US-37 | SC-11 | WBS-13.2 | As the team, we want secrets, backups, monitoring and smoke tests configured in production so that the live app is safe and problems are noticed quickly. | FR-47, FR-48, NFR-11 |
| US-38 | SC-11 | WBS-14.1 | As a new development team member, I want an architecture overview, setup guide and API docs so that I can contribute without asking others. | FR-49 |
| US-39 | SC-01 | WBS-14.2 | As a new user, I want a short illustrated guide so that I understand groups, rotation and swaps quickly. | FR-50 |
| US-40 | SC-11 | WBS-14.3 | As the AI usage reporting lead, I want every AI contribution and AI-introduced error recorded so that the AI usage report is complete and honest. | FR-51 |
| US-41 | — | WBS-14.4 | *Technical:* demo data, script and rehearsal; no user-facing behaviour of its own (uses all use cases). | — |

### 3.3 Use Case Diagrams

The diagrams below use **Mermaid** flowchart syntax to show UML use case structure: actors outside the boundary, use cases (rounded shapes) inside the system boundary, solid arrows for actor–use case associations and dashed arrows for `«include»`, `«extend»` and generalization relationships. Viewers without Mermaid support display them as code; if needed, export them as images and embed them.

#### 3.3.1 Whole-System Use Case Diagram

```mermaid
flowchart LR
    Visitor["UT-01 Visitor"]
    Member["UT-02 Group member"]
    Owner["UT-03 Group owner"]

    subgraph System["TaskRota – system boundary"]
        UC01(["UC-01: Register account"])
        UC02(["UC-02: Log in / log out"])
        UC03(["UC-03: Manage profile"])
        UC04(["UC-04: Create group"])
        UC05(["UC-05: Join group with invite code"])
        UC06(["UC-06: Leave group / remove member"])
        UC07(["UC-07: Create one-time or recurring job"])
        UC08(["UC-08: Edit or delete job"])
        UC09(["UC-09: Claim open job"])
        UC10(["UC-10: Generate and rotate recurring instances"])
        UC11(["UC-11: View my jobs and group overview"])
        UC12(["UC-12: Mark job as done"])
        UC13(["UC-13: View history and statistics"])
        UC14(["UC-14: Request swap"])
        UC15(["UC-15: Request skip"])
        UC16(["UC-16: Respond to swap/skip request"])
        UC17(["UC-17: Check access rights"])
        UC18(["UC-18: Send due/overdue reminders"])
        UC19(["UC-19: Create job from natural language"])
        UC20(["UC-20: Generate weekly fairness summary"])
        UC24(["UC-24: View my calendar / group calendar"])
        UC25(["UC-25: Invite member by e-mail"])
        UC26(["UC-26: Manage group settings / delete group"])
    end

    Scheduler["UT-04 Scheduler"]
    Email["UT-05 E-mail service"]
    LLM["UT-06 LLM provider"]

    Dev["UT-07 Development team member"]
    subgraph Eng["Engineering workflow – outside the product"]
        UC21(["UC-21: Run CI checks on pull request"])
        UC22(["UC-22: Deploy release to production"])
        UC23(["UC-23: Record AI contribution / AI error"])
    end
    Platform["UT-08 CI/CD & hosting platform"]

    Owner -.->|generalization| Member

    Visitor --> UC01
    Visitor --> UC02
    Member --> UC02
    Member --> UC03
    Member --> UC04
    Member --> UC05
    Member --> UC06
    Member --> UC07
    Member --> UC08
    Member --> UC09
    Member --> UC11
    Member --> UC12
    Member --> UC13
    Member --> UC14
    Member --> UC15
    Member --> UC16
    Member --> UC19
    Member --> UC24
    Member --> UC25
    Owner --> UC06
    Owner --> UC16
    Owner --> UC26

    Scheduler --> UC10
    Scheduler --> UC18
    Scheduler --> UC20
    UC18 --> Email
    UC20 --> Email
    UC25 --> Email
    UC19 --> LLM
    UC20 --> LLM

    Dev --> UC21
    Dev --> UC22
    Dev --> UC23
    UC21 --> Platform
    UC22 --> Platform

    UC07 -.->|«include»| UC17
    UC08 -.->|«include»| UC17
    UC09 -.->|«include»| UC17
    UC12 -.->|«include»| UC17
    UC14 -.->|«include»| UC17
    UC15 -.->|«include»| UC17
    UC16 -.->|«include»| UC17
    UC24 -.->|«include»| UC17
    UC26 -.->|«include»| UC17
    UC19 -.->|«extend»| UC07
```

**Whole-system diagram notes:**
The product has two human user types (Visitor, Group member) plus the Group owner, who is a specialization of Group member and inherits all its use cases; the owner additionally removes members (UC-06), approves skips (UC-16) and manages group settings, the invite code and group deletion (UC-26). Time-triggered behaviour is started by the Scheduler (UC-10, UC-18, UC-20), which uses the external E-mail service and LLM provider; invitations (UC-25) also use the E-mail service. UC-17 *Check access rights* is included by every use case that reads or changes group data (T-08); for readability only the main include links are drawn. UC-19 extends UC-07 because AI quick-add is an alternative way of creating a job that ends in the same job-creation step. UC-21–UC-23 cover the development-side tasks T-12–T-14; they are drawn in a separate boundary because they describe how the team builds and ships the product, not functions of the product. Every Project Plan task T-01–T-14 is represented (see 3.4.1).

#### 3.3.2 Functionality-Specific Use Case Diagram — Accounts and Authentication (T-01)

```mermaid
flowchart LR
    Visitor["UT-01 Visitor"]
    Member["UT-02 Group member"]

    subgraph System["Accounts & authentication"]
        UC01(["UC-01: Register account"])
        UC02(["UC-02: Log in / log out"])
        UC03(["UC-03: Manage profile"])
        PW(["Change password"])
        Val(["Validate token"])
    end

    Visitor --> UC01
    Visitor --> UC02
    Member --> UC02
    Member --> UC03
    PW -.->|«extend»| UC03
    UC03 -.->|«include»| Val
```

**Functionality covered:** T-01 / FR-01–FR-04 / UC-01, UC-02, UC-03
**Diagram notes:** A visitor becomes a member by registering and logging in. Changing the password is an optional extension of profile management. Every profile action includes token validation (FR-03).

#### 3.3.3 Functionality-Specific Use Case Diagram — Group Management (T-02)

```mermaid
flowchart LR
    Member["UT-02 Group member"]
    Owner["UT-03 Group owner"]
    Email["UT-05 E-mail service"]

    subgraph System["Group management"]
        UC04(["UC-04: Create group"])
        UC05(["UC-05: Join group with invite code"])
        UC06(["UC-06: Leave group / remove member"])
        UC25(["UC-25: Invite member by e-mail"])
        UC26(["UC-26: Manage group settings / delete group"])
        Transfer(["Transfer ownership"])
        Regen(["Regenerate invite code"])
        Rebal(["Rebalance rotations"])
    end

    Owner -.->|generalization| Member
    Member --> UC04
    Member --> UC05
    Member --> UC06
    Member --> UC25
    Owner --> UC06
    Owner --> UC26
    UC25 --> Email
    Transfer -.->|«extend»| UC06
    Regen -.->|«extend»| UC26
    UC05 -.->|«include»| Rebal
    UC06 -.->|«include»| Rebal
```

**Functionality covered:** T-02 / FR-05–FR-09, FR-52–FR-56 / UC-04, UC-05, UC-06, UC-25, UC-26
**Diagram notes:** Any member can create a group (and thereby becomes its owner), join, leave and invite people by e-mail. Removing another member, regenerating the invite code, renaming the group, changing its settings and deleting it are owner actions. An owner leaving a group with other members must first transfer ownership (extension). Joining and leaving include rotation rebalancing from T-04 (FR-18).

#### 3.3.4 Functionality-Specific Use Case Diagram — Job Management, Assignment and Authorization (T-03, T-08)

```mermaid
flowchart LR
    Member["UT-02 Group member"]
    Owner["UT-03 Group owner"]
    LLM["UT-06 LLM provider"]

    subgraph System["Job management"]
        UC07(["UC-07: Create one-time or recurring job"])
        UC08(["UC-08: Edit or delete job"])
        UC09(["UC-09: Claim open job"])
        Cat(["Suggest category and effort"])
        UC17(["UC-17: Check access rights"])
    end

    Owner -.->|generalization| Member
    Member --> UC07
    Member --> UC08
    Member --> UC09
    Owner --> UC08
    UC07 -.->|«include»| Cat
    Cat --> LLM
    UC07 -.->|«include»| UC17
    UC08 -.->|«include»| UC17
    UC09 -.->|«include»| UC17
```

**Functionality covered:** T-03, T-08 / FR-10–FR-14, FR-30–FR-32, FR-38 / UC-07, UC-08, UC-09, UC-17
**Diagram notes:** Category and effort suggestion is included in every job creation (FR-38) and uses the LLM provider; if it fails, the category stays empty and the default effort rating is used. Editing or deleting is allowed for the job's creator and for the owner. All three use cases include the access check.

#### 3.3.5 Functionality-Specific Use Case Diagram — Recurring Jobs, Rotation and Reminders (T-04, T-09)

```mermaid
flowchart LR
    Scheduler["UT-04 Scheduler"]
    Email["UT-05 E-mail service"]

    subgraph System["Scheduling, rotation & reminders"]
        UC10(["UC-10: Generate and rotate recurring instances"])
        Rot(["Select next assignee (rotation rule)"])
        Over(["Find overdue instances for e-mail"])
        UC18(["UC-18: Send due/overdue reminders"])
        Retry(["Retry failed e-mail"])
    end

    Scheduler --> UC10
    Scheduler --> Over
    Scheduler --> UC18
    UC10 -.->|«include»| Rot
    Retry -.->|«extend»| UC18
    UC18 --> Email
```

**Functionality covered:** T-04, T-09 / FR-15–FR-18, FR-22, FR-33–FR-35, FR-48 / UC-10, UC-18
**Diagram notes:** These use cases have no human primary actor; they are started by time. The rotation rule is a separate, testable use case included by instance generation. E-mail retry extends reminder sending only when the provider reports a failure.

#### 3.3.6 Functionality-Specific Use Case Diagram — Job Views, Calendars, Completion and History (T-05, T-06)

```mermaid
flowchart LR
    Member["UT-02 Group member"]

    subgraph System["Dashboard, calendars, completion & history"]
        UC11(["UC-11: View my jobs and group overview"])
        UC24(["UC-24: View my calendar / group calendar"])
        UC12(["UC-12: Mark job as done"])
        UC13(["UC-13: View history and statistics"])
        Hist(["Record history entry"])
        UC17(["UC-17: Check access rights"])
    end

    Member --> UC11
    Member --> UC24
    Member --> UC12
    Member --> UC13
    UC12 -.->|«include»| Hist
    UC12 -.->|«include»| UC17
    UC13 -.->|«include»| UC17
    UC11 -.->|«include»| UC17
    UC24 -.->|«include»| UC17
```

**Functionality covered:** T-05, T-06 / FR-19–FR-25, FR-57, FR-58 / UC-11, UC-12, UC-13, UC-24
**Diagram notes:** Marking a job as done always writes a history entry, which feeds the statistics in UC-13 and the fairness metrics in UC-20. The calendars show the instances generated for the planning horizon (UC-10).

#### 3.3.7 Functionality-Specific Use Case Diagram — Swap and Skip Requests (T-07)

```mermaid
flowchart LR
    Member["UT-02 Group member"]
    Owner["UT-03 Group owner"]
    Scheduler["UT-04 Scheduler"]

    subgraph System["Swap & skip"]
        UC14(["UC-14: Request swap"])
        UC15(["UC-15: Request skip"])
        UC16(["UC-16: Respond to swap/skip request"])
        Cancel(["Cancel own request"])
        Expire(["Expire pending request"])
        Upd(["Update assignment"])
    end

    Owner -.->|generalization| Member
    Member --> UC14
    Member --> UC15
    Member --> UC16
    Owner --> UC16
    Cancel -.->|«extend»| UC14
    Cancel -.->|«extend»| UC15
    UC16 -.->|«include»| Upd
    Scheduler --> Expire
```

**Functionality covered:** T-07 / FR-26–FR-29 / UC-14, UC-15, UC-16
**Diagram notes:** The target member responds to swap requests; the owner responds to skip requests. Accepting a request includes updating the assignment; the turn holder and the rotation order stay the same (FR-17). The requester can cancel a pending request. Pending requests expire when the instance is done or its period ends (one-time job: 24 hours after the due time, FR-28).

#### 3.3.8 Functionality-Specific Use Case Diagram — AI Assistant (T-10, T-11)

```mermaid
flowchart LR
    Member["UT-02 Group member"]
    Owner["UT-03 Group owner"]
    Scheduler["UT-04 Scheduler"]
    LLM["UT-06 LLM provider"]
    Email["UT-05 E-mail service"]

    subgraph System["AI assistant"]
        UC19(["UC-19: Create job from natural language"])
        Prev(["Review and confirm AI draft"])
        Fall(["Fall back to manual form"])
        UC20(["UC-20: Generate weekly fairness summary"])
        Met(["Compute fairness metrics"])
        Dig(["Send weekly digest"])
        Off(["Turn AI features off for group"])
    end

    Owner -.->|generalization| Member
    Member --> UC19
    Owner --> Off
    UC19 -.->|«include»| Prev
    Fall -.->|«extend»| UC19
    UC19 --> LLM
    Scheduler --> UC20
    UC20 -.->|«include»| Met
    Dig -.->|«extend»| UC20
    UC20 --> LLM
    Dig --> Email
```

**Functionality covered:** T-10, T-11 / FR-36–FR-43 / UC-19, UC-20
**Diagram notes:** The AI only proposes; confirmation by the user is always included. The manual-form fallback extends UC-19 when the LLM fails or AI is off. The weekly summary always computes metrics in code first; the LLM only turns them into text.

#### 3.3.9 Functionality-Specific Use Case Diagram — Development, Deployment and Reporting (T-12, T-13, T-14)

```mermaid
flowchart LR
    Dev["UT-07 Development team member"]
    Platform["UT-08 CI/CD & hosting platform"]

    subgraph System["Engineering workflow"]
        UC21(["UC-21: Run CI checks on pull request"])
        UC22(["UC-22: Deploy release to production"])
        UC23(["UC-23: Record AI contribution / AI error"])
        Smoke(["Run smoke tests"])
        Docs(["Publish API docs"])
    end

    Dev --> UC21
    Dev --> UC22
    Dev --> UC23
    UC21 --> Platform
    UC22 --> Platform
    UC22 -.->|«include»| Smoke
    UC22 -.->|«include»| Docs
```

**Functionality covered:** T-12, T-13, T-14 / FR-44–FR-51 / UC-21, UC-22, UC-23
**Diagram notes:** These use cases describe how the team builds, ships and reports on the product; they are included because the Project Plan defines them as tasks with deliverables D-05–D-07.

### 3.4 Use Cases

#### 3.4.1 Use Case Coverage Matrix

| Project Plan task ID | Functional requirement ID(s) | Use case ID(s) | Scenario ID(s) |
|---|---|---|---|
| T-01 | FR-01, FR-02, FR-03, FR-04 | UC-01, UC-02, UC-03 | SC-01, SC-02 |
| T-02 | FR-05–FR-09, FR-52–FR-56 | UC-04, UC-05, UC-06, UC-25, UC-26 | SC-01, SC-02, SC-07, SC-12 |
| T-03 | FR-10, FR-11, FR-12, FR-13, FR-14 | UC-07, UC-08, UC-09 | SC-04 |
| T-04 | FR-15, FR-16, FR-17, FR-18, FR-48 | UC-07, UC-10, UC-06 | SC-03, SC-07 |
| T-05 | FR-19, FR-20, FR-21, FR-22, FR-56, FR-57, FR-58 | UC-11, UC-12, UC-24 | SC-02, SC-03, SC-09 |
| T-06 | FR-23, FR-24, FR-25 | UC-12, UC-13 | SC-08 |
| T-07 | FR-26, FR-27, FR-28, FR-29 | UC-14, UC-15, UC-16 | SC-05, SC-06 |
| T-08 | FR-30, FR-31, FR-32 | UC-17 (included by UC-07–UC-09, UC-11–UC-16, UC-24, UC-26) | SC-10 |
| T-09 | FR-33, FR-34, FR-35 | UC-18 | SC-09 |
| T-10 | FR-36, FR-37, FR-38, FR-39, FR-43 | UC-19, UC-07 | SC-03 |
| T-11 | FR-40, FR-41, FR-42, FR-43 | UC-20 | SC-08 |
| T-12 | FR-44, FR-45, FR-46 | UC-21 | SC-11 |
| T-13 | FR-47, FR-48 | UC-22 | SC-11 |
| T-14 | FR-49, FR-50, FR-51 | UC-22, UC-23 | SC-11 |

All in-scope tasks of Project Plan Section 1.3 are covered, including the additions listed in Section 2.3. Optional-scope features are not documented because they are not part of the agreed scope.

#### 3.4.2 UC-01 — Register Account

| Field | Description |
|---|---|
| **Use case ID** | UC-01 |
| **Use case name** | Register account |
| **Goal / Purpose** | A visitor creates a personal account so that they can join groups and receive jobs. |
| **Actor(s)** | UT-01 — Visitor |
| **Related Project Plan task(s)** | T-01 |
| **Related functional requirement(s)** | FR-01, FR-02 |

**Pre-condition(s):**
The visitor is not logged in and has opened the TaskRota registration page.

**Main success flow:**

1. **Actor:** Opens the registration page.
2. **System:** Shows a form with first name, last name, e-mail and password fields.
3. **Actor:** Fills in the form and submits it.
4. **System:** Validates the input, checks that the e-mail is not registered, hashes the password with bcrypt and creates the account.
5. **System:** Logs the new user in (issues a JWT) and opens the empty "My jobs" page with options to create or join a group.

**Alternative flows:**

- **A1 — Visitor already has an account (branches from step 1):**
  1. The visitor selects "Log in" instead.
  2. The flow continues in UC-02.

**Exception / error flows (if applicable):**

- **E1 — Invalid input (occurs at step 4):** A required field is empty, the e-mail format is wrong or the password is shorter than the minimum length. The system highlights the fields with messages; nothing is stored; the flow returns to step 3.
- **E2 — E-mail already registered (occurs at step 4):** The system shows "An account with this e-mail already exists" and offers the login page; no account is created.

**Post-condition(s):**
A new user account exists with a hashed password, and the user is logged in.

#### 3.4.3 UC-02 — Log In / Log Out

| Field | Description |
|---|---|
| **Use case ID** | UC-02 |
| **Use case name** | Log in / log out |
| **Goal / Purpose** | A registered user starts an authenticated session to use the app, and ends it when finished. |
| **Actor(s)** | UT-01 — Visitor (log in), UT-02 — Group member (log out) |
| **Related Project Plan task(s)** | T-01 |
| **Related functional requirement(s)** | FR-02, FR-03 |

**Pre-condition(s):**
The user has a registered account (UC-01).

**Main success flow:**

1. **Actor:** Opens the login page and enters e-mail and password.
2. **System:** Verifies the password against the stored bcrypt hash.
3. **System:** Issues an expiring JWT and opens the "My jobs" page.
4. **Actor:** Uses the app; later selects "Log out".
5. **System:** Removes the token from the client and shows the login page.

**Alternative flows:**

- **A1 — Token expires during use (branches from step 4):**
  1. A request is sent with an expired token; the system rejects it with 401.
  2. The client shows "Your session has expired" and the login page; after logging in again the user returns to the page they were on.

**Exception / error flows (if applicable):**

- **E1 — Wrong credentials (occurs at step 2):** The system shows "E-mail or password is incorrect" without revealing which; no token is issued; the flow returns to step 1.

**Post-condition(s):**
After login, the client holds a valid token and protected pages are reachable; after logout, no token is stored and protected pages redirect to login.

#### 3.4.4 UC-03 — Manage Profile

| Field | Description |
|---|---|
| **Use case ID** | UC-03 |
| **Use case name** | Manage profile |
| **Goal / Purpose** | The user keeps personal data, password and notification preferences up to date. |
| **Actor(s)** | UT-02 — Group member |
| **Related Project Plan task(s)** | T-01, T-09, T-11 |
| **Related functional requirement(s)** | FR-04, FR-35, FR-42 |

**Pre-condition(s):**
The user is logged in.

**Main success flow:**

1. **Actor:** Opens the profile page.
2. **System:** Shows name, e-mail, reminder e-mail setting and weekly digest setting.
3. **Actor:** Changes one or more values and saves.
4. **System:** Validates and stores the changes.
5. **System:** Shows "Profile updated".

**Alternative flows:**

- **A1 — Change password (branches from step 3):**
  1. The user selects "Change password" and enters the current and the new password.
  2. The system checks the current password, stores the new bcrypt hash and confirms; the flow ends.
- **A2 — Cancel (branches from step 3):**
  1. The user leaves the page without saving; nothing changes.

**Exception / error flows (if applicable):**

- **E1 — Wrong current password (occurs in A1 step 2):** The system shows an error; the old password stays valid.
- **E2 — New e-mail already used by another account (occurs at step 4):** The system rejects the change and keeps the old e-mail.

**Post-condition(s):**
The stored profile and notification preferences equal the values the user saved; reminder and digest e-mails follow the new settings.

#### 3.4.5 UC-04 — Create Group

| Field | Description |
|---|---|
| **Use case ID** | UC-04 |
| **Use case name** | Create group |
| **Goal / Purpose** | A user sets up a shared space for jobs and invites others. |
| **Actor(s)** | UT-02 — Group member (becomes UT-03 — Group owner) |
| **Related Project Plan task(s)** | T-02 |
| **Related functional requirement(s)** | FR-05, FR-09, FR-56 |

**Pre-condition(s):**
The user is logged in.

**Main success flow:**

1. **Actor:** Selects "+" next to "My groups" in the navigation.
2. **System:** Asks for a group name.
3. **Actor:** Enters the name and confirms.
4. **System:** Creates the group, makes the user its owner and generates a unique invite code.
5. **System:** Opens the group page, marked *new* in the navigation, with a setup checklist (create the group ✓, invite members, add your first job), the invite panel (invite code with "Copy", invite link, invite by e-mail), an empty group calendar with AI quick-add and a link to the manual job form, and the member list containing the owner.

**Alternative flows:**

- **A1 — User cancels (branches from step 3):**
  1. The user closes the dialog; no group is created.
- **A2 — User continues the checklist (branches from step 5):**
  1. The user invites members (code: UC-05, e-mail: UC-25) or adds the first job (UC-07, UC-19); the checklist ticks each step and disappears once the group has a second member and its first job.

**Exception / error flows (if applicable):**

- **E1 — Empty or too long name (occurs at step 4):** The system shows a validation message; the flow returns to step 3.

**Post-condition(s):**
A new group exists with the user as its only member and owner, and it has a unique invite code; the group appears in the user's navigation.

#### 3.4.6 UC-05 — Join Group with Invite Code

| Field | Description |
|---|---|
| **Use case ID** | UC-05 |
| **Use case name** | Join group with invite code |
| **Goal / Purpose** | A user becomes a member of an existing group to share its jobs. |
| **Actor(s)** | UT-02 — Group member |
| **Related Project Plan task(s)** | T-02, T-04 |
| **Related functional requirement(s)** | FR-06, FR-09, FR-18, FR-52, FR-53 |

**Pre-condition(s):**
The user is logged in and has received a group's invite code, invite link or e-mail invitation.

**Main success flow:**

1. **Actor:** Selects "Join group" and enters the invite code.
2. **System:** Finds the group belonging to the code.
3. **System:** Adds the user as a member.
4. **System:** Adds the user to the rotation of every recurring job of the group that uses all members and re-plans the future turns (FR-18).
5. **System:** Opens the group page; the user now appears in the member list and the group appears in the user's navigation.

**Alternative flows:**

- **A1 — User opens an invite link or an e-mail invitation (branches from step 1):**
  1. The code or invitation is taken from the link; if the user is not logged in, UC-02 (or UC-01 for a new user) runs first.
  2. The flow continues at step 2; an e-mail invitation is marked as used and removed from the pending list.

**Exception / error flows (if applicable):**

- **E1 — Invalid code (occurs at step 2):** The system shows "Invite code not found" (also for a code that was regenerated); no membership is created.
- **E2 — Already a member (occurs at step 3):** The system shows "You are already a member" and opens the group page.
- **E3 — Invitation cancelled or expired (occurs at step 2 in A1):** The system shows "This invitation is no longer valid" and suggests asking the group for a new invitation or the invite code.

**Post-condition(s):**
The user is a member of the group and takes part in its all-member rotations.

#### 3.4.7 UC-06 — Leave Group / Remove Member

| Field | Description |
|---|---|
| **Use case ID** | UC-06 |
| **Use case name** | Leave group or remove member |
| **Goal / Purpose** | A member stops sharing a group's jobs, or the owner removes a member who no longer belongs. |
| **Actor(s)** | UT-02 — Group member (leave), UT-03 — Group owner (remove, transfer ownership) |
| **Related Project Plan task(s)** | T-02, T-04, T-08 |
| **Related functional requirement(s)** | FR-07, FR-08, FR-18, FR-31, FR-55 |

**Pre-condition(s):**
The actor is logged in and a member of the group.

**Main success flow:**

1. **Actor:** Opens the group page and selects "Leave group" in the danger zone.
2. **System:** Asks for confirmation and lists the actor's not-done instances that will be reassigned.
3. **Actor:** Confirms.
4. **System:** Removes the membership, removes the actor from all rotations and reassigns their not-done and future instances by the rotation rule (FR-17, FR-18).
5. **System:** Shows the actor's navigation without the group.

**Alternative flows:**

- **A1 — Owner removes another member (branches from step 1):**
  1. The owner selects "Remove" next to a member in the member list and confirms.
  2. The system performs step 4 for that member and shows the updated member list.
- **A2 — Owner leaves a group with other members (branches from step 2):**
  1. The system asks the owner to choose a new owner.
  2. The owner selects a member; the system transfers ownership; the flow continues at step 4.
- **A3 — Owner is the only member (branches from step 1):**
  1. "Leave group" is not offered; the danger zone shows "Delete group" instead (UC-26 A3).

**Exception / error flows (if applicable):**

- **E1 — Non-owner tries to remove a member (occurs in A1 step 1):** The system returns 403 and changes nothing (UC-17); the button is not displayed for non-owners.

**Post-condition(s):**
The departed member no longer has access to the group, appears in no rotation and has no future instances in it; past history entries are kept.

#### 3.4.8 UC-07 — Create One-time or Recurring Job

| Field | Description |
|---|---|
| **Use case ID** | UC-07 |
| **Use case name** | Create one-time or recurring job |
| **Goal / Purpose** | A member records a shared job so that it is assigned and tracked. |
| **Actor(s)** | UT-02 — Group member; UT-06 — LLM provider (category and effort suggestion) |
| **Related Project Plan task(s)** | T-03, T-04, T-10 |
| **Related functional requirement(s)** | FR-10, FR-13, FR-14, FR-15, FR-16, FR-38 |

**Pre-condition(s):**
The user is logged in and a member of the group.

**Main success flow:**

1. **Actor:** Selects "New job" on "My jobs" or on the group page (from "My jobs" the user also chooses the group).
2. **System:** Shows the job form (title, description, category, effort rating, type, due date / frequency, assignee or rotation).
3. **Actor:** Enters a title and description and selects *one-time* with a due date and an assignee.
4. **System:** Suggests a category and an effort rating based on the title and description.
5. **Actor:** Accepts or changes the category and the effort rating and saves.
6. **System:** Validates the input, checks access (UC-17), stores the job and its instance.
7. **System:** Shows the job on the group page and calendar and in the assignee's "My jobs".

**Alternative flows:**

- **A1 — Recurring job (branches from step 3):**
  1. The user selects *recurring*, a frequency (daily/weekly/monthly), start date, due time and rotation participants (all members by default).
  2. After step 6 the system creates the instances for the planning horizon and assigns them by the rotation rule (UC-10); the flow continues at step 7.
- **A2 — Unassigned one-time job (branches from step 3):**
  1. The user leaves the assignee empty.
  2. After saving, the job appears in the group's open jobs (see UC-09).
- **A3 — Create from text (branches from step 1):**
  1. The user chooses AI quick-add; the flow continues in UC-19.

**Exception / error flows (if applicable):**

- **E1 — Invalid input (occurs at step 6):** Missing title, missing due date, a due date in the past or an effort rating outside 1–5; the system marks the fields and the flow returns to step 3.
- **E2 — Suggestion unavailable (occurs at step 4):** The LLM fails or AI is off; the category field stays empty, the effort rating keeps its default (2), and the user may set both manually.

**Post-condition(s):**
The job is stored in the group with its effort rating; a one-time job has one instance that is assigned or unassigned; a recurring job has its instances for the planning horizon assigned to rotation participants.

#### 3.4.9 UC-08 — Edit or Delete Job

| Field | Description |
|---|---|
| **Use case ID** | UC-08 |
| **Use case name** | Edit or delete job |
| **Goal / Purpose** | Keep a job's details correct, or remove a job that is no longer needed. |
| **Actor(s)** | UT-02 — Group member (creator of the job), UT-03 — Group owner |
| **Related Project Plan task(s)** | T-03, T-08 |
| **Related functional requirement(s)** | FR-11, FR-12, FR-31 |

**Pre-condition(s):**
The job exists and the actor is its creator or the group owner.

**Main success flow:**

1. **Actor:** Opens the job and selects "Edit".
2. **System:** Shows the job form with current values.
3. **Actor:** Changes values (e.g. title, due time, effort rating) and saves.
4. **System:** Checks access (UC-17), validates and stores the changes; for a recurring job, applies them to future, not-completed instances only.
5. **System:** Shows the updated job.

**Alternative flows:**

- **A1 — Delete job (branches from step 1):**
  1. The actor selects "Delete"; the system asks for confirmation.
  2. On confirmation the system removes the job and its not-done instances, keeps completed instances in the history and returns to the group overview.
- **A2 — Change assignee of a one-time job (branches from step 3):**
  1. The actor selects another member or "unassigned"; the job moves to that member's "My jobs" or to the open list.

**Exception / error flows (if applicable):**

- **E1 — Actor is neither creator nor owner (occurs at step 4):** The system returns 403; nothing changes. (The UI hides the buttons, FR-32.)
- **E2 — Job was deleted meanwhile (occurs at step 4):** The system shows "This job no longer exists" and returns to the group overview.

**Post-condition(s):**
The job reflects the saved values, or it no longer exists while its completed history remains.

#### 3.4.10 UC-09 — Claim Open Job

| Field | Description |
|---|---|
| **Use case ID** | UC-09 |
| **Use case name** | Claim open job |
| **Goal / Purpose** | A member volunteers for an unassigned one-time job. |
| **Actor(s)** | UT-02 — Group member |
| **Related Project Plan task(s)** | T-03 |
| **Related functional requirement(s)** | FR-14, FR-30 |

**Pre-condition(s):**
The user is a member of the group and at least one unassigned one-time job exists.

**Main success flow:**

1. **Actor:** Opens the open jobs on the group page, or selects "Browse open jobs" on "My jobs".
2. **System:** Lists the open jobs with title, due date, category and effort rating.
3. **Actor:** Selects "Claim" on a job.
4. **System:** Checks access, assigns the job to the user atomically and removes it from the open list.
5. **System:** Shows the job in the user's "My jobs".

**Alternative flows:**

- **A1 — No open jobs (branches from step 2):**
  1. The system shows "No open jobs" with a link to create one; the flow ends.

**Exception / error flows (if applicable):**

- **E1 — Already claimed (occurs at step 4):** Another member claimed it first; the system shows "Already claimed by <first name>" and refreshes the list.

**Post-condition(s):**
The job has exactly one assignee, the claiming member, and is no longer in the open list.

#### 3.4.11 UC-10 — Generate and Rotate Recurring Instances

| Field | Description |
|---|---|
| **Use case ID** | UC-10 |
| **Use case name** | Generate and rotate recurring job instances |
| **Goal / Purpose** | Every recurring job always has its turns for the coming weeks, assigned fairly without anyone handing them out. |
| **Actor(s)** | UT-04 — Scheduler |
| **Related Project Plan task(s)** | T-04, T-13 |
| **Related functional requirement(s)** | FR-16, FR-17, FR-18, FR-48 |

**Pre-condition(s):**
At least one active recurring job exists with at least one rotation participant; the scheduler worker is running.

**Main success flow:**

1. **Actor (Scheduler):** Starts the generation run (once a day, at start-up and right after a recurring job is created).
2. **System:** For every active recurring job, finds the periods inside the planning horizon that have no instance yet.
3. **System:** For each such period, oldest first, selects the turn holder with the rotation rule (oldest most recent turn, then fewest turns, then join order).
4. **System:** Creates the instance with due date/time, effort rating, turn holder and assignee in one transaction per job.
5. **System:** Logs the run (jobs processed, instances created, duration); new instances appear in the calendars, on the group page and in the assignees' "My jobs".

**Alternative flows:**

- **A1 — Missed runs after restart (branches from step 1):**
  1. On start-up the scheduler runs steps 2–4 immediately, so periods that entered the horizon while it was down are filled, oldest first.
- **A2 — Instance already exists (branches from step 4):**
  1. A unique constraint on (job, period) prevents a duplicate; the period is skipped and the run continues.
- **A3 — Rotation participant no longer a member (branches from step 3):**
  1. The participant is ignored and the next eligible member is selected (FR-18).

**Exception / error flows (if applicable):**

- **E1 — Database error for one job (occurs at step 4):** The transaction for that job is rolled back and logged; other jobs continue; the job is retried in the next run.

**Post-condition(s):**
Each active recurring job has exactly one instance for every period inside the planning horizon, each assigned to a current member according to the rotation rule.

#### 3.4.12 UC-11 — View My Jobs and Group Overview

| Field | Description |
|---|---|
| **Use case ID** | UC-11 |
| **Use case name** | View my jobs and group overview |
| **Goal / Purpose** | The user sees what they have to do across all groups and the state of each group. |
| **Actor(s)** | UT-02 — Group member |
| **Related Project Plan task(s)** | T-05, T-08, T-11 |
| **Related functional requirement(s)** | FR-14, FR-19, FR-20, FR-22, FR-29, FR-30, FR-41 |

**Pre-condition(s):**
The user is logged in.

**Main success flow:**

1. **Actor:** Opens "My jobs" (start page).
2. **System:** Shows the counters (due today, this week, overdue, done this month), AI quick-add, and all instances assigned to the user in all groups, grouped into Overdue, Today and Later this week and sorted by due date; each row shows group, frequency, next member in the rotation, effort rating and due time, with a check box and a swap button.
3. **System:** Shows beside the list the newest swap request waiting for the user, the latest weekly summary card, and how many open jobs the user's groups have.
4. **Actor:** Selects a group in the navigation.
5. **System:** Checks membership and shows the group page: role, number of members and recurring jobs, current period, group calendar, open jobs, and members with their effort share this month.

**Alternative flows:**

- **A1 — Filter (branches from step 2):**
  1. The user filters by group or by type (recurring / one-time); the list updates.
- **A2 — No jobs (branches from step 2):**
  1. The system shows "Nothing to do" and links to the user's groups.
- **A3 — Owner view (branches from step 5):**
  1. For the owner the page also shows "Remove" next to members, the group settings and "Delete group" (UC-26).

**Exception / error flows (if applicable):**

- **E1 — Not a member of the requested group (occurs at step 5):** The system shows "Group not found" (UC-17); no data is revealed.

**Post-condition(s):**
The user has seen their current jobs and the group's status; no data is changed.

#### 3.4.13 UC-12 — Mark Job as Done

| Field | Description |
|---|---|
| **Use case ID** | UC-12 |
| **Use case name** | Mark job as done |
| **Goal / Purpose** | The assignee reports that the job is completed so that the group knows it is finished. |
| **Actor(s)** | UT-02 — Group member (assignee) |
| **Related Project Plan task(s)** | T-05, T-06, T-08 |
| **Related functional requirement(s)** | FR-19, FR-21, FR-22, FR-23, FR-28, FR-31 |

**Pre-condition(s):**
The user is logged in and is the assignee of an instance that is not done (overdue included).

**Main success flow:**

1. **Actor:** Ticks the check box of the instance in "My jobs".
2. **System:** Checks that the user is the assignee (UC-17).
3. **System:** Sets the status to *done* and stores the completion time.
4. **System:** Creates a history entry marked *on time*, with the instance's effort rating.
5. **System:** Keeps the instance in today's list, struck through, with "Done at <time>", and updates the counters, the calendars and the group page.

**Alternative flows:**

- **A1 — Instance was overdue (branches from step 4):**
  1. The history entry is marked *late* with the number of days late; the flow continues at step 5.
- **A2 — Undo within a short time (branches from step 5):**
  1. The user unticks the check box or taps "Undo" in the confirmation message; the status returns to its previous value and the history entry is removed.
- **A3 — Pending request on the instance (branches from step 3):**
  1. Any pending swap or skip request for the instance expires (FR-28).

**Exception / error flows (if applicable):**

- **E1 — User is not the assignee (occurs at step 2):** The system returns 403 and the status is unchanged.
- **E2 — Instance already done (occurs at step 3):** The system shows the current state and does nothing.

**Post-condition(s):**
The instance is *done* with a completion time, and exactly one history entry exists for it.

#### 3.4.14 UC-13 — View History and Statistics

| Field | Description |
|---|---|
| **Use case ID** | UC-13 |
| **Use case name** | View job history and contribution statistics |
| **Goal / Purpose** | Members see who did what and how fairly effort is shared. |
| **Actor(s)** | UT-02 — Group member |
| **Related Project Plan task(s)** | T-06 |
| **Related functional requirement(s)** | FR-23, FR-24, FR-25 |

**Pre-condition(s):**
The user is a member of at least one group.

**Main success flow:**

1. **Actor:** Opens "History & stats".
2. **System:** Preselects one of the user's groups and the last 30 days and shows jobs completed out of jobs due, the on-time rate and number completed late, swaps and skips, and the user's effort share against the fair share.
3. **System:** Shows each member's effort points and completed jobs against a fair-share line, the user's completed jobs per category, and the completion history (time, job, done by, effort, status: on time, N days late, swapped from <member>, skipped).
4. **Actor:** Changes the group or the period, or switches the history between "Everyone" and "Only me".
5. **System:** Updates the numbers, charts and list.

**Alternative flows:**

- **A1 — No history yet (branches from step 2):**
  1. The system shows "No completed jobs yet"; statistics show zeros.
- **A2 — More entries (branches from step 3):**
  1. The user selects "Load more"; the next page of history entries is appended.

**Exception / error flows (if applicable):**

- **E1 — Invalid custom date range (occurs at step 4):** End date before start date; the system shows a message and keeps the previous range.

**Post-condition(s):**
The user has seen history and statistics that match the stored completion records; nothing is changed.

#### 3.4.15 UC-14 — Request Swap

| Field | Description |
|---|---|
| **Use case ID** | UC-14 |
| **Use case name** | Request swap |
| **Goal / Purpose** | An assignee who cannot do a job asks another member to take it, optionally in exchange for one of theirs. |
| **Actor(s)** | UT-02 — Group member (requester) |
| **Related Project Plan task(s)** | T-07 |
| **Related functional requirement(s)** | FR-26, FR-28, FR-29 |

**Pre-condition(s):**
The requester is the assignee of an instance that is not done (it may be overdue).

**Main success flow:**

1. **Actor:** Selects the swap button on the instance in "My jobs", or opens "Swap requests" and chooses *Swap* in the new-request form.
2. **System:** Shows the form: the requester's job, "Swap with" (a member or anyone in the group), "Their job you'll take" (one of the target's not-done instances, or "Let them choose") and a message.
3. **Actor:** Fills in the form and sends it.
4. **System:** Stores a pending swap request, shows it in the waiting list of the target (or of every other member) with a badge, and in the requester's "Sent by you" list.
5. **System:** The target responds in UC-16.

**Alternative flows:**

- **A1 — Requester cancels (branches from step 4):**
  1. The requester selects "Cancel" while the request is pending; the request becomes *cancelled*; the instance is unchanged.

**Exception / error flows (if applicable):**

- **E1 — A pending request already exists for this instance (occurs at step 4):** The system shows the existing request instead of creating a second one.
- **E2 — Request expires (after step 4):** The instance is done or its period ends (one-time job: 24 hours after its due time) without an answer; the request becomes *expired*; the requester remains the assignee.

**Post-condition(s):**
A pending swap request exists, or (after A1/E2) the request is cancelled or expired and the instance is unchanged.

#### 3.4.16 UC-15 — Request Skip

| Field | Description |
|---|---|
| **Use case ID** | UC-15 |
| **Use case name** | Request skip |
| **Goal / Purpose** | An assignee who will be away asks to skip their turn of a recurring job. |
| **Actor(s)** | UT-02 — Group member (requester) |
| **Related Project Plan task(s)** | T-07 |
| **Related functional requirement(s)** | FR-27, FR-28, FR-29 |

**Pre-condition(s):**
The requester is the assignee of a not-done instance (overdue included) of a recurring job.

**Main success flow:**

1. **Actor:** Opens "Swap requests" and chooses *Skip* in the new-request form.
2. **System:** Asks for the job and an optional reason.
3. **Actor:** Sends the request.
4. **System:** Stores a pending skip request addressed to the group owner, shows it in the owner's waiting list with a badge and in the requester's "Sent by you" list as "asked group owner".
5. **System:** The owner responds in UC-16.

**Alternative flows:**

- **A1 — Requester is the owner (branches from step 4):**
  1. The system asks for confirmation instead of creating a request; on confirmation it applies the skip directly as in UC-16 A1.
- **A2 — Requester cancels (branches from step 4):**
  1. The request becomes *cancelled*; the instance is unchanged.

**Exception / error flows (if applicable):**

- **E1 — One-time job (occurs at step 2):** One-time jobs are not offered for skipping; the user may use swap (UC-14) or ask the creator to reassign (UC-08).
- **E2 — Request expires (after step 4):** As in UC-14 E2.

**Post-condition(s):**
A pending skip request exists for the owner, or the request is cancelled/expired and the instance is unchanged.

#### 3.4.17 UC-16 — Respond to Swap/Skip Request

| Field | Description |
|---|---|
| **Use case ID** | UC-16 |
| **Use case name** | Respond to swap or skip request |
| **Goal / Purpose** | The addressed member or owner accepts or rejects a request so that responsibility is clear. |
| **Actor(s)** | UT-02 — Group member (target of a swap), UT-03 — Group owner (approver of a skip) |
| **Related Project Plan task(s)** | T-07, T-04, T-08 |
| **Related functional requirement(s)** | FR-26, FR-27, FR-28, FR-29, FR-31 |

**Pre-condition(s):**
A pending swap request addressed to the actor or to everyone in one of the actor's groups, or a pending skip request in a group the actor owns, exists.

**Main success flow:**

1. **Actor:** Opens "Swap requests" (or sees the request card on "My jobs").
2. **System:** Shows the request: requester, group, the job the actor would take and the job they would give (if any), the message, the time sent, and how the actor's effort share for the month would change.
3. **Actor:** Selects "Accept" on a swap request.
4. **System:** Checks access, makes the actor the assignee of the requester's instance and, if a return instance was named, makes the requester the assignee of that instance.
5. **System:** Marks the request *accepted*, moves it to "Past requests" and updates both members' "My jobs" and calendars.

**Alternative flows:**

- **A1 — Owner approves a skip (branches from step 3):**
  1. The system reassigns the instance to the participant that the rotation rule chooses next (excluding the requester), records a *skipped* history entry for the requester and marks the request *accepted*.
- **A2 — Decline (branches from step 3):**
  1. The actor selects "Decline"; the request becomes *rejected*; the instance is unchanged and the requester sees the result.
- **A3 — Requester left the return job open (branches from step 4):**
  1. The system lists the actor's not-done instances in the group; the actor chooses one to give in return, or none, and confirms; the flow continues at step 4 with that choice.
- **A4 — Request sent to everyone (branches from step 4):**
  1. The first member whose acceptance is stored becomes the target; the request disappears from the other members' lists.

**Exception / error flows (if applicable):**

- **E1 — Request no longer pending (occurs at step 4):** It was cancelled, expired or already accepted by another member; the system shows its current status and changes nothing.
- **E2 — Actor not entitled (occurs at step 4):** A non-owner tries to approve a skip; the system returns 403.

**Post-condition(s):**
The request is *accepted* or *rejected*; after acceptance the instances have their new assignees, while turn holders and the rotation order are unchanged.

#### 3.4.18 UC-17 — Check Access Rights

| Field | Description |
|---|---|
| **Use case ID** | UC-17 |
| **Use case name** | Check access rights |
| **Goal / Purpose** | Ensure that users only see and change data of their own groups and only perform actions allowed for their role. |
| **Actor(s)** | Included use case — started by UC-07–UC-09, UC-11–UC-16, UC-24 and UC-26 on behalf of UT-02/UT-03 |
| **Related Project Plan task(s)** | T-08 |
| **Related functional requirement(s)** | FR-30, FR-31, FR-32, FR-03, FR-53–FR-55 |

**Pre-condition(s):**
A request to a group-scoped endpoint has been received.

**Main success flow:**

1. **System:** Validates the JWT and identifies the user.
2. **System:** Checks that the user is a member of the group that owns the requested resource.
3. **System:** If the action is restricted (complete, remove member, approve skip, edit/delete job, transfer ownership, regenerate invite code, rename group, change group settings, delete group), checks that the user is the assignee, the job creator or the owner as required.
4. **System:** Allows the calling use case to continue.

**Alternative flows:**

- **A1 — Rendering the UI (branches from step 4):**
  1. The frontend receives the user's role and hides actions the user is not allowed to perform (FR-32).

**Exception / error flows (if applicable):**

- **E1 — Missing or expired token (occurs at step 1):** 401; the client shows the login page.
- **E2 — Not a member (occurs at step 2):** 404 "not found", so the existence of the group is not revealed; the attempt is logged.
- **E3 — Role not sufficient (occurs at step 3):** 403 "not allowed"; nothing is changed.

**Post-condition(s):**
Either the request continues with a verified user and role, or it is rejected without any data being returned or changed.

#### 3.4.19 UC-18 — Send Due/Overdue Reminders

| Field | Description |
|---|---|
| **Use case ID** | UC-18 |
| **Use case name** | Send due and overdue reminders |
| **Goal / Purpose** | Assignees are reminded by e-mail so that fewer jobs are forgotten. |
| **Actor(s)** | UT-04 — Scheduler (primary), UT-05 — E-mail service |
| **Related Project Plan task(s)** | T-09, T-05 |
| **Related functional requirement(s)** | FR-22, FR-33, FR-34, FR-35 |

**Pre-condition(s):**
The scheduler and the e-mail provider are configured; instances with assignees exist.

**Main success flow:**

1. **Actor (Scheduler):** Starts the reminder run (periodically, e.g. every 15 minutes).
2. **System:** Finds instances whose due time has passed and that are not done (overdue, FR-22).
3. **System:** Selects instances entering the reminder window and newly overdue instances that have not had the corresponding e-mail yet, excluding users who turned reminders off.
4. **System:** Sends a due-soon or overdue e-mail through the e-mail service and records that it was sent.
5. **Actor (E-mail service):** Accepts the message for delivery.

**Alternative flows:**

- **A1 — User opted out (branches from step 3):**
  1. The instance is still shown as overdue in the app, but no e-mail is sent.

**Exception / error flows (if applicable):**

- **E1 — Provider failure (occurs at step 5):** The system logs the error and retries with back-off; after the last retry the failure is logged and the reminder remains visible in the app.
- **E2 — Scheduler restarted (before step 1):** On start-up the run catches up; records of sent e-mails prevent duplicates.

**Post-condition(s):**
Every eligible instance has received at most one due-soon e-mail and at most one overdue e-mail.

#### 3.4.20 UC-19 — Create Job from Natural Language

| Field | Description |
|---|---|
| **Use case ID** | UC-19 |
| **Use case name** | Create job from natural language (AI quick-add) |
| **Goal / Purpose** | A member creates a job quickly by describing it in one sentence. |
| **Actor(s)** | UT-02 — Group member; UT-06 — LLM provider |
| **Related Project Plan task(s)** | T-10 |
| **Related functional requirement(s)** | FR-36, FR-37, FR-38, FR-39, FR-43 |

**Pre-condition(s):**
The user is a member of the group and AI features are enabled for the group.

**Main success flow:**

1. **Actor:** Types into AI quick-add on "My jobs" (choosing the group) or on the group page, e.g. "Take out the bins every Monday evening, rotate between everyone", and selects "Draft job".
2. **System:** Sends the text (and members' first names only) to the LLM provider through the service layer.
3. **Actor (LLM provider):** Returns a structured draft.
4. **System:** Validates the draft against the JSON schema, computes the concrete dates in code and shows an editable preview, including the suggested category and effort rating, labelled "AI suggestion".
5. **Actor:** Reviews, optionally edits fields, and confirms.
6. **System:** Saves the job as in UC-07 steps 6–7.

**Alternative flows:**

- **A1 — User edits (branches from step 5):**
  1. The user changes e.g. the time or category; the edited values are saved.
- **A2 — User cancels (branches from step 5):**
  1. The draft is discarded; no job is created.

**Exception / error flows (if applicable):**

- **E1 — LLM timeout, error or rate limit (occurs at step 3):** The system opens the manual job form with the user's text in the description and a message "AI is not available right now".
- **E2 — Invalid or incomplete draft (occurs at step 4):** Fields that fail validation are left empty and highlighted in the preview; if the draft is unusable, E1 applies.
- **E3 — AI disabled for the group (occurs at step 1):** Quick-add is not shown; the manual form is used.

**Post-condition(s):**
Either a job confirmed by the user exists, or no job was created; no job was ever saved without confirmation.

#### 3.4.21 UC-20 — Generate Weekly Fairness Summary

| Field | Description |
|---|---|
| **Use case ID** | UC-20 |
| **Use case name** | Generate weekly fairness summary |
| **Goal / Purpose** | Each group gets an easy-to-read weekly picture of how evenly effort was shared. |
| **Actor(s)** | UT-04 — Scheduler (primary); UT-06 — LLM provider; UT-05 — E-mail service; UT-02 — Group member (reader) |
| **Related Project Plan task(s)** | T-11 |
| **Related functional requirement(s)** | FR-40, FR-41, FR-42, FR-43, FR-54 |

**Pre-condition(s):**
A week has ended; the group has at least one member.

**Main success flow:**

1. **Actor (Scheduler):** Starts the weekly summary run.
2. **System:** Computes per-member fairness metrics for the past week from history and assignments, including effort points and effort share against the fair share.
3. **System:** Sends the metrics with members' first names to the LLM provider.
4. **Actor (LLM provider):** Returns a short summary text.
5. **System:** Validates and stores the summary for the group and week and shows it on the members' "My jobs" pages, labelled "AI-generated" and with each member's effort share.
6. **System:** If the owner turned "Weekly AI summary email" on, sends the summary by e-mail to the group's members, except those who turned the digest off in their profile.

**Alternative flows:**

- **A1 — Summary already exists for this week (branches from step 2):**
  1. The run is skipped for that group (idempotency).
- **A2 — Summary e-mail off or no recipients (branches from step 6):**
  1. No digest is sent.

**Exception / error flows (if applicable):**

- **E1 — LLM unavailable or invalid output (occurs at step 4):** The plain metrics table is stored and shown instead; the digest contains the metrics.
- **E2 — AI suggestions turned off for the group (occurs at step 3):** No data is sent to the LLM; E1's fallback is used.

**Post-condition(s):**
One summary (AI text or plain metrics) exists per group and week and is visible on "My jobs"; if the group's summary e-mail is on, members who did not opt out received it.

#### 3.4.22 UC-21 — Run CI Checks on Pull Request

| Field | Description |
|---|---|
| **Use case ID** | UC-21 |
| **Use case name** | Run CI checks on pull request |
| **Goal / Purpose** | Only tested, reviewed code reaches `main`. |
| **Actor(s)** | UT-07 — Development team member; UT-08 — CI/CD platform |
| **Related Project Plan task(s)** | T-12 |
| **Related functional requirement(s)** | FR-44, FR-45, FR-46 |

**Pre-condition(s):**
The repository, Docker Compose setup and GitHub Actions workflow exist; the developer has written tests and code locally.

**Main success flow:**

1. **Actor:** Pushes a branch and opens a pull request (labelled if AI-assisted).
2. **Actor (CI platform):** Runs linting, pytest, Vitest, coverage, dependency audit, AI evaluation set and E2E tests.
3. **System:** Reports results and coverage on the pull request.
4. **Actor:** A second team member reviews the code (including AI-generated parts) and approves.
5. **Actor:** Merges into `main`; deployment starts (UC-22).

**Alternative flows:**

- **A1 — Review requests changes (branches from step 4):**
  1. The developer updates the branch; the flow returns to step 2.

**Exception / error flows (if applicable):**

- **E1 — A check fails (occurs at step 2):** Merging is blocked; the developer fixes the problem; if the cause was AI-generated code, it is logged in UC-23.

**Post-condition(s):**
Only pull requests with all checks green and an approval are merged into `main`.

#### 3.4.23 UC-22 — Deploy Release to Production

| Field | Description |
|---|---|
| **Use case ID** | UC-22 |
| **Use case name** | Deploy release to production |
| **Goal / Purpose** | The latest `main` is available to users over HTTPS with scheduler and documentation up to date. |
| **Actor(s)** | UT-08 — CI/CD and hosting platform (primary); UT-07 — Development team member |
| **Related Project Plan task(s)** | T-13, T-14 |
| **Related functional requirement(s)** | FR-47, FR-48, FR-49 |

**Pre-condition(s):**
A merge into `main` has happened; production secrets and database are configured.

**Main success flow:**

1. **Actor (Platform):** Builds the Docker images of backend, scheduler and frontend from `main`.
2. **System:** Runs Alembic migrations on the production database.
3. **Actor (Platform):** Starts the new version; the scheduler worker catches up on missed runs.
4. **System:** Runs smoke tests against the public HTTPS URL.
5. **System:** Publishes the updated OpenAPI documentation; the deployment is marked successful.

**Alternative flows:**

- **A1 — Manual redeploy (branches from step 1):**
  1. A team member triggers a redeploy of the current `main` (e.g. after a configuration change); the flow continues at step 1.

**Exception / error flows (if applicable):**

- **E1 — Migration or smoke test fails (occurs at step 2 or 4):** The platform keeps or restores the previous version; the team is notified and fixes the problem in a new pull request.
- **E2 — Platform limits block the service (occurs at step 3):** Per Project Plan R-05, the team moves to the other platform using the same Docker image.

**Post-condition(s):**
The public HTTPS URL serves the new version, smoke tests have passed, the scheduler runs, and the API documentation matches the deployed endpoints.

#### 3.4.24 UC-23 — Record AI Contribution / AI-Introduced Error

| Field | Description |
|---|---|
| **Use case ID** | UC-23 |
| **Use case name** | Record AI contribution or AI-introduced error |
| **Goal / Purpose** | The team can report accurately how the AI coding agent was used and what errors it caused. |
| **Actor(s)** | UT-07 — Development team member (AI usage reporting lead compiles) |
| **Related Project Plan task(s)** | T-14 |
| **Related functional requirement(s)** | FR-51, FR-50 |

**Pre-condition(s):**
GitHub labels for AI contributions and an AI-error log template exist (WBS-12.1).

**Main success flow:**

1. **Actor:** Uses the AI coding agent for code, tests or review on an issue.
2. **Actor:** Adds the AI label to the issue/PR and records effort and review time.
3. **Actor:** After review, notes whether any AI-introduced error was found.
4. **Actor (reporting lead):** Periodically collects all labelled items and AI-error entries.
5. **System (repository):** Holds the compiled AI usage report and the user guide in the documentation folder.

**Alternative flows:**

- **A1 — AI-introduced error found (branches from step 3):**
  1. The developer adds an entry to the AI-error log: description, how it was detected (test, review, production), and the fix commit.
  2. A regression test is added; the flow continues at step 4.

**Exception / error flows (if applicable):**

- **E1 — Missing label discovered (occurs at step 4):** The reporting lead asks the author to add the label and the missing data before the report is finalized.

**Post-condition(s):**
Every AI-assisted contribution and every AI-introduced error is recorded and included in the AI usage report.

#### 3.4.25 UC-24 — View My Calendar / Group Calendar

| Field | Description |
|---|---|
| **Use case ID** | UC-24 |
| **Use case name** | View my calendar or group calendar |
| **Goal / Purpose** | The user sees upcoming turns over time, for themselves across all groups or for a whole group, to plan ahead. |
| **Actor(s)** | UT-02 — Group member |
| **Related Project Plan task(s)** | T-05, T-08 |
| **Related functional requirement(s)** | FR-22, FR-30, FR-57, FR-58 |

**Pre-condition(s):**
The user is logged in and a member of at least one group.

**Main success flow:**

1. **Actor:** Opens "My calendar".
2. **System:** Shows the current month with the user's turns in all groups, coloured per group, overdue instances highlighted and done ones struck through, plus a "Today" panel with today's instances.
3. **Actor:** Switches between month and week view, moves to the previous or next month or week, or returns to today.
4. **System:** Shows the instances of the selected range inside the planning horizon.

**Alternative flows:**

- **A1 — Filter groups (branches from step 3):**
  1. The user unticks a group under "Show groups"; its instances are hidden.
- **A2 — Other members' turns (branches from step 3):**
  1. The user ticks "Also show other members' turns"; the instances of the other members of the shown groups appear with their names.
- **A3 — Group calendar (branches from step 1):**
  1. The user opens a group page; its calendar shows every instance of the group with its assignee (or "open") and a legend for the user's turns, other members' turns and overdue instances; daily jobs are left out of the month view with a note.
- **A4 — Open today's jobs (branches from step 2):**
  1. The user selects "Open in My jobs" in the "Today" panel and continues in UC-11 or UC-12.

**Exception / error flows (if applicable):**

- **E1 — Range beyond the planning horizon (occurs at step 4):** Only instances that already exist are shown, with a note that turns are planned only for the planning horizon.
- **E2 — Not a member of the group (occurs in A3):** The system shows "Group not found" (UC-17).

**Post-condition(s):**
The user has seen the turns for the selected range; nothing is changed.

#### 3.4.26 UC-25 — Invite Member by E-mail

| Field | Description |
|---|---|
| **Use case ID** | UC-25 |
| **Use case name** | Invite member by e-mail |
| **Goal / Purpose** | A member invites someone who does not have the invite code yet. |
| **Actor(s)** | UT-02 — Group member (inviter); UT-05 — E-mail service |
| **Related Project Plan task(s)** | T-02, T-09 |
| **Related functional requirement(s)** | FR-06, FR-52 |

**Pre-condition(s):**
The user is a member of the group.

**Main success flow:**

1. **Actor:** Enters an e-mail address under "Invite by email" on the group page and selects "Send".
2. **System:** Validates the address, creates a single-use invitation and sends an e-mail with the invite link through the e-mail service.
3. **System:** Shows the invitation under "Pending invites" with the time sent.
4. **Actor (invitee):** Opens the link and joins the group (UC-05 A1).
5. **System:** Removes the invitation from the pending list.

**Alternative flows:**

- **A1 — Cancel invitation (branches from step 3):**
  1. The inviter or the owner selects "Cancel"; the invitation is removed and its link stops working.
- **A2 — Share the code instead (branches from step 1):**
  1. The member selects "Copy" or "Copy invite link" and shares it in another channel; the flow continues in UC-05.

**Exception / error flows (if applicable):**

- **E1 — Invalid address or already a member (occurs at step 2):** The system shows a message and sends nothing.
- **E2 — E-mail delivery fails (occurs at step 2):** The system retries as in UC-18 E1; the invitation stays pending.
- **E3 — Invitation expires (after step 3):** After 7 days (proposed) the invitation is removed from the pending list and its link stops working.

**Post-condition(s):**
A pending invitation exists until it is used, cancelled or expired; no membership is created until the invitee joins.

#### 3.4.27 UC-26 — Manage Group Settings / Delete Group

| Field | Description |
|---|---|
| **Use case ID** | UC-26 |
| **Use case name** | Manage group settings or delete group |
| **Goal / Purpose** | The owner keeps the group's name, invite code and AI and e-mail settings right, and removes the group when it is no longer used. |
| **Actor(s)** | UT-03 — Group owner |
| **Related Project Plan task(s)** | T-02, T-08, T-10, T-11 |
| **Related functional requirement(s)** | FR-31, FR-42, FR-43, FR-53, FR-54, FR-55 |

**Pre-condition(s):**
The user is the owner of the group and has opened its page.

**Main success flow:**

1. **Actor:** Changes the group name or the check boxes "AI suggestions (quick add, effort)" and "Weekly AI summary email" under "Group settings".
2. **Actor:** Selects "Save settings".
3. **System:** Checks that the user is the owner (UC-17), then validates and stores the settings.
4. **System:** Shows the new name in every member's navigation and applies the settings to the AI features (FR-43) and the weekly digest (FR-42).

**Alternative flows:**

- **A1 — Regenerate invite code (branches from step 1):**
  1. The owner selects "Regenerate code" and confirms; the system creates a new code, and the old code and the links built from it stop working.
- **A2 — Delete group (branches from step 1):**
  1. The owner selects "Delete group" in the danger zone; the system asks for confirmation and warns that jobs and history will be removed for all members.
  2. On confirmation the system deletes the group with its jobs, instances, requests, invitations and history and returns the owner to "My jobs".
- **A3 — Owner is the only member (branches from step 1):**
  1. The danger zone offers only "Delete group"; the flow continues as in A2.

**Exception / error flows (if applicable):**

- **E1 — Non-owner request (occurs at step 3):** The settings section is not shown to members; a direct API request returns 403.
- **E2 — Empty or too long name (occurs at step 3):** The system shows a validation message and keeps the old name.

**Post-condition(s):**
The group has the saved name and settings, or, after A2/A3, the group and its data no longer exist and no member can open it.

---

## 4. User Interface Model

The ten mock-ups below show the most important user workflows. They were drawn in HTML/CSS from the requirements in Section 2; the source is [images/mockups.html](images/mockups.html). All screens share one set of example data (today is Wednesday, 16 December 2026), so the numbers on different screens agree with each other. The people are the personas of Section 3.2 and their group members; their details are invented.

Screens that look and work alike are represented once: the log-in page has the layout of UI-01, the edit-job form has the layout of UI-04, and the skip form is the second tab of the form in UI-08. Every screen except UI-01 has the same navigation on the left (FR-56): the four main pages, the badge with the number of requests waiting for the user, the user's groups with their member counts, "+" to create a group, "Join group" to enter an invite code, and the links Profile, Help and Log out. At phone width (down to 360 px, NFR-09) the columns are stacked into one.

| Screen ID | Screen name | User story ID(s) | Project Plan component(s) | Related requirement or use case ID(s) |
|---|---|---|---|---|
| UI-01 | Registration | US-02, US-04 | Auth pages (WBS-1.4), auth endpoints (WBS-1.2) | FR-01, FR-02; UC-01, UC-02 |
| UI-02 | My jobs | US-15, US-16, US-17, US-21, US-30 | Dashboard views (WBS-5.3), "My jobs" endpoints (WBS-5.2), completion logic (WBS-5.1), summary display (WBS-11.2) | FR-14, FR-19, FR-21, FR-22, FR-29, FR-36, FR-41, FR-56; UC-11, UC-12, UC-16 |
| UI-03 | AI quick-add and draft review | US-27, US-28 | AI quick-add (WBS-10.3), parsing endpoint (WBS-10.2) | FR-36–FR-39; UC-19 |
| UI-04 | Job form | US-09, US-10, US-11 | Job forms (WBS-3.4), job CRUD (WBS-3.2), assignment (WBS-3.3) | FR-10, FR-11, FR-13, FR-15, FR-38; UC-07, UC-08 |
| UI-05 | Group page | US-07, US-10, US-11, US-13, US-14, US-16, US-17, US-22 | Group pages (WBS-2.3), dashboard views (WBS-5.3), open-job list (WBS-3.4), rotation (WBS-4.2, WBS-4.3) | FR-08, FR-09, FR-14, FR-16–FR-18, FR-20, FR-32, FR-58; UC-06, UC-09, UC-11, UC-24 |
| UI-06 | Group setup, invitations and settings | US-06, US-07 | Group pages (WBS-2.3), group endpoints (WBS-2.2) | FR-05, FR-42, FR-43, FR-52–FR-56; UC-04, UC-25, UC-26 |
| UI-07 | My calendar | US-16, US-17 | Dashboard views (WBS-5.3), calendar data (WBS-5.2) | FR-57; UC-24 |
| UI-08 | Swap requests | US-20, US-21 | Swap/skip screens (WBS-7.2), workflow (WBS-7.1) | FR-26–FR-29; UC-14, UC-15, UC-16 |
| UI-09 | History & stats | US-18, US-19 | History and statistics UI (WBS-6.2) and endpoints (WBS-6.1) | FR-23–FR-25; UC-13 |
| UI-10 | Profile | US-03, US-04, US-25 | Profile page (WBS-1.4) and endpoints (WBS-1.3), reminder opt-out (WBS-9.2) | FR-04, FR-35, FR-42; UC-03 |

The user stories that have no screen are technical or belong to the engineering workflow (US-01, US-05, US-08, US-23, US-24, US-26, US-31 to US-41), or describe system behaviour whose result is visible on the screens above: the fair rotation (US-12) in the calendar of UI-05 and the weekly summary text (US-29) on UI-02.

### 4.1 UI-01 — Registration

![Registration form with first name, last name, e-mail and password, showing a validation message under the e-mail field](images/ui-01-register.png)

**Who and when:** a visitor (UT-01), here Elif in SC-01. The page opens from the public address or from an invite link.

**Elements:** the fields first name, last name, e-mail and password; "Create account" submits the form; "Log in" leads to the log-in page, which has the same layout with only e-mail and password.

**Feedback shown:** the e-mail address is incomplete, so the field has a red border and a message explains how to fix it. The other fields keep their values and nothing is stored (UC-01 E1).

**Leaving the screen:** after a successful registration the user is logged in and sees "My jobs" (UI-02), or joins the group directly if they came from an invite link. This supports US-02 and US-04.

### 4.2 UI-02 — My Jobs

![My jobs page with four counters, AI quick-add, jobs grouped into Overdue, Today and Later this week, a swap request, the weekly summary and the open-job count](images/ui-02-my-jobs.png)

**Who and when:** every group member (UT-02), here Mert. It is the start page after log-in.

**Elements:**
- **Counters:** jobs due today, due this week (Monday to Sunday, including overdue and done ones), overdue, and done this month.
- **AI quick-add:** a text field, a group selector and "Draft job", which opens UI-03. "New job" opens the manual form (UI-04).
- **Filters:** by group and by recurring or one-time jobs.
- **Job list:** Overdue, Today and Later this week. Each row shows title, group, frequency, the next member in the rotation, effort and due time. The check box marks the job as done; "Swap" opens the request form in UI-08 with this job filled in.
- **Right column:** the newest request with "Accept" and "Decline" and its effect on the user's effort share; the weekly summary, labelled "AI-generated", with each member's share; and the number of open jobs with a link to them.

**Feedback shown:** the overdue job has a red bar and says how late it is. The finished job stays in the list, struck through, with its completion time and "Undo" (UC-12 A2).

**Leaving the screen:** through the navigation, a swap button or the link to open jobs. The screen supports US-15, US-16, US-17, US-21 and US-30.

### 4.3 UI-03 — AI Quick-add and Draft Review

![Editable draft created by the AI from one sentence, with Create job and Cancel buttons](images/ui-03-ai-quick-add.png)

**Who and when:** a group member who selected "Draft job" on UI-02 or UI-05. Here Elif sets up the bins job of SC-03 at the end of October.

**Elements:** the original sentence stays visible at the top. The draft below it has a coloured frame and the label "AI suggestion". Title, description, type, frequency, due time, start date, category, effort and rotation participants can all be changed. "Create job" saves the job; "Cancel" discards the draft.

**Feedback shown:** a line states that nothing is saved until the user confirms (FR-37). The yellow box at the bottom is an annotation: it shows the message that appears with the manual form (UI-04) if the LLM is slow, fails or returns an unusable draft (FR-39, UC-19 E1).

**Leaving the screen:** "Create job" returns to the page the user came from, where the new job is visible; "Cancel" returns without a change. The screen supports US-27 and US-28.

### 4.4 UI-04 — Job Form

![Job form for a one-time job with AI suggestions for category and effort, and the fields that appear for recurring jobs](images/ui-04-job-form.png)

**Who and when:** a group member who selects "New job", or the creator or owner who edits a job. Here Deniz posts an open job (SC-04).

**Elements:** title, description, type, due date and time, assignee, category and effort. "Nobody yet: post as open job" leaves the job unassigned so that members can claim it (FR-13). Category and effort are filled in by the AI, carry the label "AI suggestion" and can be changed (FR-38). The second box is an annotation showing the fields that replace due date and assignee when "Recurring" is selected: frequency, start date, due time and rotation participants (FR-15).

**Feedback:** required fields are marked. Missing or invalid values are shown next to the field, in the style of UI-01. If no suggestion is available, the category stays empty and the effort stays at 2 (UC-07 E2).

**Leaving the screen:** "Save job" opens the group page (UI-05) with the new job; "Cancel" discards the input. The screen supports US-09, US-10 and US-11.

### 4.5 UI-05 — Group Page

![Group page with AI quick-add, a month calendar of all turns, open jobs with a Claim button, and the member list with effort shares](images/ui-05-group-page.png)

**Who and when:** members of the group, through "My groups" in the navigation. Here Elif, the owner, looks at "Kadıköy Flat".

**Elements:**
- **Header:** the user's role, the number of members and recurring jobs, and the current week. "Group settings" opens the owner's section shown in UI-06.
- **Calendar:** month or week view of every turn in the group with its assignee. The legend explains the styles for the user's turns, other members' turns, overdue, open and done jobs. A note says that daily jobs are left out of the month view.
- **Open jobs:** each with category, due date, effort and "Claim" (UC-09).
- **Members:** role and share of the effort points completed this month, with "Remove" for the owner.

**Feedback shown:** the overdue job of 15 December is highlighted. If someone else claims a job first, the message "Already claimed by <first name>" appears and the list is refreshed.

**Role differences:** members who are not the owner do not see "Group settings" and "Remove" (FR-32) and find "Leave group" in the danger zone at the bottom of the page. The screen supports US-07, US-10, US-11, US-13, US-14, US-16, US-17 and US-22.

### 4.6 UI-06 — Group Setup, Invitations and Settings

![Page of a new group with a setup checklist, invite code, e-mail invitation, pending invites, group settings and the danger zone](images/ui-06-group-setup.png)

**Who and when:** the owner of a group. The screen is shown directly after creating a group (UC-04); here Deniz has just created "Charity Event 2026" (SC-12). The empty calendar and AI quick-add of a new group have the layout of UI-05 and are left out of the mock-up.

**Elements:**
- **Checklist:** create the group (done), invite members, add your first job. It disappears when the group has a second member and its first job.
- **Invite members:** the invite code with "Copy", "Copy invite link" and "Regenerate code"; an invitation by e-mail with "Send"; and the pending invitations with "Cancel".
- **Group settings (owner only):** group name, AI suggestions and weekly summary e-mail, stored with "Save settings".
- **Danger zone:** "Delete group". Because Deniz is still the only member, "Leave group" is not offered (UC-06 A3).

**Feedback shown:** the marker "new" in the navigation, the ticked first step, the time an invitation was sent and when it expires, and warnings next to the two actions that cannot be undone. Deleting the group also asks for confirmation.

**Leaving the screen:** "New job" opens UI-04. The screen supports US-06 and US-07.

### 4.7 UI-07 — My Calendar

![Month calendar with the user's turns from two groups, a Today panel and check boxes to show or hide groups](images/ui-07-my-calendar.png)

**Who and when:** every member who wants to plan ahead, through "My calendar". Here Mert sees his turns in two groups (SC-02).

**Elements:** month and week view with previous, next and "Today"; one colour per group; the "Today" panel with time, group and done state and the link "Open in My jobs"; check boxes to show or hide groups; and an option to show other members' turns as well.

**Feedback shown:** the overdue job of 15 December is red, finished jobs are struck through and the current day is framed. A note explains that turns are planned only 5 weeks ahead, so later weeks are empty (UC-24 E1).

**Leaving the screen:** "Open in My jobs" leads to UI-02, where jobs are completed. The calendar itself changes nothing. The screen supports US-16 and US-17.

### 4.8 UI-08 — Swap Requests

![Swap requests page with a request waiting for the user, a request sent by the user, past requests and the form for a new request](images/ui-08-swap-requests.png)

**Who and when:** members who want to trade or skip a turn, and the owner who decides about skips. Users reach it through the navigation badge or a "Swap" button on UI-02. Here Mert has sent the request of SC-05 and has received one from Burak.

**Elements:**
- **Waiting for you:** the job to take, the job to give in return, the message and the effect on the user's effort share, with "Accept" and "Decline". Burak left the return job open, so Mert can choose one or give nothing (UC-16 A3).
- **Sent by you:** pending requests with "Cancel".
- **Past requests:** accepted, rejected, cancelled and expired requests.
- **New request:** tab "Swap" with the user's job, the recipient (one member or anyone in the group), the job to take in return and a message. The tab "Skip" asks only for the job and an optional reason and goes to the owner (UC-15).

**Feedback shown:** the status label of each request and the share preview. The preview (23 % → 25 %) counts the effort of all jobs assigned to each member in the month, finished or not, because the job in question has not been done yet. The share on UI-05 counts only finished jobs, as defined in Section 1.

**Leaving the screen:** after an answer the request moves to "Past requests" and the new assignments appear on UI-02, UI-05 and UI-07. The screen supports US-20 and US-21.

### 4.9 UI-09 — History & Stats

![History and statistics page with four key figures, effort points per member with a fair-share line, completed jobs by category and the completion history](images/ui-09-history-stats.png)

**Who and when:** every member who wants to check how evenly the work is shared. Here Mert looks at the last 30 days of "Kadıköy Flat".

**Elements:**
- **Selectors:** group and period (7, 30 or 90 days, or a custom range).
- **Key figures:** completed out of due jobs, on-time rate, swaps and skips, and the user's effort share next to the fair share.
- **Effort points per member:** a bar for each member, with the number of completed jobs. The dashed line is the fair share: 45 points ÷ 4 members = 11.25.
- **Your completed jobs by category.**
- **Completion history:** time, job, member, effort and status, for everyone or only the user, with "Load more".

**Feedback shown:** labels for on time, late and swapped jobs. If there is no history yet, the page says "No completed jobs yet" (UC-13 A1).

**Leaving the screen:** through the navigation; the screen changes no data. It supports US-18 and US-19.

### 4.10 UI-10 — Profile

![Profile page with personal data, e-mail notification settings and a password form showing an error for a wrong current password](images/ui-10-profile.png)

**Who and when:** every logged-in user, through "Profile" at the bottom of the navigation.

**Elements:** first name, last name and e-mail; check boxes for reminder e-mails (FR-35) and for the weekly summary (FR-42); "Save changes"; and a separate form to change the password, which asks for the current password.

**Feedback shown:** "Profile updated" after saving, and an error under the current password when it is wrong. The old password then stays valid (UC-03 E1). Both messages are shown together only for illustration.

**Leaving the screen:** through the navigation. The screen supports US-03, US-04 and US-25.

---

## 5. Flow Diagrams

### 5.1 General Data Model

The entity–relationship diagram shows the data stored in the PostgreSQL database (D-03). `PK` is a primary key, `FK` a foreign key and `UK` a unique value. On the relationship lines, `||` means exactly one, `|o` or `o|` zero or one, and `o{` zero or more.

```mermaid
erDiagram
    USER ||--o{ MEMBERSHIP : "has"
    GROUP ||--|{ MEMBERSHIP : "consists of"
    GROUP ||--o{ INVITATION : "has"
    USER ||--o{ INVITATION : "sends"
    GROUP ||--o{ JOB : "owns"
    USER ||--o{ JOB : "creates"
    CATEGORY |o--o{ JOB : "classifies"
    JOB ||--o{ ROTATION_ENTRY : "rotates among"
    USER ||--o{ ROTATION_ENTRY : "takes turns in"
    JOB ||--o{ JOB_INSTANCE : "occurs as"
    USER |o--o{ JOB_INSTANCE : "is assignee of"
    USER |o--o{ JOB_INSTANCE : "is turn holder of"
    JOB_INSTANCE ||--o{ HISTORY_ENTRY : "is recorded in"
    USER ||--o{ HISTORY_ENTRY : "completed or skipped"
    USER |o--o{ HISTORY_ENTRY : "was swapped out in"
    JOB_INSTANCE ||--o{ REQUEST : "is offered in"
    JOB_INSTANCE |o--o{ REQUEST : "is given in return in"
    USER ||--o{ REQUEST : "sends"
    USER |o--o{ REQUEST : "receives"
    JOB_INSTANCE ||--o{ REMINDER : "triggers"
    USER ||--o{ REMINDER : "gets"
    GROUP ||--o{ WEEKLY_SUMMARY : "has"

    USER {
        int user_id PK
        string email UK
        string password_hash
        string first_name
        string last_name
        boolean reminder_emails
        boolean digest_emails
    }
    GROUP {
        int group_id PK
        string name
        string invite_code UK
        string time_zone
        boolean ai_enabled
        boolean summary_email_enabled
    }
    MEMBERSHIP {
        int membership_id PK
        int group_id FK
        int user_id FK
        string role "owner or member"
        datetime joined_at
    }
    INVITATION {
        int invitation_id PK
        int group_id FK
        int invited_by FK
        string email
        string token_hash UK
        string status
        datetime sent_at
        datetime expires_at
    }
    CATEGORY {
        int category_id PK
        string name UK
    }
    JOB {
        int job_id PK
        int group_id FK
        int created_by FK
        int category_id FK "optional"
        string title
        string description "optional"
        int effort_rating "1 to 5"
        string job_type "one-time or recurring"
        string frequency "recurring only"
        date start_date "recurring only"
        time due_time "recurring only"
        boolean uses_all_members
        datetime deleted_at "optional"
    }
    ROTATION_ENTRY {
        int rotation_entry_id PK
        int job_id FK
        int user_id FK
        datetime joined_at
    }
    JOB_INSTANCE {
        int instance_id PK
        int job_id FK
        int turn_holder_id FK "recurring only"
        int assignee_id FK "empty if open"
        date period_start "recurring only"
        datetime due_at
        int effort_rating
        string status
        datetime done_at "optional"
    }
    HISTORY_ENTRY {
        int history_id PK
        int instance_id FK
        int member_id FK
        int swapped_from_id FK "optional"
        string outcome "completed or skipped"
        datetime recorded_at
        int effort_rating
        int days_late
        boolean is_late
    }
    REQUEST {
        int request_id PK
        int instance_id FK
        int return_instance_id FK "optional"
        int requester_id FK
        int target_id FK "optional"
        string type "swap or skip"
        boolean sent_to_everyone
        string message "optional"
        string status
        datetime created_at
        datetime resolved_at "optional"
    }
    REMINDER {
        int reminder_id PK
        int instance_id FK
        int user_id FK
        string kind "due soon or overdue"
        string status
        int attempts
        datetime sent_at "optional"
    }
    WEEKLY_SUMMARY {
        int summary_id PK
        int group_id FK
        date week_start
        string summary_text "empty if AI failed"
        json metrics
        datetime digest_sent_at "optional"
    }
```

**Entities**

Every entity has its own numeric primary key, named after the entity.

| Entity | Purpose | Significant attributes | Foreign keys |
|---|---|---|---|
| USER | A registered account (FR-01, FR-04). | `email` is unique; only the bcrypt hash of the password is stored; two switches hold the e-mail preferences. | — |
| GROUP | A set of people who share jobs (FR-05, FR-54). | `invite_code` is unique and is replaced when regenerated; `time_zone` is Europe/Istanbul for now; two switches hold the AI and summary e-mail settings. | — |
| MEMBERSHIP | Connects users and groups, because a user can be in many groups and a group has many users. | `role` (owner or member); `joined_at`. | `group_id`, `user_id` |
| INVITATION | An invitation by e-mail (FR-52). | `token_hash` identifies the single-use link; `status` (pending, used, cancelled, expired); `expires_at`. | `group_id`, `invited_by` → USER |
| CATEGORY | The list of categories, e.g. Cleaning, Kitchen, Waste, Admin, Shopping. | `name` is unique. | — |
| JOB | The definition of a one-time or recurring job (FR-10, FR-15). | `frequency`, `start_date` and `due_time` are used only by recurring jobs; `uses_all_members` decides whether new members join the rotation; `deleted_at` marks a deleted job whose history is kept. | `group_id`, `created_by` → USER, `category_id` (optional) |
| ROTATION_ENTRY | The participants of a recurring job's rotation (FR-15, FR-18). | `joined_at` is the last tie-breaker of the rotation rule (FR-17). | `job_id`, `user_id` |
| JOB_INSTANCE | One concrete turn with its due time (FR-16). | `effort_rating` is a copy, so later edits do not change the past; `status` is unassigned, assigned or done. | `job_id`, `assignee_id` → USER, `turn_holder_id` → USER |
| HISTORY_ENTRY | A completed or skipped turn; the basis of all statistics (FR-23). | `outcome`, `effort_rating`, `is_late`, `days_late`. | `instance_id`, `member_id` → USER, `swapped_from_id` → USER (optional) |
| REQUEST | A swap or skip request (FR-26–FR-28). | `type`; `status` (pending, accepted, rejected, cancelled, expired); `sent_to_everyone`. | `instance_id`, `return_instance_id` → JOB_INSTANCE (optional), `requester_id` → USER, `target_id` → USER (optional) |
| REMINDER | A due-soon or overdue e-mail (FR-33–FR-35). | `kind`; `status` and `attempts` control the retries. | `instance_id`, `user_id` |
| WEEKLY_SUMMARY | The weekly fairness summary of a group (FR-40–FR-42). | `metrics` as JSON; `summary_text` stays empty if the AI failed or is off; `digest_sent_at` prevents a second e-mail. | `group_id` |

**Relationships**

| Relationship | Cardinality and optionality |
|---|---|
| USER – MEMBERSHIP – GROUP | A user has zero or more memberships. A group has at least one, because its owner is always a member. Each membership belongs to exactly one user and one group. |
| GROUP – INVITATION – USER | A group has zero or more invitations. Each belongs to one group and was sent by one user. The invited person may not have an account yet, so only the e-mail address is stored. |
| GROUP – JOB – USER | A group has zero or more jobs. Each job belongs to one group and has one creator. |
| CATEGORY – JOB | A job has zero or one category; a category is used by zero or more jobs. |
| JOB – ROTATION_ENTRY – USER | A recurring job has at least one rotation entry when it is created; a one-time job has none. Each entry belongs to one job and one user. |
| JOB – JOB_INSTANCE | A one-time job has one instance; a recurring job has one for each period of the planning horizon. A deleted job may have none left, so the minimum is zero. |
| USER – JOB_INSTANCE (assignee) | An instance has zero or one assignee; it is empty only for an open job. |
| USER – JOB_INSTANCE (turn holder) | An instance of a recurring job has one turn holder; a one-time job has none. |
| JOB_INSTANCE – HISTORY_ENTRY – USER | An instance has no entry until it is completed or skipped. It can have several, for example one skip and one completion. Each entry belongs to one instance and one member. |
| USER – HISTORY_ENTRY (swapped from) | An entry names the original assignee only if the instance changed hands by a swap; otherwise the key is empty. |
| JOB_INSTANCE – REQUEST | Each request concerns one instance and may name one return instance. An instance can appear in zero or more requests. |
| USER – REQUEST | Each request has one requester. The target is empty for a request to everyone until someone accepts, and for a skip, which goes to the owner. |
| JOB_INSTANCE – REMINDER – USER | An instance has zero to two reminders (due soon, overdue). Each was sent to one user. |
| GROUP – WEEKLY_SUMMARY | A group has zero or more summaries, at most one for each week. |

**Business rules enforced by the model**

- A user can be in the same group only once: (`group_id`, `user_id`) is unique in MEMBERSHIP. Exactly one membership of each group has the role *owner*.
- A job has at most one instance per period: (`job_id`, `period_start`) is unique in JOB_INSTANCE. This keeps the scheduler idempotent (FR-16, NFR-10).
- The same protection applies to REMINDER (`instance_id`, `kind`) and WEEKLY_SUMMARY (`group_id`, `week_start`).
- An instance has at most one pending request (UC-14 E1) and at most one *completed* history entry. Undoing a completion removes the entry (UC-12 A2).
- `assignee_id` and `turn_holder_id` are separate because a swap or skip changes who does the job, not whose turn it was (FR-17).
- *Overdue* is not stored. It is calculated from `due_at` and `status` when data is read (FR-22).
- Deleting a job removes its not-done instances and keeps the completed ones (FR-12). Deleting a group removes everything that belongs to it (FR-55). When a member leaves, the membership and rotation entries are removed, but history entries stay.
- Log-in tokens and unconfirmed AI drafts are not stored. Tokens are checked by signature and expiry date; drafts exist only in the browser until the user confirms them.

### 5.2 Important Data Considerations

| Interface or data exchange | Format or mechanism | Reason for choice | Validation or compatibility constraints |
|---|---|---|---|
| Frontend ↔ backend | REST over HTTPS with JSON; asynchronous requests (Ajax) through Axios | Pages update without reloading, and JSON maps directly to TypeScript and Pydantic types | UTF-8 for Turkish characters; Pydantic checks every request; invalid input returns 422 with the affected fields; types are generated from OpenAPI |
| Authentication | JWT in the `Authorization: Bearer` header | The API does not need to store sessions | Signed and expiring; missing, forged or expired tokens return 401 (FR-03) |
| API description | OpenAPI document (JSON), generated by FastAPI | One contract for both sides, so the frontend can start with mocked responses | Must match the deployed endpoints (FR-49) |
| Dates and times | ISO 8601 text in JSON; UTC in the database | Unambiguous and easy to sort | Converted to the group's time zone for display, periods and reminders |
| Backend ↔ LLM provider | JSON over HTTPS; the answer must follow a JSON schema | Free text becomes fields the job form can use | Pydantic validation, hard timeout and fallback (FR-39); no e-mail addresses, passwords or tokens (NFR-04) |
| Backend ↔ e-mail service | SMTP or the provider's HTTPS API; HTML e-mail with a plain-text version | Supported by all common providers and mail programs | UTF-8; retry after failures (FR-35); sandbox mode in tests |
| Invite links | HTTPS link with a random token or the invite code | Works in e-mail and chat | E-mail tokens work once and expire; only a hash is stored; links contain no personal data |
| Weekly metrics | JSON column in PostgreSQL (`metrics`) | One value set per member, read and written as a whole | Checked against a Pydantic schema before saving |

**How these choices affect the system.** JSON is used everywhere, so frontend, backend and AI module share the same schemas, and a change to a field is visible in the OpenAPI document and in the generated TypeScript types. Asynchronous requests mean that each page needs a loading and an error state; this matters most for AI drafts, which may take up to 5 seconds (NFR-06). XML is not used because no connected system needs it, and there is no file import or export because CSV export is optional scope.

The LLM never calculates dates (Project Plan R-10). It returns the time expression in parts, and the backend turns them into a start date and due time. Example for the sentence in SC-03:

```json
{
  "title": "Take out the bins",
  "description": "Take out all bins on Monday evening.",
  "job_type": "recurring",
  "frequency": "weekly",
  "weekday": "monday",
  "time_of_day": "evening",
  "category": "Waste",
  "effort_rating": 1,
  "rotation": "all_members"
}
```

### 5.3 Data Flow Diagrams

**Notation.** Orange rectangles are external entities, green rounded boxes are processes and blue cylinders are data stores. Arrows carry the names of the data. To avoid crossing lines, the same external entity or store is drawn several times in Levels 1 and 2; boxes with the same name are the same element.

**Scope.** The diagrams show the product. The Scheduler (UT-04) is part of the system: it starts processes 4.0, 6.5, 7.0 and 8.0 at set times but supplies no data, so it is not an external entity. The engineering workflow (UT-07, UT-08) is outside the product and is not shown. Each request is checked against the user's token; the processes that work on group data read *Members and roles* or the group data from D2 for the access check (UC-17).

#### 5.3.1 Level 0

```mermaid
flowchart LR
    V["UT-01 Visitor"]:::ext
    P0("0<br/>TaskRota"):::proc
    M["UT-02 Group member"]:::ext
    O["UT-03 Group owner"]:::ext
    E["UT-05 E-mail service"]:::ext
    L["UT-06 LLM provider"]:::ext
    V -->|"Registration data<br/>Log-in credentials"| P0
    P0 -->|"Access token or sign-in error"| V
    M -->|"Profile changes<br/>Group and invitation data<br/>Job data<br/>Open-job claim<br/>Completed job<br/>View and filter selection<br/>Swap or skip request<br/>Answer or cancellation<br/>Job description text<br/>Confirmed or edited draft"| P0
    P0 -->|"Profile data<br/>Group details<br/>Saved job or error message<br/>Job lists and calendars<br/>History and statistics<br/>Request status and share preview<br/>Editable AI draft<br/>Weekly summary"| M
    O -->|"Group settings and member changes<br/>Skip decision"| P0
    P0 -->|"Pending skip requests"| O
    P0 -->|"Reminder, invitation and digest e-mails"| E
    E -->|"Delivery status"| P0
    P0 -->|"Job text and weekly metrics"| L
    L -->|"Job draft, suggestions and summary text"| P0
    classDef ext fill:#fdebd0,stroke:#7a4a05,color:#222
    classDef proc fill:#dff1ee,stroke:#0b6b62,color:#222
```

The context diagram shows TaskRota as one process with five external entities:

| External entity | Sends to TaskRota | Receives from TaskRota |
|---|---|---|
| UT-01 Visitor | Registration data; Log-in credentials | Access token or sign-in error |
| UT-02 Group member | Profile changes; Group and invitation data; Job data; Open-job claim; Completed job; View and filter selection; Swap or skip request; Answer or cancellation; Job description text; Confirmed or edited draft | Profile data; Group details; Saved job or error message; Job lists and calendars; History and statistics; Request status and share preview; Editable AI draft; Weekly summary |
| UT-03 Group owner | Group settings and member changes; Skip decision | Pending skip requests |
| UT-05 E-mail service | Delivery status | Reminder, invitation and digest e-mails |
| UT-06 LLM provider | Job draft, suggestions and summary text | Job text and weekly metrics |

The group owner is also a group member. The diagram shows only the additional flows of the owner role. The LLM provider receives no e-mail addresses or passwords (NFR-04).

#### 5.3.2 Level 1

```mermaid
flowchart LR
    V_1_0["UT-01 Visitor"]:::ext
    P1_0("1.0<br/>Manage accounts"):::proc
    M_1_0["UT-02 Group member"]:::ext
    D1_1_0[("D1 Users")]:::store
    M_2_0["UT-02 Group member"]:::ext
    P2_0("2.0<br/>Manage groups"):::proc
    O_2_0["UT-03 Group owner"]:::ext
    D2_2_0[("D2 Groups and memberships")]:::store
    D1_2_0[("D1 Users")]:::store
    P4_0("4.0<br/>Generate and rotate instances"):::proc
    P7_0("7.0<br/>Send e-mails"):::proc
    M_3_0["UT-02 Group member"]:::ext
    P3_0("3.0<br/>Manage jobs"):::proc
    D2_3_0[("D2 Groups and memberships")]:::store
    D3_3_0[("D3 Jobs and rotations")]:::store
    D4_3_0[("D4 Job instances")]:::store
    P8_0("8.0<br/>Assist with AI"):::proc
    D2_4_0[("D2 Groups and memberships")]:::store
    D3_4_0[("D3 Jobs and rotations")]:::store
    D4_4_0[("D4 Job instances")]:::store
    P6_0("6.0<br/>Handle swap and skip requests"):::proc
    M_5_0["UT-02 Group member"]:::ext
    P5_0("5.0<br/>Track jobs and statistics"):::proc
    D1_5_0[("D1 Users")]:::store
    D2_5_0[("D2 Groups and memberships")]:::store
    D3_5_0[("D3 Jobs and rotations")]:::store
    D4_5_0[("D4 Job instances")]:::store
    D6_5_0[("D6 Requests")]:::store
    D5_5_0[("D5 History")]:::store
    M_6_0["UT-02 Group member"]:::ext
    O_6_0["UT-03 Group owner"]:::ext
    D1_6_0[("D1 Users")]:::store
    D2_6_0[("D2 Groups and memberships")]:::store
    D4_6_0[("D4 Job instances")]:::store
    D5_6_0[("D5 History")]:::store
    D6_6_0[("D6 Requests")]:::store
    D1_7_0[("D1 Users")]:::store
    D3_7_0[("D3 Jobs and rotations")]:::store
    D4_7_0[("D4 Job instances")]:::store
    D7_7_0[("D7 Reminders")]:::store
    E_7_0["UT-05 E-mail service"]:::ext
    M_8_0["UT-02 Group member"]:::ext
    L_8_0["UT-06 LLM provider"]:::ext
    D1_8_0[("D1 Users")]:::store
    D2_8_0[("D2 Groups and memberships")]:::store
    D4_8_0[("D4 Job instances")]:::store
    D5_8_0[("D5 History")]:::store
    D6_8_0[("D6 Requests")]:::store
    D8_8_0[("D8 Weekly summaries")]:::store
    V_1_0 -->|"Registration data<br/>Log-in credentials"| P1_0
    P1_0 -->|"Access token or sign-in error"| V_1_0
    M_1_0 -->|"Profile changes"| P1_0
    P1_0 -->|"Profile data"| M_1_0
    P1_0 -->|"New or changed user record"| D1_1_0
    D1_1_0 -->|"Stored user record"| P1_0
    M_2_0 -->|"Group and invitation data"| P2_0
    P2_0 -->|"Group details"| M_2_0
    O_2_0 -->|"Group settings and member changes"| P2_0
    P2_0 -->|"New or changed group data"| D2_2_0
    D2_2_0 -->|"Stored group data"| P2_0
    D1_2_0 -->|"Member names"| P2_0
    P2_0 -->|"Membership change"| P4_0
    P2_0 -->|"Invitation to send"| P7_0
    M_3_0 -->|"Job data<br/>Open-job claim"| P3_0
    P3_0 -->|"Saved job or error message"| M_3_0
    D2_3_0 -->|"Members and roles"| P3_0
    P3_0 -->|"Job definition"| D3_3_0
    D3_3_0 -->|"Stored job definition"| P3_0
    P3_0 -->|"One-time instance and claimant"| D4_3_0
    D4_3_0 -->|"Open instances"| P3_0
    P3_0 -->|"New or changed recurring job"| P4_0
    P3_0 -->|"Title and description"| P8_0
    P8_0 -->|"Category and effort suggestion<br/>Confirmed job draft"| P3_0
    D2_4_0 -->|"Current members"| P4_0
    D3_4_0 -->|"Recurring jobs and rotation entries"| P4_0
    P4_0 -->|"Updated rotation entries"| D3_4_0
    D4_4_0 -->|"Existing instances and turns"| P4_0
    P4_0 -->|"New and reassigned instances"| D4_4_0
    P6_0 -->|"Approved skip"| P4_0
    M_5_0 -->|"Completed job<br/>View and filter selection"| P5_0
    P5_0 -->|"Job lists and calendars<br/>History and statistics"| M_5_0
    D1_5_0 -->|"Member names"| P5_0
    D2_5_0 -->|"Members and roles"| P5_0
    D3_5_0 -->|"Job details"| P5_0
    D4_5_0 -->|"Instances with status"| P5_0
    P5_0 -->|"Done status and time"| D4_5_0
    D6_5_0 -->|"Accepted swaps"| P5_0
    P5_0 -->|"Completion entry"| D5_5_0
    D5_5_0 -->|"History entries"| P5_0
    M_6_0 -->|"Swap or skip request<br/>Answer or cancellation"| P6_0
    O_6_0 -->|"Skip decision"| P6_0
    P6_0 -->|"Request status and share preview"| M_6_0
    P6_0 -->|"Pending skip requests"| O_6_0
    D1_6_0 -->|"Member names"| P6_0
    D2_6_0 -->|"Members and roles"| P6_0
    D4_6_0 -->|"Instances involved"| P6_0
    D5_6_0 -->|"Completed effort"| P6_0
    P6_0 -->|"New request or status change"| D6_6_0
    D6_6_0 -->|"Stored requests"| P6_0
    P6_0 -->|"Swapped assignees"| D4_6_0
    P6_0 -->|"Skipped entry"| D5_6_0
    D1_7_0 -->|"Addresses and e-mail settings"| P7_0
    D3_7_0 -->|"Job titles"| P7_0
    D4_7_0 -->|"Due and overdue instances"| P7_0
    D7_7_0 -->|"Earlier reminders"| P7_0
    P7_0 -->|"Reminder record"| D7_7_0
    P7_0 -->|"Reminder, invitation and digest e-mails"| E_7_0
    E_7_0 -->|"Delivery status"| P7_0
    M_8_0 -->|"Job description text<br/>Confirmed or edited draft"| P8_0
    P8_0 -->|"Editable AI draft<br/>Weekly summary"| M_8_0
    P8_0 -->|"Job text and weekly metrics"| L_8_0
    L_8_0 -->|"Job draft, suggestions and summary text"| P8_0
    D1_8_0 -->|"First names"| P8_0
    D2_8_0 -->|"AI and digest settings, member list"| P8_0
    D4_8_0 -->|"Assigned instances"| P8_0
    D5_8_0 -->|"Completion and skip entries"| P8_0
    D6_8_0 -->|"Accepted swaps"| P8_0
    P8_0 -->|"New weekly summary"| D8_8_0
    D8_8_0 -->|"Stored weekly summary"| P8_0
    P8_0 -->|"Digest to send"| P7_0
    classDef ext fill:#fdebd0,stroke:#7a4a05,color:#222
    classDef proc fill:#dff1ee,stroke:#0b6b62,color:#222
    classDef store fill:#dcebfa,stroke:#174a7c,color:#222
```

**Processes**

| Process | What it does | Related use cases |
|---|---|---|
| 1.0 Manage accounts | Registers users, logs them in and changes profiles and passwords. | UC-01–UC-03 |
| 2.0 Manage groups | Creates, changes and deletes groups and handles memberships and invitations. It tells 4.0 about membership changes and gives invitations to 7.0. | UC-04–UC-06, UC-25, UC-26 |
| 3.0 Manage jobs | Creates, edits, deletes and claims jobs. It gets suggestions and confirmed drafts from 8.0 and passes recurring jobs to 4.0. | UC-07–UC-09 |
| 4.0 Generate and rotate instances | Creates turns for the planning horizon, chooses turn holders and reassigns turns after membership changes and approved skips. | UC-10 |
| 5.0 Track jobs and statistics | Shows job lists, calendars, history and statistics and records completed jobs. | UC-11–UC-13, UC-24 |
| 6.0 Handle swap and skip requests | Records, shows, answers and expires requests and applies accepted swaps. Approved skips go to 4.0, which chooses the next member. | UC-14–UC-16 |
| 7.0 Send e-mails | Finds due and overdue jobs, sends reminders, invitations and digests, and retries failures. | UC-18, UC-20, UC-25 |
| 8.0 Assist with AI | Turns text into job drafts, suggests category and effort, and creates the weekly summary. | UC-19, UC-20 |

**Data stores**

| Data store | Entities from Section 5.1 | Written by | Read by |
|---|---|---|---|
| D1 Users | USER | 1.0 | 1.0, 2.0, 5.0, 6.0, 7.0, 8.0 |
| D2 Groups and memberships | GROUP, MEMBERSHIP, INVITATION | 2.0 | 2.0, 3.0, 4.0, 5.0, 6.0, 8.0 |
| D3 Jobs and rotations | JOB, CATEGORY, ROTATION_ENTRY | 3.0, 4.0 | 3.0, 4.0, 5.0, 7.0 |
| D4 Job instances | JOB_INSTANCE | 3.0, 4.0, 5.0, 6.0 | 3.0, 4.0, 5.0, 6.0, 7.0, 8.0 |
| D5 History | HISTORY_ENTRY | 5.0, 6.0 | 5.0, 6.0, 8.0 |
| D6 Requests | REQUEST | 6.0 | 5.0, 6.0, 8.0 |
| D7 Reminders | REMINDER | 7.0 | 7.0 |
| D8 Weekly summaries | WEEKLY_SUMMARY | 8.0 | 8.0 |

**How data moves.** A recurring job shows the main path. The member's job data enters 3.0, which stores the definition in D3 and notifies 4.0. Process 4.0 writes the assigned turns to D4. Process 5.0 shows them in lists and calendars, and 7.0 uses them for reminders. When the member completes a job, 5.0 updates D4 and adds an entry to D5, which 8.0 later uses for the weekly summary. Deleting a group in 2.0 also removes its rows from the other stores through the database's foreign keys; this is not drawn as a separate flow.

#### 5.3.3 Level 2

Level 2 is given for the three processes with the most internal logic: 4.0, 6.0 and 8.0. The other processes mainly store and show data and are described well enough by their use cases. Grey dashed boxes are other Level 1 processes.

**Process 4.0 — Generate and rotate instances**

```mermaid
flowchart LR
    3_0_4_1("3.0 Manage jobs"):::par
    P4_1("4.1<br/>Find missing periods"):::proc
    D3_4_1[("D3 Jobs and rotations")]:::store
    D4_4_1[("D4 Job instances")]:::store
    P4_2("4.2<br/>Select turn holder"):::proc
    2_0_4_3("2.0 Manage groups"):::par
    P4_3("4.3<br/>Rebalance turns"):::proc
    6_0_4_3("6.0 Handle swap and skip requests"):::par
    D4_4_3[("D4 Job instances")]:::store
    D3_4_3[("D3 Jobs and rotations")]:::store
    D2_4_2[("D2 Groups and memberships")]:::store
    D3_4_2[("D3 Jobs and rotations")]:::store
    D4_4_2[("D4 Job instances")]:::store
    P4_4("4.4<br/>Store instances"):::proc
    D4_4_4[("D4 Job instances")]:::store
    3_0_4_1 -->|"New or changed recurring job"| P4_1
    D3_4_1 -->|"Recurring jobs and rotation entries"| P4_1
    D4_4_1 -->|"Existing instances and turns"| P4_1
    P4_1 -->|"Periods to fill"| P4_2
    2_0_4_3 -->|"Membership change"| P4_3
    6_0_4_3 -->|"Approved skip"| P4_3
    D4_4_3 -->|"Existing instances and turns"| P4_3
    P4_3 -->|"Updated rotation entries"| D3_4_3
    P4_3 -->|"Turns to reassign"| P4_2
    D2_4_2 -->|"Current members"| P4_2
    D3_4_2 -->|"Recurring jobs and rotation entries"| P4_2
    D4_4_2 -->|"Existing instances and turns"| P4_2
    P4_2 -->|"Chosen turn holder or assignee"| P4_4
    P4_4 -->|"New and reassigned instances"| D4_4_4
    classDef ext fill:#fdebd0,stroke:#7a4a05,color:#222
    classDef proc fill:#dff1ee,stroke:#0b6b62,color:#222
    classDef store fill:#dcebfa,stroke:#174a7c,color:#222
    classDef par fill:#eeeeee,stroke:#777,stroke-dasharray:4 3,color:#222
```

- **4.1 Find missing periods** looks at recurring jobs and existing instances and lists the periods in the planning horizon that have no instance. It runs daily, at start-up and when 3.0 reports a new or changed job.
- **4.2 Select turn holder** applies the rotation rule (FR-17) to the current members, rotation entries and earlier turns.
- **4.3 Rebalance turns** reacts to a membership change or an approved skip. It updates the rotation entries when members change and lists the turns that need a new person.
- **4.4 Store instances** writes new and reassigned instances to D4. For a skip, only the assignee changes and the turn holder stays the same.

*Balance with Level 1:* the inputs *New or changed recurring job* (3.0), *Membership change* (2.0), *Approved skip* (6.0), *Current members* (D2), *Recurring jobs and rotation entries* (D3) and *Existing instances and turns* (D4) are used by 4.1–4.3. The outputs *Updated rotation entries* (D3) and *New and reassigned instances* (D4) come from 4.3 and 4.4.

**Process 6.0 — Handle swap and skip requests**

```mermaid
flowchart LR
    M_6_1["UT-02 Group member"]:::ext
    P6_1("6.1<br/>Record request"):::proc
    D2_6_1[("D2 Groups and memberships")]:::store
    D4_6_1[("D4 Job instances")]:::store
    D6_6_1[("D6 Requests")]:::store
    D1_6_2[("D1 Users")]:::store
    P6_2("6.2<br/>Show requests and share preview"):::proc
    D4_6_2[("D4 Job instances")]:::store
    D5_6_2[("D5 History")]:::store
    D6_6_2[("D6 Requests")]:::store
    M_6_2["UT-02 Group member"]:::ext
    O_6_2["UT-03 Group owner"]:::ext
    M_6_3["UT-02 Group member"]:::ext
    P6_3("6.3<br/>Process answer"):::proc
    O_6_3["UT-03 Group owner"]:::ext
    D2_6_3[("D2 Groups and memberships")]:::store
    D6_6_3[("D6 Requests")]:::store
    P6_4("6.4<br/>Apply accepted request"):::proc
    D4_6_4[("D4 Job instances")]:::store
    D5_6_4[("D5 History")]:::store
    4_0_6_4("4.0 Generate and rotate instances"):::par
    D4_6_5[("D4 Job instances")]:::store
    P6_5("6.5<br/>Expire old requests"):::proc
    D6_6_5[("D6 Requests")]:::store
    M_6_1 -->|"Swap or skip request"| P6_1
    D2_6_1 -->|"Members and roles"| P6_1
    D4_6_1 -->|"Instances involved"| P6_1
    D6_6_1 -->|"Stored requests"| P6_1
    P6_1 -->|"New request or status change"| D6_6_1
    D1_6_2 -->|"Member names"| P6_2
    D4_6_2 -->|"Instances involved"| P6_2
    D5_6_2 -->|"Completed effort"| P6_2
    D6_6_2 -->|"Stored requests"| P6_2
    P6_2 -->|"Request status and share preview"| M_6_2
    P6_2 -->|"Pending skip requests"| O_6_2
    M_6_3 -->|"Answer or cancellation"| P6_3
    O_6_3 -->|"Skip decision"| P6_3
    D2_6_3 -->|"Members and roles"| P6_3
    D6_6_3 -->|"Stored requests"| P6_3
    P6_3 -->|"New request or status change"| D6_6_3
    P6_3 -->|"Accepted request"| P6_4
    P6_4 -->|"Swapped assignees"| D4_6_4
    P6_4 -->|"Skipped entry"| D5_6_4
    P6_4 -->|"Approved skip"| 4_0_6_4
    D4_6_5 -->|"Instances involved"| P6_5
    D6_6_5 -->|"Stored requests"| P6_5
    P6_5 -->|"New request or status change"| D6_6_5
    classDef ext fill:#fdebd0,stroke:#7a4a05,color:#222
    classDef proc fill:#dff1ee,stroke:#0b6b62,color:#222
    classDef store fill:#dcebfa,stroke:#174a7c,color:#222
    classDef par fill:#eeeeee,stroke:#777,stroke-dasharray:4 3,color:#222
```

- **6.1 Record request** checks that the requester is the assignee, that the instance is not done and that no other request is pending for it, and stores the request.
- **6.2 Show requests and share preview** lists requests with member names and calculates how the user's effort share would change.
- **6.3 Process answer** handles accept, decline and cancel from members and the owner's decision about skips. It stores the new status; for a request to everyone only the first acceptance counts.
- **6.4 Apply accepted request** exchanges the assignees of a swap in D4. For a skip it adds a *skipped* entry to D5 and asks 4.0 to choose the next member.
- **6.5 Expire old requests** closes pending requests whose instance is done or whose period has ended (FR-28).

*Balance with Level 1:* member and owner inputs enter 6.1 and 6.3, and the outputs to them leave 6.2. D1 and D5 (read) are used by 6.2, D2 by 6.1 and 6.3, D4 (read) by 6.1, 6.2 and 6.5, and D6 (read) by 6.1, 6.2, 6.3 and 6.5. D6 is written by 6.1, 6.3 and 6.5; D4, D5 and the flow to 4.0 come from 6.4.

**Process 8.0 — Assist with AI**

```mermaid
flowchart LR
    M_8_1["UT-02 Group member"]:::ext
    P8_1("8.1<br/>Prepare job prompt"):::proc
    3_0_8_1("3.0 Manage jobs"):::par
    D1_8_1[("D1 Users")]:::store
    D2_8_1[("D2 Groups and memberships")]:::store
    P8_2("8.2<br/>Call LLM and validate output"):::proc
    L_8_2["UT-06 LLM provider"]:::ext
    P8_3("8.3<br/>Present suggestion and draft"):::proc
    M_8_3["UT-02 Group member"]:::ext
    3_0_8_3("3.0 Manage jobs"):::par
    D1_8_4[("D1 Users")]:::store
    P8_4("8.4<br/>Compute fairness metrics"):::proc
    D2_8_4[("D2 Groups and memberships")]:::store
    D4_8_4[("D4 Job instances")]:::store
    D5_8_4[("D5 History")]:::store
    D6_8_4[("D6 Requests")]:::store
    P8_5("8.5<br/>Store and publish summary"):::proc
    D2_8_5[("D2 Groups and memberships")]:::store
    D8_8_5[("D8 Weekly summaries")]:::store
    M_8_5["UT-02 Group member"]:::ext
    7_0_8_5("7.0 Send e-mails"):::par
    M_8_1 -->|"Job description text"| P8_1
    3_0_8_1 -->|"Title and description"| P8_1
    D1_8_1 -->|"First names"| P8_1
    D2_8_1 -->|"AI and digest settings, member list"| P8_1
    P8_1 -->|"Job prompt"| P8_2
    P8_2 -->|"Job text and weekly metrics"| L_8_2
    L_8_2 -->|"Job draft, suggestions and summary text"| P8_2
    P8_2 -->|"Valid draft or failure notice"| P8_3
    P8_3 -->|"Editable AI draft"| M_8_3
    M_8_3 -->|"Confirmed or edited draft"| P8_3
    P8_3 -->|"Category and effort suggestion<br/>Confirmed job draft"| 3_0_8_3
    D1_8_4 -->|"First names"| P8_4
    D2_8_4 -->|"AI and digest settings, member list"| P8_4
    D4_8_4 -->|"Assigned instances"| P8_4
    D5_8_4 -->|"Completion and skip entries"| P8_4
    D6_8_4 -->|"Accepted swaps"| P8_4
    P8_4 -->|"Metrics prompt"| P8_2
    P8_4 -->|"Weekly metrics"| P8_5
    P8_2 -->|"Valid summary or failure notice"| P8_5
    D2_8_5 -->|"AI and digest settings, member list"| P8_5
    D8_8_5 -->|"Stored weekly summary"| P8_5
    P8_5 -->|"New weekly summary"| D8_8_5
    P8_5 -->|"Weekly summary"| M_8_5
    P8_5 -->|"Digest to send"| 7_0_8_5
    classDef ext fill:#fdebd0,stroke:#7a4a05,color:#222
    classDef proc fill:#dff1ee,stroke:#0b6b62,color:#222
    classDef store fill:#dcebfa,stroke:#174a7c,color:#222
    classDef par fill:#eeeeee,stroke:#777,stroke-dasharray:4 3,color:#222
```

- **8.1 Prepare job prompt** combines the user's text, or the title and description from the job form, with the members' first names. If AI is off for the group, it sends nothing (FR-43).
- **8.2 Call LLM and validate output** is the only process that contacts the LLM provider. It applies the timeout, the rate limit and the schema check and returns a valid result or a failure notice.
- **8.3 Present suggestion and draft** shows the editable draft, passes the confirmed draft to 3.0 and returns category and effort suggestions to the job form. After a failure the manual form is used.
- **8.4 Compute fairness metrics** calculates each member's weekly numbers in code. If AI is off for the group, the metrics go only to 8.5.
- **8.5 Store and publish summary** stores the metrics and, if available, the AI text in D8, shows the summary to members and gives the digest to 7.0 if the owner has turned it on.

*Balance with Level 1:* the member's text and confirmed draft enter 8.1 and 8.3, and the flow from 3.0 enters 8.1. Both LLM flows belong to 8.2. D1 is read by 8.1 and 8.4; D2 by 8.1, 8.4 and 8.5; D4, D5 and D6 by 8.4; D8 is read and written by 8.5. The outputs to 3.0 and the draft leave 8.3; the weekly summary and the digest leave 8.5.
