import { useEffect, useEffectEvent, useState } from 'react'
import { isTauri } from '@tauri-apps/api/core'
import { getCurrentWindow } from '@tauri-apps/api/window'
import { hasPendingWrites } from './api'

export function useCloseGuard(dirty:boolean) {
  const [status,setStatus] = useState<'waiting'|'ready'|'failed'>(isTauri() ? 'waiting' : 'ready')
  // Keep one native listener for the lifetime of the window. It must see the
  // latest edits without an unsubscribe/resubscribe gap between keystrokes.
  const unsaved = useEffectEvent(() => dirty)

  useEffect(() => {
    let active = true
    let closing = false
    function warn(event:BeforeUnloadEvent) {
      if (!closing && (unsaved() || hasPendingWrites())) {
        event.preventDefault()
        event.returnValue = true
      }
    }
    window.addEventListener('beforeunload', warn)
    const subscription = isTauri() && getCurrentWindow().onCloseRequested(async event => {
      // Tauri otherwise destroys the window when this handler returns.
      event.preventDefault()
      if (!active || closing) return
      if (hasPendingWrites()) {
        window.alert('Kayıt sürüyor. İşlem tamamlanınca yeniden kapatmayı dene.')
        return
      }
      if (unsaved() && !window.confirm('Kaydedilmemiş değişiklikler silinecek. Korumalı taslaklar saklanır. Kaydetmeden çıkılsın mı?')) return
      closing = true
      try {
        await getCurrentWindow().destroy()
      } catch {
        closing = false
        window.alert('Pencere kapatılamadı. Düzenlemelerin açık kaldı.')
      }
    }).then(unlisten => {
      if (active) setStatus('ready')
      return unlisten
    }).catch(() => {
      if (active) setStatus('failed')
    })
    return () => {
      active = false
      window.removeEventListener('beforeunload', warn)
      if (subscription) void subscription.then(unlisten => unlisten?.())
    }
  }, [])
  return status
}
