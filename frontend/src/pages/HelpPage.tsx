import { Card, PageHeader } from '../components/ui'

// FR-50: the user guide, reachable from "Help" in the navigation. Screenshots come from
// e2e/user-guide.spec.ts (GUIDE=1) and live in public/guide/.
const sections: { id: string; title: string; image?: string; body: string[] }[] = [
  {
    id: 'start',
    title: 'Getting started',
    image: 'login',
    body: [
      'Register with your name, e-mail address and a password of at least 8 characters, then log in.',
      'Create a group for the people you share jobs with (the + next to “My groups”), or join one with an invite code or an invitation link.',
    ],
  },
  {
    id: 'my-jobs',
    title: 'My jobs',
    image: 'my-jobs',
    body: [
      'Your turns from all groups, sorted into Overdue, Today and Later this week. The tiles count what is due and what you have done this month.',
      'Tick a job when you have done it. It moves to “Done today” at the bottom, where you can undo it until midnight. Overdue jobs are marked red with how late they are.',
      'Use the filters to show one group, or only recurring or one-time jobs.',
    ],
  },
  {
    id: 'new-job',
    title: 'Adding jobs',
    image: 'new-job',
    body: [
      'Press “New job”. A one-time job has a due date and can be assigned to someone or left open; anyone can then claim it on the group page.',
      'A recurring job repeats daily, weekly or monthly and rotates among the members you tick. When everyone is ticked, new members join the rotation automatically.',
      'AI quick-add: describe the job in your own words and press “Draft job”. Check the AI draft and press “Save job”; nothing is saved before that. If the AI cannot help, the normal form opens with your text.',
      'Suggest jobs: on the group page, under “Jobs”, the AI suggests new jobs that go with the ones the group already has. Press “Add” to open an idea in the form, or “Dismiss” to hide it.',
      'Effort goes from 1 (a few minutes) to 5 (hours of work). It decides each member’s effort share.',
    ],
  },
  {
    id: 'group',
    title: 'The group page',
    image: 'group-page',
    body: [
      'The calendar shows every turn of the group: yours in blue, others in grey, overdue in red, open jobs with a dashed border and done jobs struck through. Switch between month and week.',
      'Below are the open jobs (press “Claim” to take one), all jobs (the creator and the owner can edit them), the members with their effort share this month, and the invite code and link.',
      'The fair rotation gives the next turn to the member whose last turn of that job was longest ago.',
    ],
  },
  {
    id: 'settings',
    title: 'Group settings (owner only)',
    image: 'group-settings',
    body: [
      'Rename the group, turn AI suggestions or the weekly summary e-mail on or off, make a new invite code, pass ownership to another member, or delete the group.',
      'When AI suggestions are off, nothing from the group is sent to the AI provider.',
    ],
  },
  {
    id: 'swaps',
    title: 'Swaps and skips',
    image: 'swap-requests',
    body: [
      'Press “Swap” next to one of your jobs, or choose a job under “New request”. Ask one member, optionally naming one of their jobs you take in return, or ask everyone: the first to accept takes it.',
      'A skip asks the owner to give your turn to the next member in the rotation. The owner’s own skips are approved at once.',
      'Before accepting, you see how your effort share for the month would change. Requests expire when the job is done or its period ends.',
    ],
  },
  {
    id: 'calendar',
    title: 'My calendar',
    image: 'my-calendar',
    body: ['Your turns across all groups, one colour per group. Hide groups with the check boxes, or also show other members’ turns.'],
  },
  {
    id: 'history',
    title: 'History & stats',
    image: 'history-stats',
    body: [
      'Choose a group and a period (7, 30 or 90 days, or your own dates). The tiles show jobs done, the on-time rate, swaps and skips and your effort share against the fair share.',
      'The history lists every completed or skipped turn with labels such as “on time”, “2 days late” or “swapped from Mert”.',
    ],
  },
  {
    id: 'profile',
    title: 'Profile and e-mails',
    image: 'profile',
    body: [
      'Change your name and e-mail address. You get a reminder e-mail before a job is due and one when it is overdue; turn reminders or the weekly summary off here.',
      'Changing your password or deleting your account needs a 6-digit code that we e-mail to you. The code is valid for 15 minutes. After a password change you are logged out on your other devices.',
      'Forgot your password? Use “Forgot password?” on the log-in page to get a code by e-mail and set a new one.',
      'Deleting your account removes your personal data. Your past turns stay in each group’s history as “Former member”. If you own a group with other members, make someone else the owner first.',
    ],
  },
]

export default function HelpPage() {
  return (
    <>
      <PageHeader title="Help" subtitle="How TaskRota works" />
      <nav aria-label="Help topics" className="mb-6 flex flex-wrap gap-2">
        {sections.map((s) => (
          <a key={s.id} href={`#${s.id}`} className="rounded-full border border-line bg-white px-3 py-1 hover:bg-gray-50">
            {s.title}
          </a>
        ))}
      </nav>
      <div className="flex flex-col gap-6">
        {sections.map((s) => (
          <Card key={s.id} title={<span id={s.id}>{s.title}</span>}>
            <div className="grid gap-4 lg:grid-cols-[1fr_1.4fr]">
              <div className="flex flex-col gap-2">{s.body.map((p) => <p key={p}>{p}</p>)}</div>
              {s.image && (
                <img src={`/guide/${s.image}.png`} alt={`Screenshot: ${s.title}`} loading="lazy" className="rounded-lg border border-line" />
              )}
            </div>
          </Card>
        ))}
      </div>
    </>
  )
}
