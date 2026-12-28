import { useOwner } from './api'
import { useRef, useState, type FormEvent } from 'react'
import type { Meal } from './Editor'
import { message, request } from './api'

type Change = {index:number, meal:string, label:string, before:string, grams:string}
type Preview = {changes:Change[], rows:string[][], count:number, note:string}
const goals = {energy:'Enerji (kcal)',protein:'Protein (g)',carb_total:'Toplam KH (g)',fat:'Yağ (g)',
  na:'Sodyum üst sınırı (mg) ≤',fiber:'Lif alt sınırı (g) ≥'}

export function Optimize({meals,ready,update}:{meals:Meal[],ready:boolean,update:(m:Meal[])=>void}) {
  const owner = useOwner()
  const [preview,setPreview] = useState<Preview>()
  const [busy,setBusy] = useState(false)
  const [error,setError] = useState('')
  const serial = useRef(0)
  const lines = meals.flatMap(m=>m.lines.map(row=>({meal:m.name,row})))
  function reset() {
    setPreview(undefined)
    setError('')
    setBusy(false)
    serial.current++
  }
  async function submit(e:FormEvent<HTMLFormElement>) {
    e.preventDefault()
    if (!ready || busy) return
    const data = new FormData(e.currentTarget)
    const targets = Object.fromEntries(Object.keys(goals).map(k=>[k,data.get(k)]))
    const scenario = {targets,confirmed:data.has('confirmed'),allowed:data.getAll('allowed')}
    reset()
    const id = serial.current
    setBusy(true)
    try {
      const result = await request<Preview>('optimize',{...owner,scenario,meals:meals.filter(m=>m.lines.length)})
      if (id===serial.current) setPreview(result)
    } catch (e) {
      if (id===serial.current) setError(message(e))
    } finally {
      if (id===serial.current) setBusy(false)
    }
  }
  function apply() {
    if (!ready || !preview?.changes.length) return
    const changes = new Map(preview.changes.map(c=>[lines[c.index].row.id,c.grams]))
    update(meals.map(m=>({...m,lines:m.lines.map(r=>({...r,grams:changes.get(r.id)??r.grams}))})))
  }
  return <section className="optimize mt-5"><details>
    <summary>Akıllı menü optimizasyonu · Porsiyonları karşılaştır</summary>
    <p className="mt-3 muted">Yalnızca mevcut besinlerin izin verdiğin miktarları denenir. Besinler ve öğünler aynı kalır. Planı düzenlediğinde bu form sıfırlanır.</p>
    {ready ? <form autoComplete="off" onSubmit={submit} onChange={reset}>
      <h3 className="mt-5">Günlük hedefler</h3>
      <p className="text-sm mb-3">En az bir enerji veya makro hedefi gir. Göreli sapmaların kareleri toplamı en aza indirilir. Girilen sodyum ve lif sınırları zorunludur.</p>
      <div className="grid grid-cols-2 xl:grid-cols-3 gap-3">
        {Object.entries(goals).map(([key,label])=><label key={key}>{label}
          <input name={key} inputMode="decimal"/>
        </label>)}
      </div>
      <h3 className="mt-5">İzin verilen alternatif gramlar</h3>
      <p className="text-sm">Miktarları boşlukla ayır. Mevcut miktar her zaman denenir. Boş bıraktığın satırlar sabit kalır.</p>
      {lines.map(({meal,row})=><label key={row.id} className="grid grid-cols-[1fr_33%] items-center gap-3 mt-2">
        <span>{meal} · {row.name} · {row.grams} g</span>
        <input name="allowed" placeholder="Sabit"/>
      </label>)}
      <label className="flex gap-3 items-center my-4"><input name="confirmed" type="checkbox" required/>
        Kurgusal günün hedeflerini, gramları, alerji ve intoleransları, tercihleri, bütçeyi, kültürel ve mutfak koşullarını kontrol ettim.
      </label>
      {error && <div role="alert">{error}</div>}
      <button disabled={busy}>Önizleme oluştur</button>
    </form> : <p className="mt-3">Önce geçerli bir günlük plan oluştur.</p>}
    {ready && preview && <div className="mt-4" aria-live="polite">
      <h3>{preview.count} kombinasyon</h3>
      <p className="my-3">{preview.note}</p>
      {preview.changes.map(c=><p key={c.index}>{c.meal} · {c.label} · <strong>{c.before} → {c.grams} g</strong></p>)}
      <table className="text-left text-sm w-full my-4"><thead><tr>
        {['Öge','Önce','Sonra','Hedef','Durum'].map(h=><th key={h}>{h}</th>)}
      </tr></thead><tbody>{preview.rows.map((row,i)=><tr key={i}>
        {row.map((v,j)=><td key={j}>{v}</td>)}
      </tr>)}</tbody></table>
      <p className="muted mb-3 text-sm">— Veri veya hedef yok. Oturum planı uygulama kapanınca silinir.</p>
      {!!preview.changes.length && <div className="flex gap-3">
        <button className="primary" onClick={apply}>Önizlemeyi plana uygula</button>
        <button onClick={reset}>Vazgeç</button>
      </div>}
    </div>}
  </details></section>
}
