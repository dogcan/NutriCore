import { useOwner } from './api'
import { useEffect, useRef, useState, type FormEvent } from 'react'
import type { Meal } from './Editor'
import { message, request } from './api'

type Profile = {title:string, eligible:string, fields:Record<string,string>}
type Options = {scope:string, matched:string, profiles:Record<string,Profile>}
type Report = {
  title:string, notes:string[], sources:string[],
  tables:{caption:string,headers:string[],rows:string[][]}[]
}

export function PlanReview({meals,ready,sport=false}:{meals:Meal[], ready:boolean,sport?:boolean}) {
  const owner = useOwner()
  const action = sport ? 'sports' : 'review'
  const [options,setOptions] = useState<Options>()
  const [profile,setProfile] = useState('')
  const [report,setReport] = useState<Report>()
  const [error,setError] = useState('')
  const [busy,setBusy] = useState(false)
  const serial = useRef(0)
  const selected = options?.profiles[profile]
  function reset() {
    serial.current++
    setError('')
    setReport(undefined)
    setBusy(false)
  }
  useEffect(reset,[meals])

  async function submit(e:FormEvent<HTMLFormElement>) {
    e.preventDefault()
    if (!selected || !ready || busy) return
    const data = new FormData(e.currentTarget)
    const fields = Object.fromEntries(Object.keys(selected.fields).map(k=>[k,data.get(k)]))
    const scenario = {profile,age:data.get('age'),scope:data.has('scope'),
      eligible:data.has('eligible'),matched:data.has('matched'),...fields}
    reset()
    const id = serial.current
    setBusy(true)
    try {
      const response = await request<Report>(action,{...owner,scenario,meals:meals.filter(m=>m.lines.length)})
      if (serial.current===id) setReport(response)
    } catch (e) {
      if (serial.current===id) setError(message(e))
    } finally {
      if (serial.current===id) setBusy(false)
    }
  }

  return <section className={sport?'sports mb-5':'review mb-5'}><details onToggle={e=>{
    if (e.currentTarget.open && !options) request<Options>(action+'_options')
      .then(setOptions).catch(e=>setError(message(e)))
  }}>
    <summary>{sport?'Sporcu beslenmesi · Antrenman günü ve aminoasitler':'Klinik plan · Hipertansiyon, kalp, karaciğer, bağırsak ve metabolizma'}</summary>
    <p className="muted mt-3">Aktif vakadan bağımsız eğitim örneği. Her profili ayrı değerlendir. Plan değiştiğinde girdiler temizlenir.</p>
    {options && <form onSubmit={submit} onChange={reset}>
      <label className="block my-3">{sport?'Antrenman yükü':'Klinik profil'}
        <select value={profile} onChange={e=>setProfile(e.target.value)}>
          <option value="">Profil seç</option>
          {Object.entries(options.profiles).map(([id,p])=><option key={id} value={id}>{p.title}</option>)}
        </select>
      </label>
      {selected && <fieldset key={profile+JSON.stringify(meals)}>
        <div className="grid grid-cols-2 gap-3">
          <label>Yaş (20–120)<input name="age" inputMode="numeric"/></label>
          {Object.entries(selected.fields).map(([id,label])=>
            <label key={id}>{label}<input name={id} type={['start','end'].includes(id)?'time':'text'} inputMode={['start','end'].includes(id)?undefined:'decimal'} autoComplete="off"/></label>)}
        </div>
        {Object.entries({scope:options.scope,eligible:selected.eligible,matched:options.matched}).map(([id,label])=>
          <label className="flex items-center gap-3 my-3" key={id}><input name={id} type="checkbox"/>{label}</label>)}
        {ready ? <button className="primary" disabled={busy}>Planı karşılaştır</button> :
          <p>Önce öğünlere besin ekle ve gün toplamının hesaplanmasını bekle.</p>}
      </fieldset>}
    </form>}
    {error && <div role="alert" className="mt-3">{error}</div>}
    {report && ready && <div aria-live="polite" className="mt-5">
      <h3>{report.title}</h3>
      {report.tables.map(t=><table key={t.caption} className="w-full text-left text-sm my-4">
        <caption className="text-left font-semibold">{t.caption}</caption>
        <thead><tr>{t.headers.map(h=><th key={h}>{h}</th>)}</tr></thead>
        <tbody>{t.rows.map((row,i)=><tr key={i}>{row.map((c,j)=><td key={j}>{c}</td>)}</tr>)}</tbody>
      </table>)}
      {report.notes.map(note=><p key={note} className="text-sm mt-2">{note}</p>)}
      <details className="mt-3 muted text-xs"><summary>Kaynaklar</summary>
        {report.sources.map(url=><p key={url}>{url}</p>)}
      </details>
    </div>}
  </details></section>
}
