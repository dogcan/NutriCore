import { useEffect, useRef, useState } from 'react'
import { invoke } from '@tauri-apps/api/core'
import { Archive, CalendarDays, FileCheck2, FolderOpen, KeyRound } from 'lucide-react'
import { diagnostics, message, request } from './api'

type Props = { busy:boolean, onBusy:(busy:boolean)=>void, unsaved:boolean }
type Policy = {enabled:boolean, keep:number, copies:{id:string,day:string,available:boolean}[]}
type Result = {counts:[number,number,number]}
type Preview = Result & {schema:number, fingerprint:string}
type Check = {schema:number, clients:number, revisions:number, stamp?:string}
type Mode = 'export' | 'open' | 'daily' | 'verify'

function totals({counts:[people, cases, rows]}:Result) {
  return `${people} danışan · ${cases} vaka sürümü · ${rows} çalışma kaydı`
}

export function Backups({busy,onBusy,unsaved}:Props) {
  const [mode,setMode] = useState<Mode>('export')
  const [policy,setPolicy] = useState<Policy>()
  const [source,setSource] = useState('')
  const [target,setTarget] = useState('')
  const [preview,setPreview] = useState<Preview>()
  const [legacy,setLegacy] = useState<Check>()
  const [backup,setBackup] = useState('')
  const [info,setInfo] = useState('')
  const [error,setError] = useState('')
  const password = useRef<HTMLInputElement>(null)
  const repeat = useRef<HTMLInputElement>(null)

  useEffect(() => {
    if (mode !== 'daily') return
    let active = true
    request<Policy>('backup_status').then(value => { if (active) setPolicy(value) })
      .catch(e => { if (active) setError(message(e)) })
    return () => { active = false }
  }, [mode])

  function clearPasswords() {
    if (password.current) password.current.value = ''
    if (repeat.current) repeat.current.value = ''
  }
  function switchMode(next:Mode) {
    clearPasswords()
    setMode(next); setSource(''); setTarget(''); setPreview(undefined)
    setLegacy(undefined); setBackup('')
    setInfo(''); setError(''); setPolicy(undefined)
  }
  async function perform(task:()=>Promise<void>) {
    if (busy) return
    onBusy(true); setError(''); setInfo('')
    try { await task() }
    catch (e) { setError(message(e)) }
    finally { clearPasswords(); onBusy(false) }
  }

  function file(label:string, kind:'open'|'export'|'restore'|'backup') {
    function change(value:string) {
      if (kind === 'open') { setSource(value); setPreview(undefined); setTarget(''); clearPasswords() }
      else if (kind==='backup') setBackup(value)
      else setTarget(value)
      if (mode!=='verify') setInfo('')
      setError('')
    }
    async function pick() {
      onBusy(true)
      try {
        const path = await invoke<string|null>('backup_path', {mode:kind==='backup'?'restore':kind})
        if (path) change(path)
      } catch { setError('Dosya seçici açılamadı. Tam yolu elle girebilirsin.') }
      finally { onBusy(false) }
    }
    return <div className="backup-file">
      <label>{label}<input value={kind==='open' ? source : kind==='backup' ? backup : target} autoComplete="off"
        onChange={e=>change(e.target.value)} placeholder="Tam dosya yolu"/></label>
      <button onClick={pick}><FolderOpen/>Seç</button>
    </div>
  }

  function portable() {
    const secret = password.current?.value || ''
    if (!secret.trim()) { setError('Yedek parolası gerekli.'); return }
    if (mode === 'export') {
      const confirmation = repeat.current?.value
      if (secret !== confirmation) { setError('Parola girişleri eşleşmiyor.'); return }
      if (!window.confirm('Kayıtlı tüm danışanlar ve geçmişleri parolalı dosyaya aktarılsın mı?')) return
      return perform(async () => {
        const result = await request<Result>('backup_export', {
          password:secret, repeat:confirmation, target, confirmed:true
        })
        setInfo('Yedek oluşturuldu ve doğrulandı. ' + totals(result))
      })
    }
    if (!preview) return perform(async () => {
      setPreview(await request<Preview>('backup_check', {source,password:secret}))
    })
    if (!window.confirm(totals(preview) + ' ayrı bir dosyaya yüklensin mi? Etkin dosya değişmez.')) return
    return perform(async () => {
      try {
        const result = await request<Result>('backup_restore', {source,target,password:secret,
          fingerprint:preview.fingerprint,confirmed:true})
        setInfo('Yeni dosya doğrulandı. Etkin dosya değişmedi. ' + totals(result))
      } finally { setPreview(undefined) }
    })
  }

  function toggle(enabled:boolean) {
    const question = enabled
      ? 'İlk günlük kayıttan sonra kopya oluşturulsun mu? Yedi kayıt gününden eski otomatik kopyalar silinir.'
      : 'Günlük kopyalama kapatılsın mı? Mevcut kopyalar korunur.'
    if (window.confirm(question)) perform(async () => {
      setPolicy(await request<Policy>('backup_policy', {enabled, confirmed:true}))
    })
  }

  return <div className="content backups">
    <h1>Yedekler</h1>
    <p className="muted">Deneysel · Yalnız kurgusal danışan kayıtları. Katalog ve kaydedilmemiş taslaklar dahil edilmez.</p>
    {unsaved && <p className="backup-note">Kaydedilmemiş değişikliklerin var. Yedeğe yalnızca son kaydedilen bilgiler girer.</p>}
    <div className="backup-nav">
      <button disabled={busy} aria-pressed={mode==='export'} onClick={()=>switchMode('export')}><Archive/>Parolalı yedek</button>
      <button disabled={busy} aria-pressed={mode==='open'} onClick={()=>switchMode('open')}><FileCheck2/>Doğrula ve geri yükle</button>
      <button disabled={busy} aria-pressed={mode==='daily'} onClick={()=>switchMode('daily')}><CalendarDays/>Günlük kopyalar</button>
      <button disabled={busy} aria-pressed={mode==='verify'} onClick={()=>switchMode('verify')}><FileCheck2/>Kayıt bütünlüğü</button>
    </div>
    <section>
      <fieldset disabled={busy} className="grid gap-4 min-w-0">
        {mode==='verify' ? <>
          <h3>Etkin danışan dosyasını denetle</h3>
          <p>Dosya yapısı, kayıt bağlantıları, tüm vaka sürümleri ve varsa plan ve ölçüm geçmişi kontrol edilir. Büyük dosyalarda işlem zaman alabilir.</p>
          <p className="muted">Denetim yalnızca kayıtlı verileri okur. Dosyayı değiştirmez veya yedek oluşturmaz.</p>
          <button className="primary" onClick={()=>perform(async ()=>{
            setLegacy(undefined); setBackup(''); setTarget('')
            const result = await request<Check>('backup_verify_active')
            if (result.stamp && [1,2].includes(result.schema)) setLegacy(result)
            setInfo(`Denetim başarılı · v${result.schema} · ${result.clients} danışan · ${result.revisions} vaka sürümü`)
          })}>Denetimi başlat</button>
          {legacy && <>
            <h3>v{legacy.schema} dosyasından v3 kopyası hazırla</h3>
            <p>Diğer NutriCore pencerelerini kapat. Veri klasörünün dışında iki yeni dosya seç. Yedek ve v3 kopyası bu Windows profiline bağlıdır. Etkin dosya değişmez.</p>
            {file('Özgün sürüm yedeği (.sqlite3)','backup')}
            {file('Yeni v3 dosyası (.sqlite3)','restore')}
            <button disabled={!backup.trim() || !target.trim() || backup.trim().toLowerCase()===target.trim().toLowerCase()}
              onClick={()=>{
                if (!window.confirm('Kayıtlı verilerden özgün sürüm yedeği ve ayrı bir v3 dosyası oluşturulsun mu? Açık taslaklar aktarılmaz.')) return
                perform(async ()=>{
                  setLegacy(undefined)
                  const result = await request<Check>('backup_prepare_v3',{...legacy,backup,target,confirmed:true})
                  setInfo(`Yedek ve v3 kopyası doğrulandı · ${result.clients} danışan · ${result.revisions} vaka sürümü. Etkin dosya değişmedi.`)
                })
              }}>Yedek ve v3 kopyası oluştur</button>
          </>}
          {error && !legacy && <div className="backup-row">
            <button onClick={()=>switchMode('open')}>Parolalı yedeği incele</button>
            <button onClick={()=>switchMode('daily')}>Günlük kopyaları incele</button>
          </div>}
        </> : mode==='daily' ? <>
          <h3>Bu Windows profiline bağlı kopyalar</h3>
          <p>Her gün ilk başarılı masaüstü kaydından sonra bir kopya alınır. Son 7 kayıt günü saklanır. Günün sonraki değişiklikleri bu kopyaya girmez. Profil kaybı için ayrıca parolalı yedek al.</p>
          {policy && <>
            <div className="backup-row">
              <strong>Otomatik kopyalama {policy.enabled ? 'açık' : 'kapalı'}</strong>
              <button onClick={()=>toggle(!policy.enabled)}>{policy.enabled ? 'Kapat' : 'Etkinleştir'}</button>
            </div>
            {policy.copies.length===0 ? <p className="muted">Henüz günlük kopya yok.</p> :
              file('Kopyanın çıkarılacağı yeni dosya (.sqlite3)', 'restore')}
            {policy.copies.map(copy=><div className="backup-row" key={copy.id}>
              <strong>{copy.day}</strong>
              <button disabled={!copy.available || !target.trim()} onClick={()=>{
                if (window.confirm(copy.day + ' tarihli kopya ayrı dosyaya çıkarılsın mı?')) perform(async ()=>{
                  await request('backup_extract',{id:copy.id,target,confirmed:true})
                  setInfo('Kopya doğrulanarak çıkarıldı. Etkin dosya değişmedi.')
                })
              }}>{copy.available?'Ayrı dosyaya çıkar':'Yedek doğrulanamadı'}</button>
            </div>)}
          </>}
        </> : <>
          <h3>{mode==='export'?'Tüm kayıtları dışa aktar':'Parolalı yedeği aç'}</h3>
          {mode==='export' ? <>
            <p>Tüm danışanlar, vaka sürümleri ve kayıtlı çalışma geçmişi birlikte aktarılır. Uzun ve benzersiz bir parola seç. Parola sıfırlanamaz.</p>
            {file('Yeni yedek dosyası (.ncb)','export')}
          </> : file('Yedek dosyası (.ncb)','open')}
          {preview && <>
            <p className="backup-note" role="status">Doğrulandı · v{preview.schema} · {totals(preview)}</p>
            {file('Yeni danışan dosyası (.sqlite3)','restore')}
          </>}
          <div className="backup-password">
            <label>{preview?'Geri yükleme için aynı parolayı gir':'Yedek parolası'}
              <input ref={password} type="password" autoComplete="new-password"/></label>
            {mode==='export' && <label>Parolayı tekrar gir<input ref={repeat} type="password" autoComplete="new-password"/></label>}
          </div>
          <button className="primary" disabled={!(mode==='export'||preview ? target : source).trim()} onClick={portable}>
            <KeyRound/>{mode==='export'?'Yedek oluştur':preview?'Ayrı dosyaya geri yükle':'Yedeği doğrula'}
          </button>
        </>}
        {mode!=='verify' && <p className="muted text-sm">Yeni dosyayı uygulamanın veri klasörü dışında oluştur. Mevcut dosyaların üzerine yazılmaz. Geri yükleme etkin dosyayı değiştirmez.</p>}
      </fieldset>
      {busy && <p role="status">İşlem sürüyor…</p>}
      {error && <div role="alert">{error}</div>}
      {info && <div role="status" className="backup-note">{info}</div>}
    </section>
      <details className="muted text-sm">
        <summary className="cursor-pointer">Bu oturumdaki teknik hatalar ({diagnostics().length})</summary>
        <p>Yalnızca son 20 olayın saati ve kodu tutulur. Uygulama kapanınca liste silinir.</p>
        {diagnostics().map(({time,code},i)=><div key={i}>{time} · {code}</div>)}
      </details>
  </div>
}
