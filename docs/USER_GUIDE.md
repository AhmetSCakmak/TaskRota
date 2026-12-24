# TaskRota user guide

TaskRota shares recurring and one-time jobs fairly among the members of a group: a flat, a
club or a project team. The same guide, with the same screenshots, is in the app under **Help**.

## 1. Getting started

![Log in](../frontend/public/guide/login.png)

- Register with your name, e-mail address and a password of at least 8 characters.
- Create a group with the **+** next to *My groups*, or join one with an invite code or link.

## 2. My jobs

![My jobs](../frontend/public/guide/my-jobs.png)

- Your turns from all groups: **Overdue**, **Today** and **Later this week**.
- Tick a job when it is done. It moves to **Done today** at the bottom, where you can undo it until
  midnight.
- Filter by group or by type (recurring / one-time).
- The side panels show a swap request waiting for you, the weekly summary and open jobs.

## 3. Adding jobs

![New job](../frontend/public/guide/new-job.png)

- **One-time job:** a due date, assigned to someone or left open for anyone to claim.
- **Recurring job:** daily, weekly or monthly; rotates among the ticked members.
- **AI quick-add:** describe a job in your own words and press *Draft job*. The draft is labelled
  *AI draft*; check it and press *Save job*. Nothing is saved before that. If the AI cannot help,
  the normal form opens with your text.
- **Suggest jobs:** on the group page, under *Jobs*, the AI suggests new jobs that go with the ones
  the group already has. Press *Add* to open an idea in the form, or *Dismiss* to hide it.
- **Effort** 1–5 decides each member's effort share.

## 4. The group page

![Group page](../frontend/public/guide/group-page.png)

- Calendar of all turns (month or week): yours in blue, others grey, overdue red, open jobs
  dashed, done jobs struck through.
- Open jobs with **Claim**, the job list with **Edit**, members with their effort share, and
  the invite code, link and e-mail invitations.
- **Fair rotation:** the next turn goes to the member whose last turn of that job was longest
  ago. Swaps and skips do not change whose turn comes next.

## 5. Group settings (owner only)

![Group settings](../frontend/public/guide/group-settings.png)

Rename the group, turn AI suggestions and the weekly summary e-mail on or off, make a new invite
code, transfer ownership or delete the group. With AI off, nothing of the group is sent to the
AI provider.

## 6. Swaps and skips

![Swap requests](../frontend/public/guide/swap-requests.png)

- **Swap:** ask one member (optionally naming a job you take in return) or everyone.
- **Skip:** the owner approves; the next member in the rotation takes the turn. The owner's own
  skips are approved at once.
- You see how your effort share would change before accepting. Requests expire when the job
  is done or its period ends.

## 7. My calendar

![My calendar](../frontend/public/guide/my-calendar.png)

Your turns across all groups, one colour per group; hide groups or show other members' turns.

## 8. History & stats

![History and stats](../frontend/public/guide/history-stats.png)

Jobs done against jobs due, on-time rate, swaps and skips, effort share against the fair share,
and every completed or skipped turn with its label.

## 9. Profile and e-mails

![Profile](../frontend/public/guide/profile.png)

- Change your details; turn reminder e-mails or the weekly summary off.
- **Change password** and **Delete account** each need a 6-digit code sent to your e-mail
  (valid 15 minutes). A password change logs you out on your other devices.
- **Forgot password?** on the log-in page e-mails you a code to set a new password.
- Deleting your account removes your personal data; your past turns stay in the history as
  "Former member". An owner of a group with other members must transfer ownership first.

---

*To refresh the screenshots after UI changes:*
`cd frontend && GUIDE=1 PYTHON=.venv/bin/python npx playwright test user-guide --project=desktop`
