import { useState } from 'react'

import { EXAMPLE_PERSON, type Person } from '@/giftGiving/person'

const STORAGE_KEY = 'gift-giving-people'

/**
 * Provides the friends and family members to buy gifts for, and ways to change them. They are remembered by this
 * device's browser, so they survive a reload but aren't shared with other screens.
 *
 * @returns The people in alphabetical order of name, ignoring capitals, and functions to add, save and delete them.
 */
export function usePeople() {
  const [people, setPeople] = useState<Person[]>(readStoredPeople)

  const changePeople = (change: (people: Person[]) => Person[]) => {
    const changedPeople = change(people)
    setPeople(changedPeople)
    rememberPeople(changedPeople)
  }

  return {
    people: [...people].sort((first, second) => first.name.localeCompare(second.name, undefined, { sensitivity: 'base' })),
    /** Adds a person who likes and dislikes nothing yet, and returns them. */
    addPerson(name: string): Person {
      const newPerson: Person = { id: crypto.randomUUID(), name: name.trim(), likes: [], dislikes: [] }
      changePeople((current) => [...current, newPerson])
      return newPerson
    },
    /** Replaces the person who has the same id as `changedPerson`. */
    savePerson(changedPerson: Person) {
      changePeople((current) => current.map((person) => (person.id === changedPerson.id ? changedPerson : person)))
    },
    deletePerson(personId: string) {
      changePeople((current) => current.filter((person) => person.id !== personId))
    },
  }
}

function readStoredPeople(): Person[] {
  try {
    const storedPeople = localStorage.getItem(STORAGE_KEY)
    return storedPeople === null ? [EXAMPLE_PERSON] : JSON.parse(storedPeople)
  } catch {
    // Unreadable or blocked storage means nothing useful was remembered, so start with the example.
    return [EXAMPLE_PERSON]
  }
}

function rememberPeople(people: Person[]): void {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(people))
  } catch (error) {
    // Storage can be full or blocked. The change still applies until the page reloads, which is the best available.
    console.warn('Could not remember the people.', error)
  }
}
