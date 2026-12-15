import { useEffect, useRef, useState, type FormEvent } from 'react'
import type { Meal } from './Editor'
import { request, message } from './api'

type Result = {
  title:string, headers:string[], rows:string[][], totals:string[][],
  fiber:string, source:string, url:string, note:string
}

function Table({headers,rows}:{headers:string[],rows:string[][]}) {
  return <table>
    <thead><tr>{headers.map(label=><th key={label}>{label}</th>)}</tr></thead>
    <tbody>{rows.map((row,i)=><tr key={i}>
      {row.map((value,j)=><td key={j}>{value}</td>)}
    </tr>)}</tbody>
  </table>
}

export function Diabetes({meals,ready}:{meals:Meal[],ready:boolean}) {
  const [labels,setLabels] = useState<{scope:string,matched:string}>()
  const [profile,setProfile] = useState('')
  const [error,setError] = useState('')
  const [result,setResult] = useState<Result>()
  const [busy,setBusy] = useState(false)
  const [matched,setMatched] = useState(false)
  const serial = useRef(0)
  const filled = meals.filter(m=>m.lines.length)

  function invalidate() {
    serial.current++
    setBusy(false)
    setResult(undefined)
    setError('')
  }

  useEffect(()=>{
    invalidate()
    setMatched(false)
  },[meals])

  async function submit(event:FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!ready || busy) return
    const data = new FormData(event.currentTarget)
    const scenario = {
      profile, matched, scope:data.has('scope'), age:data.get('age'),
      ...(profile==='T1' ? {goals:data.getAll('goal')} :
        {energy:data.get('energy'),carbs:data.get('carbs')})
    }
    invalidate()
    const id = serial.current
    setBusy(true)
    try {
      const response = await request<Result>('diabetes',{scenario,meals:filled})
      if (id===serial.current) setResult(response)
    } catch(e) {
      if (id===serial.current) setError(message(e))
    } finally {
      if (id===serial.current) setBusy(false)
    }
  }

  return <section className="diabetes mb-5">
    <details onToggle={e=>{
      if (e.currentTarget.open && !labels)
        request<{scope:string,matched:string}>('diabetes_options').then(setLabels).catch(e=>setError(message(e)))
    }}>
      <summary>Diyabet · Öğün ve günlük plan karşılaştırması</summary>
      <p className="muted my-3">Aktif vakadan bağımsız eğitim örneği. Toplam karbonhidrat (KH) hedefleri isteğe bağlıdır. İnsülin dozu hesaplanmaz.</p>
      {labels && <form onSubmit={submit} onChange={invalidate}>
        <div className="grid grid-cols-2 gap-4">
          <label>Diyabet tipi<select value={profile} onChange={e=>{setProfile(e.target.value);setMatched(false)}}>
            <option value="">Seç</option><option value="T1">Tip 1</option><option value="T2">Tip 2</option>
          </select></label>
          <label>Örnek yaşı (20–120)<input name="age" inputMode="numeric"/></label>
        </div>
        {profile && <div key={profile}>
          <div className="grid grid-cols-2 gap-4 my-4">
            {profile==='T1' ? filled.map((m,i)=>
              <label key={m.id}>{i+1}. {m.at} {m.name} · KH hedefi (g)<input name="goal" inputMode="decimal"/></label>
            ) : <>
              <label>Günlük KH hedefi (g)<input name="carbs" inputMode="decimal"/></label>
              <label>Günlük enerji hedefi (kcal)<input name="energy" inputMode="decimal"/></label>
            </>}
          </div>
          <label className="flex items-center gap-3 my-3"><input type="checkbox" name="scope"/>{labels.scope}</label>
          <label className="flex items-center gap-3 my-3"><input type="checkbox" checked={matched} onChange={e=>setMatched(e.target.checked)}/>{labels.matched}</label>
          {ready ? <button className="primary" disabled={busy}>Diyabet karşılaştırması yap</button> :
            <p>Önce öğünlere besin ekle ve gün toplamının hesaplanmasını bekle.</p>}
        </div>}
      </form>}
      {error && <div role="alert" className="mt-3">{error}</div>}
      {ready && result && <div className="mt-4" aria-live="polite">
        <h3>{result.title}</h3>
        <Table headers={result.headers} rows={result.rows}/>
        <Table headers={['Gün toplamı','Plan','Hedef','Fark']} rows={result.totals}/>
        <p>{result.fiber}</p>
        <p className="text-sm my-3">{result.note}</p>
        <p className="muted text-xs">{result.source} · {result.url}</p>
      </div>}
    </details>
  </section>
}
