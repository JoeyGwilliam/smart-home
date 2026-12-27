/** Something a person likes, and what could be given to them because of it. */
export interface Like {
  /** What they like, such as "Crocheting". Always contains non-whitespace text. */
  name: string
  /** Gift ideas for this interest, such as "Crochet hook case". Empty if there are none yet. */
  ideas: string[]
}

/** The day and month of a birthday. The year is not kept. */
export interface Birthday {
  /** 1 to 31. */
  day: number
  /** 1 to 12, where 1 is January. */
  month: number
}

export const MONTH_NAMES = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']

/** Writes a birthday the way people say it, such as "11th November". */
export function describeBirthday({ day, month }: Birthday): string {
  const isTeen = day >= 11 && day <= 13
  const suffix = isTeen ? 'th' : ({ 1: 'st', 2: 'nd', 3: 'rd' } as Record<number, string>)[day % 10] ?? 'th'
  return `${day}${suffix} ${MONTH_NAMES[month - 1]}`
}

/** A friend or family member, and what to remember when buying them a gift. */
export interface Person {
  /** Unique identifier that stays the same when the person is edited. */
  id: string
  /** Their full name, such as "Anna Bonomi". Always contains non-whitespace text. */
  name: string
  /** The day and month of their birthday, where month 1 is January. Absent until it is known. */
  birthday?: Birthday
  likes: Like[]
  /** Things that they don't like, such as "Chocolate". They have no gift ideas. */
  dislikes: string[]
}

/** The person that the page starts with, so that a first visit shows how it works. */
export const EXAMPLE_PERSON: Person = {
  id: 'example-anna-bonomi',
  name: 'Anna Bonomi',
  likes: [
    { name: 'Jewellery making', ideas: ['Beads', 'Ring making kit'] },
    { name: 'Crocheting', ideas: ['Crocheting patterns', 'Crochet hook case'] },
    { name: 'Fashion', ideas: [] },
  ],
  dislikes: ['Chocolate', 'Reading'],
}
