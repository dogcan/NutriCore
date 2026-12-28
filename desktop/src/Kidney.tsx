import { useOwner } from './api'
import { useEffect, useRef, useState } from 'react'
import type { Meal } from './Editor'
import { request, message } from './api'

type Options = { profiles: Record<string,string>, weights: Record<string,string>, checks: Record<string,string> }
type Row = { name:string, unit:string, amount:string, reference:string, difference:string, status:string, source:string }
type Result = { profile:string, rows:Row[], sources:string[], note:string }

export function Kidney({meals,ready}:{meals:Meal[],ready:boolean}) {
  const owner = useOwner()
  const [options,setOptions] = useState<Options>()
  const [scenario,setScenario] = useState<Record<string,string|boolean>>({})
  const [result,setResult] = useState<Result>()
  const [error,setError] = useState('')
  const [busy,setBusy] = useState(false)
  const serial = useRef(0)

  useEffect(() => {
    serial.current++
    setResult(undefined)
    setError('')
    setBusy(false)
    setScenario(s => ({...s,matched:false}))
  },[meals])

  function edit(key:string, value:string|boolean) {
    serial.current++
    setResult(undefined)
    setError('')
    setBusy(false)
    if (key === 'stage') {
      setScenario({stage:value})
      return
    }
    setScenario(s => {
      const next = {...s,[key]:value}
      if (['kg','kind','age'].includes(key)) next.weight = false
      return next
    })
  }

  async function evaluate() {
    const id = ++serial.current
    setBusy(true)
    setError('')
    setResult(undefined)
    try {
      const response = await request<Result>('kidney',{...owner,scenario,meals:meals.filter(m=>m.lines.length)})
      if (serial.current===id) setResult(response)
    } catch (e) {
      if (serial.current===id) setError(message(e))
    } finally {
      if (serial.current===id) setBusy(false)
    }
  }

  const field = (key:string,label:string) => <label>{label}
    <input inputMode="decimal" value={String(scenario[key] ?? '')} onChange={e=>edit(key,e.target.value)}/>
  </label>
  const choice = (key:string,label:string,items:Record<string,string>) => <label>{label}
    <select value={String(scenario[key] ?? '')} onChange={e=>edit(key,e.target.value)}>
      <option value="">Seç</option>
      {Object.entries(items).map(([id,name])=><option value={id} key={id}>{name}</option>)}
    </select>
  </label>
  const check = (key:string,label:string) => <label key={key} className="flex items-center gap-3 my-3">
    <input type="checkbox" checked={scenario[key]===true} onChange={e=>edit(key,e.target.checked)}/>{label}
  </label>
  return <section className="kidney mb-5">
    <details onToggle={e=>{
      if (e.currentTarget.open && !options)
        request<Options>('kidney_options').then(setOptions).catch(e=>setError(message(e)))
    }}>
      <summary>Kronik böbrek hastalığı · Planı karşılaştır</summary>
      <p className="muted my-3">Aktif vakadan bağımsız eğitim örneği. Evreyi ve hesap ağırlığını önceden doğrula. Bilinmeyen koşulları onaylama.</p>
      {options && <>
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
          {choice('stage','Evre ve diyaliz',options.profiles)}
          {field('age','Yaş (20–120)')}
          {choice('kind','Ağırlık türü',options.weights)}
          {field('kg','Hesap ağırlığı (kg)')}
        </div>
        {Object.entries(options.checks).map(([key,label])=>check(key,label))}
        {scenario.stage && !['HD','PD'].includes(String(scenario.stage)) &&
          check('sodium_ok','Tuz kaybettiren nefropati dışlandı. Sodyumu karşılaştır.')}
        <div className="grid grid-cols-2 gap-4 mb-4">
          {scenario.stage !== 'PD' && field('energy','İsteğe bağlı ek hedef (kcal/gün)')}
          {field('protein','İsteğe bağlı ek protein hedefi (g/gün)')}
        </div>
        {ready ? <button className="primary" disabled={busy} onClick={evaluate}>KBH karşılaştırması yap</button>
          : <p>Önce aşağıdaki öğünlere besin ekle ve planın hesaplanmasını bekle.</p>}
      </>}
      {error && <div role="alert" className="mt-3">{error}</div>}
      {ready && result && <div className="mt-5" aria-live="polite">
        <h3>{result.profile}</h3>
        <table className="w-full text-left text-sm my-4">
          <thead><tr>{['Günlük öge','Plan','Referans','Fark','Durum'].map(name=><th key={name}>{name}</th>)}</tr></thead>
          <tbody>{result.rows.map((r,i)=><tr key={i}>
            <td>{r.name} ({r.unit})<small className="block muted">{r.source}</small></td>
            <td>{r.amount}</td><td>{r.reference}</td><td>{r.difference}</td><td>{r.status}</td>
          </tr>)}</tbody>
        </table>
        <p className="text-sm">{result.note}</p>
        <details className="text-xs muted mt-3"><summary>Kaynak adresleri</summary>
          {result.sources.map(url=><p key={url}>{url}</p>)}
        </details>
      </div>}
    </details>
  </section>
}
