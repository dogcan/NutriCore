import { useEffect, useRef, useState, type FormEvent } from 'react'
import type { Meal } from './Editor'
import { request, message } from './api'

type Options = {scope:string, matched:string, fields:Record<string,string>}
type Counting = {
  tables:{title:string,headers:string[],rows:string[][]}[]
  daily:string, explanation:string, sources:string[]
}
type Result = {
  counting:Counting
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
  const [labels,setLabels] = useState<Options>()
  const [profile,setProfile] = useState('')
  const [error,setError] = useState('')
  const [result,setResult] = useState<Result>()
  const [busy,setBusy] = useState(false)
  const [matched,setMatched] = useState(false)
  const [advanced,setAdvanced] = useState(false)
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
      ...(advanced && labels ? {observations:filled.map(m=>Object.fromEntries(
        Object.keys(labels.fields).map(key=>[key,data.get(key+'-'+m.id)])
      ))} : {}),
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
        request<Options>('diabetes_options').then(setLabels).catch(e=>setError(message(e)))
    }}>
      <summary>Diyabet · Karbonhidrat sayımı ve günlük plan</summary>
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
          <label className="flex items-center gap-3 my-3">
            <input type="checkbox" checked={advanced} onChange={e=>setAdvanced(e.target.checked)}/>
            İleri KH sayımı ve glukoz takibi
          </label>
          {advanced && <div className="mb-5">
            <p className="muted text-sm">İsteğe bağlı kurgusal gözlemler. İ/K ve İDF önceden belirlenmiş değerlerdir. Alanları boş bırakabilirsin. Öğün değişirse ilgili girişler sıfırlanır.</p>
            {filled.map((m,i)=><fieldset className="my-4" key={JSON.stringify(m)}>
              <legend className="font-semibold mb-2">{i+1}. {m.at} {m.name}</legend>
              <div className="grid grid-cols-2 lg:grid-cols-3 gap-3">
                {Object.entries(labels.fields).map(([key,label])=>
                  <label key={key}>{label}
                    <input name={key+'-'+m.id} inputMode={key==='minutes'?'numeric':'decimal'} autoComplete="off"/>
                  </label>)}
              </div>
            </fieldset>)}
          </div>}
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
        <div className="mt-5">
          <h3>{result.counting.daily}</h3>
          <p className="muted text-sm my-2">{result.counting.explanation}</p>
          {result.counting.tables.map(table=><div key={table.title} className="mt-4">
            <h4 className="font-semibold">{table.title}</h4>
            <Table headers={table.headers} rows={table.rows}/>
          </div>)}
          <details className="text-xs muted">
            <summary>Sayım ve ölçüm kaynakları</summary>
            {result.counting.sources.map(url=><p key={url}>{url}</p>)}
          </details>
        </div>
        <p className="text-sm my-3">{result.note}</p>
        <p className="muted text-xs">{result.source} · {result.url}</p>
      </div>}
    </details>
  </section>
}
