/** Something a person likes, and what could be given to them because of it. */
export interface Like {
  /** What they like, such as "Crocheting". Always contains non-whitespace text. */
  name: string
  /** Gift ideas for this interest, such as "Crochet hook case". Empty if there are none yet. */
  ideas: string[]
}

/** A friend or family member, and what to remember when buying them a gift. */
export interface Person {
  /** Unique identifier that stays the same when the person is edited. */
  id: string
  /** Their full name, such as "Anna Bonomi". Always contains non-whitespace text. */
  name: string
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
