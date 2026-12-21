export const cx = (...c: (string | false | null | undefined)[]) => c.filter(Boolean).join(' ')

export type Tone = 'gray' | 'red' | 'green' | 'blue' | 'purple' | 'amber'

const GROUP_TONES: Tone[] = ['blue', 'amber', 'purple', 'green', 'red']

/** A stable colour per group, used for badges and the calendar. */
export const groupTone = (groupId: number): Tone => GROUP_TONES[groupId % GROUP_TONES.length]
