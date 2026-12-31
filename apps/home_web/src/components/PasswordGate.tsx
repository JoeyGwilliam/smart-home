import { Lock } from 'lucide-react'
import { useState, type ReactNode } from 'react'

import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { usePasswordLock } from '@/passwordLock/usePasswordLock'

/** Shows `children` only once the right password is typed. Too many wrong tries lock it for an hour. `pageName` is shown in the heading. */
export function PasswordGate({ pageName, children }: { pageName: string; children: ReactNode }) {
  const { isUnlocked, lockedUntil, tryPassword } = usePasswordLock()
  const [password, setPassword] = useState('')
  const [wasWrong, setWasWrong] = useState(false)

  if (isUnlocked) return <>{children}</>

  return (
    <main className="mx-auto grid w-full max-w-sm gap-6 px-4 pb-10 sm:pb-14">
      <div className="grid place-items-center gap-3 rounded-3xl border border-dashed border-primary/50 bg-field/50 px-6 py-10 text-center">
        <span className="grid size-16 place-items-center rounded-full bg-primary/60 text-primary-foreground">
          <Lock className="size-8" />
        </span>
        <h1 className="font-heading text-2xl font-semibold">{pageName} is locked</h1>
        {lockedUntil ? (
          <p role="alert" className="text-muted-foreground">
            Too many wrong tries. Try again at {lockedUntil.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}.
          </p>
        ) : (
          <form
            className="grid w-full gap-3"
            onSubmit={(event) => {
              event.preventDefault()
              setWasWrong(!tryPassword(password))
              setPassword('')
            }}
          >
            <Input
              type="password"
              inputMode="numeric"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              placeholder="Password"
              aria-label="Password"
              autoFocus
              className="h-11 rounded-full px-4 text-center"
            />
            {wasWrong && (
              <p role="alert" className="text-destructive">
                That isn't the password.
              </p>
            )}
            <Button type="submit" disabled={password === ''} className="h-11 rounded-full text-base font-bold">
              Unlock
            </Button>
          </form>
        )}
      </div>
    </main>
  )
}
