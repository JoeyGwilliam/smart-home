import { useState } from 'react'

const STORAGE_KEY = 'gift-giving-password-attempts'
const PASSWORD = '2307'
const MAX_WRONG_ATTEMPTS = 5
const LOCK_DURATION_MS = 60 * 60 * 1000

interface AttemptRecord {
  wrongAttempts: number
  /** When the lock ends, as milliseconds since 1970. Null while not locked. */
  lockedUntil: number | null
}

/**
 * Guards a page behind a password. After five wrong attempts it refuses every try for an hour. The count and the lock
 * are remembered by this device's browser, so reloading the page doesn't clear them.
 *
 * @returns Whether the page is unlocked, when any lock ends, and a function to try a password.
 */
export function usePasswordLock() {
  const [isUnlocked, setIsUnlocked] = useState(false)
  const [record, setRecord] = useState<AttemptRecord>(readRecord)

  const changeRecord = (changedRecord: AttemptRecord) => {
    setRecord(changedRecord)
    rememberRecord(changedRecord)
  }

  return {
    isUnlocked,
    /** When the current lock ends, or null if the page isn't locked out. */
    lockedUntil: record.lockedUntil !== null && record.lockedUntil > Date.now() ? new Date(record.lockedUntil) : null,
    /** Tries a password. Returns true, and unlocks the page, if it is right and no lock is in force. */
    tryPassword(attempt: string): boolean {
      if (record.lockedUntil !== null && record.lockedUntil > Date.now()) return false

      if (attempt === PASSWORD) {
        changeRecord({ wrongAttempts: 0, lockedUntil: null })
        setIsUnlocked(true)
        return true
      }

      // An ended lock starts counting again from zero.
      const wrongAttempts = (record.lockedUntil === null ? record.wrongAttempts : 0) + 1
      changeRecord(
        wrongAttempts >= MAX_WRONG_ATTEMPTS
          ? { wrongAttempts: 0, lockedUntil: Date.now() + LOCK_DURATION_MS }
          : { wrongAttempts, lockedUntil: null },
      )
      return false
    },
  }
}

function readRecord(): AttemptRecord {
  try {
    const storedRecord = localStorage.getItem(STORAGE_KEY)
    if (storedRecord !== null) return JSON.parse(storedRecord)
  } catch {
    // Unreadable or blocked storage means nothing was remembered, so start with a clean record.
  }
  return { wrongAttempts: 0, lockedUntil: null }
}

function rememberRecord(record: AttemptRecord): void {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(record))
  } catch (error) {
    console.warn('Could not remember the password attempts.', error)
  }
}
