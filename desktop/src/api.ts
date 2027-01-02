import { createContext, useContext } from 'react'
import { invoke } from '@tauri-apps/api/core'

const writeActions = new Set(['save', 'update', 'plan_save', 'plan_restore', 'menu_week_save', 'lab_save', 'followup_save',
  'backup_export', 'backup_restore', 'backup_policy', 'backup_extract', 'backup_prepare_v3',
  'case_draft_save', 'case_draft_delete'])
let writes = 0
export const hasPendingWrites = () => writes > 0

// Session-only diagnostics. Do not retain payloads, exception text, file names or identities.
const events: {time:string, code:string}[] = []
function record(code:'REQUEST'|'MEMORY'|'INTERNAL'|'CONNECTION'|'DAILY') {
  events.unshift({time:new Date().toLocaleTimeString('tr-TR'),code})
  if (events.length > 20) events.pop()
}
export function diagnostics() { return events.slice() }

export async function request<T>(action: string, data: object = {}): Promise<T> {
  const writing = writeActions.has(action)
  if (writing) writes++
  try {
    const result = await invoke<T & { error?: string, code?:string, backupWarning?: string }>('calculate', { payload: { ...data, action } })
      .catch(() => {
        record('CONNECTION')
        throw new Error('Yerel işlem tamamlanamadı. Uygulama ortamını kontrol et.')
      })
    if (result.error) {
      if (result.code==='REQUEST' || result.code==='MEMORY' || result.code==='INTERNAL') record(result.code)
      throw Object.assign(new Error(result.error),{code:result.code})
    }
    if (result.backupWarning) {
      record('DAILY')
      window.dispatchEvent(new CustomEvent('backup-warning', {detail:result.backupWarning}))
    }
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
  hasDraft?: boolean, visitDraft?: boolean, labDraft?: boolean,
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
