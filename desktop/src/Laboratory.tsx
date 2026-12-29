import { useEffect, useLayoutEffect, useRef, useState, type FormEvent } from 'react'
import { request, message, useOwner } from './api'
import { Recovery } from './CaseDraft'

type Row = Record<string,string>
const fields = {test:'Test adı', unit:'Birim', lab:'Laboratuvar / yöntem kodu', sample:'Örnek ve hazırlık koşulu',
  date:'Ölçüm tarihi',value:'Sayısal sonuç'}

export function Laboratory({onDirty}:{onDirty:(dirty:boolean)=>void}) {
  const [edited,setEdited] = useState(false)
  const owner = useOwner()
  const formRef = useRef<HTMLFormElement>(null)
  const [values,setValues] = useState<Row>({})
  const [completed,setCompleted] = useState<{values:Row}>()
  const [prior,setPrior] = useState('')
  const [history,setHistory] = useState<Row[]>([])
  const [persist,setPersist] = useState(false)
  const [refresh,setRefresh] = useState(0)
  const [rows,setRows] = useState<Row[]>([])
  const [error,setError] = useState('')
  const [busy,setBusy] = useState(false)
  const revision = useRef(0)
  useLayoutEffect(()=>onDirty(edited || rows.length>0),[edited,rows.length,onDirty])
  useEffect(()=>{
    if (!owner) return
    let current = true
    request<Row[]>('lab_list',owner).then(items=>{
      if (current) setHistory(items.sort((a,b)=>b.date.localeCompare(a.date)))
    }).catch(e=>{if (current) setError(message(e))})
    return ()=>{current=false}
  },[owner?.client,owner?.case,refresh])

  function cancel() {
    revision.current++
    setError('')
    setBusy(false)
  }
  function capture(form:HTMLFormElement) {
    const data:Row = {}
    for (const [key,value] of new FormData(form)) {
      if (key!=='matched' && key!=='same') data[key]=String(value)
    }
    setValues(data)
    setEdited(true)
    cancel()
  }
  function recover(data:Row) {
    const form = formRef.current
    if (!form) return
    cancel()
    form.reset()
    setPersist(false)
    setPrior('')
    for (const [key,value] of Object.entries(data)) {
      const control = form.elements.namedItem(key)
      if (control instanceof HTMLSelectElement || (control instanceof HTMLInputElement && control.type!=='checkbox'))
        control.value = value
    }
    setValues(data)
    setEdited(true)
  }
  async function submit(e:FormEvent<HTMLFormElement>) {
    e.preventDefault()
    if (busy || (persist && (!owner || owner.blocked))) return
    if (persist && !window.confirm('Ölçüm aktif danışana kaydedilsin mi?')) return
    const form = e.currentTarget
    const fields = new FormData(form)
    const scenario = {...Object.fromEntries(fields),matched:fields.has('matched'),same:fields.has('same')}
    cancel()
    const id = revision.current
    setBusy(true)
    try {
      const row = persist
        ? await request<Row>('lab_save',{...owner,scenario,prior:prior || undefined,confirmed:true})
        : await request<Row>('laboratory',{scenario})
      if (revision.current === id) {
        if (persist) {
          setCompleted({values})
          setRefresh(x=>x+1)
          setPrior('')
        } else setRows(old=>[row,...old])
        form.reset()
      }
    } catch (e) {
      if (revision.current === id) setError(message(e))
    } finally { if (revision.current === id) setBusy(false) }
  }

  return <div className="labs">
    <h1>Biyokimyasal değerlendirme</h1>
    <p className="muted mt-2 mb-5">Kurgusal rapor · Açık kayıt onayı olmadan sonuçlar yalnız bu oturumda kalır.</p>
    {owner && <Recovery key={owner.client+':'+owner.case} kind="lab" id={owner.client} revision={owner.case}
      fields={{values}} dirty={edited} blocked={busy || owner.blocked} completed={completed}
      restore={data=>recover(data.values)}/>}
    {owner && <section className="mb-5">
      <h3>{owner.name} · Ölçüm geçmişi ({history.length})</h3>
      {history.map(r=><div className="my-3" key={r.id}>
        <strong>{r.date} · {r.test} · {r.value} {r.unit}</strong>
        <p>{r.lab} · {r.sample} · {r.reference} · {r.state} · Fark {r.change}</p>
      </div>)}
      {history.length>0 && <p className="muted text-sm">{history[0].note}</p>}
      <button onClick={()=>setRefresh(x=>x+1)}>Geçmişi yenile</button>
      <label className="flex gap-2 items-center mt-3">
        <input type="checkbox" disabled={busy || owner.blocked} checked={persist}
          onChange={e=>{setPrior('');setPersist(e.target.checked);cancel()}}/>Ölçümü bu danışana kaydet
      </label>
      {owner.blocked && <p>Önce vaka değişikliklerini kaydet.</p>}
    </section>}
    <section><form ref={formRef} onSubmit={submit} onReset={()=>{setEdited(false);setValues({})}}
      onChange={event=>capture(event.currentTarget)} autoComplete="off"><fieldset disabled={busy} className="min-w-0">
      <div className="grid grid-cols-2 xl:grid-cols-3 gap-4">
        {Object.entries(fields).map(([id,label])=><label key={id}>{label}
          <input name={id} type={id==='date'?'date':'text'} maxLength={80} required/>
        </label>)}
      </div>
      <h3 className="mt-5">Rapordaki referans aralığı</h3>
      <p className="muted text-sm mb-3">Yalnız bir sınır varsa diğerini boş bırak. Sonuç ve sınırlar aynı birimde olmalı.</p>
      <div className="grid grid-cols-2 gap-4">
        {['low','high'].map((key,i)=><div key={key} className="flex gap-2">
          <label>İşaret<select name={i?'right':'left'} aria-label={i?'Üst işaret':'Alt işaret'}>
            <option value="">Seç</option>{(i?['≤','<']:['≥','>']).map(c=><option key={c}>{c}</option>)}
          </select></label>
          <label className="grow">{i?'Üst':'Alt'} sınır<input name={key} inputMode="decimal"/></label>
        </div>)}
      </div>
      <details className="mt-4"><summary>Önceki ölçümle fark (isteğe bağlı)</summary>
        {persist && <label>Geçmiş ölçüm
          <select value={prior} onChange={e=>setPrior(e.target.value)}>
            <option value="">Elle giriş veya karşılaştırmasız</option>
            {history.map(r=><option key={r.id} value={r.id}>{r.date} · {r.test} · {r.value} {r.unit} · {r.lab} · {r.sample}</option>)}
          </select>
        </label>}
        <fieldset disabled={!!prior} className="grid grid-cols-2 gap-4 mt-3">
          <label>Önceki tarih<input type="date" name="prior_date"/></label>
          <label>Önceki sonuç<input name="previous" inputMode="decimal"/></label>
        </fieldset>
        <label className="flex gap-2 items-center mt-3"><input type="checkbox" name="same"/>Aynı kurgusal vaka, test, laboratuvar, yöntem, birim, örnek ve hazırlık koşulu doğrulandı.</label>
      </details>
      <label className="flex gap-2 items-center my-4"><input type="checkbox" name="matched" required/>Raporun birimi, örnek koşulu ve yaş, cinsiyet ve duruma uygun referansları doğrulandı.</label>
      {error && <div role="alert">{error}</div>}
      <div className="flex gap-3"><button className="primary" disabled={busy || (persist && owner?.blocked)}>{persist ? 'Karşılaştır ve kaydet' : 'Karşılaştır ve ekle'}</button>
        <button type="reset" onClick={()=>{cancel();setPrior('')}}>Formu sıfırla</button></div>
    </fieldset></form></section>
    {rows.length>0 && <section className="mt-5" aria-live="polite">
      <div className="flex justify-between items-center"><h3>Ölçümler ({rows.length})</h3>
        <button onClick={()=>{cancel();setRows([])}}>Tabloyu temizle</button></div>
      <div className="overflow-auto"><table className="w-full text-left text-sm my-4"><thead><tr>
        {['Test ve tarih','Sonuç','Referans','Karşılaştırma','Fark (önceki ölçüm)',''].map(h=><th key={h}>{h}</th>)}
      </tr></thead><tbody>{rows.map((r,i)=><tr key={i}>
        <td>{r.test} · {r.date}<div className="muted">{r.lab} · {r.sample}</div></td>
        <td>{r.value} {r.unit}</td><td>{r.reference}</td><td>{r.state}</td><td>{r.change}</td>
        <td><button onClick={()=>setRows(rows.filter((_,j)=>j!==i))}>Kaldır</button></td>
      </tr>)}</tbody></table></div>
      <p>{rows[0].note}</p><p className="muted text-xs mt-2">{rows[0].source}</p>
    </section>}
  </div>
}
