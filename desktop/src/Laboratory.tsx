import { useRef, useState, type FormEvent } from 'react'
import { request, message } from './api'

type Row = Record<string,string>
const fields = {test:'Test adı', unit:'Birim', lab:'Laboratuvar / yöntem kodu', sample:'Örnek ve hazırlık koşulu',
  date:'Ölçüm tarihi',value:'Sayısal sonuç'}

export function Laboratory() {
  const [rows,setRows] = useState<Row[]>([])
  const [error,setError] = useState('')
  const [busy,setBusy] = useState(false)
  const revision = useRef(0)
  function cancel() {
    revision.current++
    setError('')
    setBusy(false)
  }
  async function submit(e:FormEvent<HTMLFormElement>) {
    e.preventDefault()
    if (busy) return
    const form = e.currentTarget
    const fields = new FormData(form)
    const scenario = {...Object.fromEntries(fields),matched:fields.has('matched'),same:fields.has('same')}
    cancel()
    const id = revision.current
    setBusy(true)
    try {
      const row = await request<Row>('laboratory',{scenario})
      if (revision.current === id) {
        setRows(old=>[row,...old])
        form.reset()
      }
    } catch (e) {
      if (revision.current === id) setError(message(e))
    } finally { if (revision.current === id) setBusy(false) }
  }

  return <div className="labs">
    <h1>Biyokimyasal değerlendirme</h1>
    <p className="muted mt-2 mb-5">Aktif vakadan bağımsız kurgusal rapor. Sonuçlar yalnız bu oturumda kalır. Vaka değiştirirken tabloyu temizle.</p>
    <section><form onSubmit={submit} onChange={cancel} autoComplete="off">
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
        <div className="grid grid-cols-2 gap-4 mt-3">
          <label>Önceki tarih<input type="date" name="prior_date"/></label>
          <label>Önceki sonuç<input name="previous" inputMode="decimal"/></label>
        </div>
        <label className="flex gap-2 items-center mt-3"><input type="checkbox" name="same"/>Aynı kurgusal vaka, test, laboratuvar, yöntem, birim, örnek ve hazırlık koşulu doğrulandı.</label>
      </details>
      <label className="flex gap-2 items-center my-4"><input type="checkbox" name="matched" required/>Raporun birimi, örnek koşulu ve yaş, cinsiyet ve duruma uygun referansları doğrulandı.</label>
      {error && <div role="alert">{error}</div>}
      <div className="flex gap-3"><button className="primary" disabled={busy}>Karşılaştır ve ekle</button>
        <button type="reset" onClick={cancel}>Formu sıfırla</button></div>
    </form></section>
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
