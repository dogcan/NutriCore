import { invoke } from '@tauri-apps/api/core'

export async function request<T>(action: string, data: object = {}): Promise<T> {
  const result = await invoke<T & { error?: string }>('calculate', { payload: { action, ...data } })
  if (result.error) throw new Error(result.error)
  return result
}

export function message(error: unknown) {
  if (error instanceof Error) return error.message
  return typeof error === 'string' ? error : 'NutriCore masaüstü bağlantısı kurulamadı.'
}

export type Form = {
  name: string, id?: string, day?: string,
  patient: { age: string, gender: string, height_cm: string, weight_kg: string }
}

export type Summary = { bmi: string, category: string, low: string, high: string, within: boolean }

export const example: Form = {
  name: 'Örnek 01', patient: { age: '45', gender: 'male', height_cm: '175', weight_kg: '95' }
}
