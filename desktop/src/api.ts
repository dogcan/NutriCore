import { createContext, useContext } from 'react'
import { invoke } from '@tauri-apps/api/core'

const writeActions = new Set(['save', 'update', 'plan_save', 'plan_restore', 'lab_save', 'followup_save'])
let writes = 0
export const hasPendingWrites = () => writes > 0

export async function request<T>(action: string, data: object = {}): Promise<T> {
  const writing = writeActions.has(action)
  if (writing) writes++
  try {
    const result = await invoke<T & { error?: string }>('calculate', { payload: { action, ...data } })
    if (result.error) throw new Error(result.error)
    return result
  } finally {
    if (writing) writes--
  }
}

export function message(error: unknown) {
  if (error instanceof Error) return error.message
  return typeof error === 'string' ? error : 'NutriCore masaüstü bağlantısı kurulamadı.'
}

export type Form = {
  name: string, workspace?: boolean, id?: string, revision?: string | null, day?: string,
  patient: { age: string, gender: string, height_cm: string, weight_kg: string }
}

export type Owner = {client:string, case:string, name:string, blocked:boolean}
export const OwnerContext = createContext<Owner | undefined>(undefined)
export const useOwner = () => useContext(OwnerContext)

export type Summary = { bmi: string, category: string, low: string, high: string, within: boolean }

export const example: Form = {
  name: 'Örnek 01', patient: { age: '45', gender: 'male', height_cm: '175', weight_kg: '95' }
}
