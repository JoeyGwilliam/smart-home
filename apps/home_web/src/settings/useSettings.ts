import { useSyncExternalStore } from 'react'

import type { SceneWeather, TimeOfDay } from '@/scene/scene'
import type { ShopperEffort, ShopperModel } from '@/shopper/shopper'
import type { ClaudeEffort, ClaudeModel } from '@/claude/claudeSettings'

/**
 * Choices about how this screen looks and behaves. They belong to the device showing the page, not to the home.
 */
export interface Settings {
  /** The time of day that the backdrop shows. "live" follows the real sunrise and sunset. */
  sceneTime: TimeOfDay | 'live'
  /** The weather that the backdrop shows. "live" follows the forecast. */
  sceneWeather: SceneWeather | 'live'
  /**
   * The id of a scene for the backdrop to show instead of the one for the time of day and weather, or null to follow
   * those. It can be one of the site's own scenes, such as "night-drizzle", or one of one's own. A scene that has since
   * been deleted counts as null.
   */
  chosenSceneId: string | null
  /** The model that works on the messages this device sends from the site editor. */
  claudeModel: ClaudeModel
  /** How hard Claude thinks about the messages this device sends from the site editor. */
  claudeEffort: ClaudeEffort
  /** The model that shops for the Morrisons orders this device generates from the shopping list. */
  shopperModel: ShopperModel
  /** How hard Claude thinks while it shops for the Morrisons orders this device generates. */
  shopperEffort: ShopperEffort
  /**
   * How the household likes to shop, as this device remembered it from before preferences were kept on the server for
   * every screen. It is copied there once and then emptied, and is never written otherwise.
   */
  shopperPreferences: string
  /** How many of the household's latest Morrisons orders Claude learns from for the orders this device generates. */
  shopperPastOrderCount: number
  /** Whether the Morrisons orders this device generates keep what the trolley already holds, instead of emptying it. */
  shopperStartsFromCurrentTrolley: boolean
  /**
   * The earliest delivery time that the Morrisons orders this device generates book a slot for, as a local date and time
   * such as "2026-11-20T10:00". Empty for no slot to be booked.
   */
  shopperDeliveryFrom: string
  /** The latest time that the delivery may end, in the same form. Empty for no slot to be booked. */
  shopperDeliveryUntil: string
}

const DEFAULT_SETTINGS: Settings = {
  sceneTime: 'live',
  sceneWeather: 'live',
  chosenSceneId: null,
  claudeModel: 'default',
  claudeEffort: 'default',
  shopperModel: 'sonnet',
  shopperEffort: 'medium',
  shopperPreferences: '',
  shopperPastOrderCount: 5,
  shopperStartsFromCurrentTrolley: false,
  shopperDeliveryFrom: '',
  shopperDeliveryUntil: '',
}

const STORAGE_KEY = 'kiosk-viewer-settings'

const listeners = new Set<() => void>()
let currentSettings = readStoredSettings()

/**
 * Provides this device's settings, and a way to change them that every component using this hook sees at once.
 * Changes are remembered by the browser, so they survive a reload.
 *
 * @returns The current settings, and a function that changes some of them.
 */
export function useSettings(): [Settings, (changes: Partial<Settings>) => void] {
  const settings = useSyncExternalStore(subscribe, () => currentSettings)
  return [settings, changeSettings]
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

function changeSettings(changes: Partial<Settings>): void {
  currentSettings = { ...currentSettings, ...changes }
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(currentSettings))
  } catch (error) {
    // Storage can be full or blocked. The change still applies until the page reloads, which is the best available.
    console.warn('Could not remember the settings.', error)
  }
  listeners.forEach((listener) => listener())
}

function readStoredSettings(): Settings {
  try {
    // Stored settings are merged over the defaults, so that a setting added later starts at its default.
    const storedSettings: Partial<Settings> = JSON.parse(localStorage.getItem(STORAGE_KEY) ?? '{}')
    return { ...DEFAULT_SETTINGS, ...storedSettings }
  } catch {
    // Unreadable or blocked storage means nothing useful was remembered, so the defaults are the right answer.
    return DEFAULT_SETTINGS
  }
}
