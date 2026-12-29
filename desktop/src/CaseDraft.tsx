import { useEffect, useState } from 'react'
import { Form, message, request } from './api'

type Fields = Pick<Form,'name'|'patient'>
type Draft<T> = T & {token:string, saved:string}
type Props = {form:Form, dirty:boolean, blocked:boolean, restore:(fields:Fields)=>void}

// JSON object order can change across the desktop bridge.
function serialize(fields:object) {
  return JSON.stringify(fields, (_,value)=>value && typeof value==='object' && !Array.isArray(value)
    ? Object.fromEntries(Object.keys(value).sort().map(key=>[key,value[key]])) : value)
}

export function CaseDraft({form,dirty,blocked,restore}:Props) {
  const {id,revision,name,patient} = form
  return <Recovery kind="case" id={id!} revision={revision!} fields={{name,patient}}
    dirty={dirty} blocked={blocked} restore={({name,patient})=>restore({name,patient})}/>
}

type RecoveryProps<T> = {
  id:string, revision:string, kind:'case'|'visit'|'lab', fields:T, dirty:boolean,
  blocked:boolean, restore:(data:T)=>void, completed?:T
}

export function Recovery<T extends object>({id,revision,kind,fields,dirty,blocked,restore,completed}:RecoveryProps<T>) {
  const [draft,setDraft] = useState<Draft<T>|null>()
  const [auto,setAuto] = useState(false)
  const [writing,setWriting] = useState(false)
  const [error,setError] = useState('')
  const [refresh,setRefresh] = useState(0)
  const title = {case:'Vaka',visit:'Görüşme',lab:'Laboratuvar'}[kind]
  const label = title.toLocaleLowerCase('tr-TR')
  const serialized = serialize(fields)
  const [handled,setHandled] = useState<T>()

  useEffect(()=>{
    let active = true
    setDraft(undefined)
    setError('')
    request<{draft:Draft<T>|null}>('case_draft_read',{client:id,case:revision,kind})
      .then(result=>{if (active) setDraft(result.draft)})
      .catch(e=>{if (active) setError(message(e))})
    return ()=>{active=false}
  },[id,revision,kind,refresh])

  const stored = draft && serialize(Object.fromEntries(Object.entries(draft)
    .filter(([key])=>key!=='token' && key!=='saved')))
  const different = serialized!==stored

  useEffect(()=>{
    if (!auto || !dirty || !different || blocked || writing || draft===undefined || error) return
    const timer = setTimeout(async ()=>{
      setWriting(true)
      try {
        const result = await request<{draft:Draft<T>}>('case_draft_save',{
          client:id,case:revision,kind,fields:JSON.parse(serialized),expected:draft?.token,confirmed:true
        })
        setDraft(result.draft)
      } catch(e) {
        setAuto(false)
        setError(message(e))
      } finally {setWriting(false)}
    },1000)
    return ()=>clearTimeout(timer)
  },[auto,dirty,different,blocked,writing,draft,error,id,revision,kind,serialized])

  useEffect(()=>{
    if (!completed || completed===handled || writing || draft===undefined) return
    setHandled(completed)
    if (stored===serialize(completed)) void discard(true)
  },[completed,handled,writing,draft,stored])

  async function discard(saved=false) {
    if (!draft || (!saved && !window.confirm('Korumalı '+label+' taslağı silinsin mi? Açık form değişmez.'))) return
    if (!saved) setAuto(false)
    setWriting(true)
    try {
      await request('case_draft_delete',{client:id,case:revision,kind,expected:draft.token,confirmed:true})
      setDraft(null)
    } catch(e) {setError(message(e))}
    finally {setWriting(false)}
  }

  if (error) return <div role="alert">{error}
    <button disabled={blocked} onClick={()=>setRefresh(n=>n+1)}>Taslağı tekrar denetle</button>
  </div>
  if (draft===undefined) return <p className="muted">{title} taslağı denetleniyor…</p>
  return <fieldset className="case-recovery grid gap-2 mb-4 text-sm" disabled={blocked || writing}>
    <label className="flex gap-2 items-center">
      <input type="checkbox" checked={auto} onChange={event=>{
        if (event.target.checked && draft && different &&
            !window.confirm('Yeni düzenlemeler korumalı '+label+' taslağının yerini alacak. Devam edilsin mi?')) return
        setAuto(event.target.checked)
      }}/>{title} taslağını bu oturumda otomatik koru
    </label>
    <p className="muted">Yalnız bu Windows profilinde saklanır. Yedeklere girmez. Vaka güncellendiğinde eski taslak kaldırılır.</p>
    {kind==='lab' && <p className="muted">Geri yüklemede geçmiş ölçümü ve onayları yeniden seç. Oturum tablosu korunmaz.</p>}
    <p role="status">{writing ? 'Taslak işlemi sürüyor…' : auto && dirty && different
      ? 'Son değişiklikler henüz korunmadı.' : draft
        ? 'Korumalı '+label+' taslağı · '+new Date(draft.saved).toLocaleString('tr-TR') : ''}</p>
    {draft && <div className="flex flex-wrap gap-2">
      <button disabled={!different} onClick={()=>{
        if (!dirty || window.confirm('Açık '+label+' alanları korumalı taslakla değiştirilsin mi?'))
          restore(draft)
      }}>{title} taslağını geri getir</button>
      <button onClick={()=>discard()}>Korumalı taslağı sil</button>
    </div>}
  </fieldset>
}
