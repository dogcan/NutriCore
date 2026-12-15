import { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { Utensils, Activity, ArrowRight, BookOpen, Check, ChevronRight, ClipboardList, Database, FlaskConical, FolderOpen, Leaf, Moon, Plus, Save, Sun, UserRound } from 'lucide-react'
import { example, Form, message, request, Summary } from './api'
import { Laboratory } from './Laboratory'
import { Editor } from './Editor'
import './style.css'

function Result({ result }: { result: Summary }) {
  const value = Number(result.bmi)
  const marker = Math.max(0, Math.min(100, (value - 10) * 100 / 35))
  return <>
    <div className="result">
      <div className="flex items-center gap-2 font-medium"><Activity size={19}/> Beden kütle indeksi</div>
      <div className="flex items-baseline gap-2 mt-4"><strong className="text-5xl font-semibold tracking-tight">{value.toFixed(2).replace('.', ',')}</strong> kg/m²</div>
      <div className="mt-3 font-semibold text-lg">{result.category}</div>
      <div className="scale"><span style={{left: marker + '%'}}/></div>
      <div className="flex justify-between text-xs opacity-85"><span>≤10</span><span>45+</span></div>
      <p className="mt-3 text-xs">Sınıflama yuvarlanmamış değerle yapılır.</p>
    </div>
    <section>
      <h3>Referans ağırlık aralığı</h3>
      <p className="my-3 font-semibold text-lg break-words">{result.low.replace('.', ',')} ≤ ağırlık (kg) &lt; {result.high.replace('.', ',')}</p>
      <p>Ölçüm aralığın {result.within ? 'içinde' : 'dışında'}. Kişisel hedef belirlenmedi.</p>
      <div className="flex gap-2 items-center mt-5 text-xs muted"><BookOpen size={15}/> CDC · Yetişkin BKİ sınıflaması · 20 yaş ve üzeri</div>
    </section>
  </>
}

function App() {
  const [dark, setDark] = useState(false)
  const [view, setView] = useState('Vaka değerlendirmesi')
  const [form, setForm] = useState<Form>(example)
  const [summary, setSummary] = useState<Summary>()
  const [error, setError] = useState('')
  const [listError, setListError] = useState('')
  const [records, setRecords] = useState<Form[]>()
  const [saved, setSaved] = useState(false)
  const [busy, setBusy] = useState(false)
  const [dirty, setDirty] = useState(false)

  useEffect(() => {
    let current = true
    setSummary(undefined)
    setError('')
    const timer = setTimeout(() => {
      request<Summary>('summary', {form}).then(data => {
        if (current) setSummary(data)
      }).catch(e => { if (current) setError(message(e)) })
    }, 320)
    return () => { clearTimeout(timer); current = false }
  }, [form])

  function open(record: Form) {
    if (dirty && !window.confirm('Kaydedilmemiş değişiklikler bırakılsın mı?')) return
    setForm({...record})
    setSaved(false)
    setDirty(false)
    setView('Vaka değerlendirmesi')
  }

  function edit(update: Partial<Form>) {
    setForm({...form, ...update})
    setSaved(false)
    setDirty(true)
  }

  async function list() {
    setView('Kayıtlar')
    setRecords(undefined)
    setListError('')
    try { setRecords(await request<Form[]>('list')) }
    catch (e) { setListError(message(e)) }
  }

  async function save() {
    if (!window.confirm('Kurgusal vaka bilgisayarda ayrı bir kopya olarak saklansın mı? Ölçümler değiştiyse eski kompozisyon yeni kopyaya alınmaz.')) return
    setBusy(true)
    try {
      const data = await request<{id:string, day:string}>('save', {form, confirmed: true})
      setForm({...form, ...data})
      setSaved(true)
      setDirty(false)
    } catch (e) { setError(message(e)) }
    finally { setBusy(false) }
  }

  return <div className="shell" data-dark={dark}>
    <aside>
      <div className="brand"><Leaf size={30}/> NutriCore</div>
      <div className="caption">Çalışma alanı</div>
      <button aria-current={view === 'Vaka değerlendirmesi'} disabled={busy} onClick={() => setView('Vaka değerlendirmesi')}><ClipboardList/>Değerlendirme</button>
      <button aria-current={view === 'Kayıtlar'} disabled={busy} onClick={list}><FolderOpen/>Kayıtlar</button>
      <button aria-current={view === 'Menü editörü'} disabled={busy} onClick={() => setView('Menü editörü')}><Utensils/>Menü editörü</button>
      <button aria-current={view === 'Laboratuvar'} disabled={busy} onClick={() => setView('Laboratuvar')}><FlaskConical/>Laboratuvar</button>
      <div className="mt-auto px-3 py-5 flex items-center gap-2 text-xs"><Database size={15}/> Yerel çalışma · v0.7.0</div>
    </aside>
    <main>
      <header>
        <span className="flex gap-2 items-center muted"><FlaskConical size={17}/> Eğitim modu · Yalnız kurgusal vakalar</span>
        <button className="quiet" onClick={() => setDark(!dark)}>{dark ? <Sun/> : <Moon/>}{dark ? 'Açık tema' : 'Koyu tema'}</button>
      </header>
      <div hidden={view !== 'Menü editörü'} className="content"><Editor/></div>
      <div hidden={view !== 'Laboratuvar'} className="content"><Laboratory/></div>
      <div hidden={view === 'Menü editörü' || view === 'Laboratuvar'} className="content">
        <div className="flex justify-between items-center mb-6">
          <h1>{view}</h1>
          <button disabled={busy} onClick={() => open({name:'', patient:{age:'',gender:'unknown',height_cm:'',weight_kg:''}})}><Plus/>Yeni vaka</button>
        </div>
        {view === 'Kayıtlar' ? listError && <div role="alert">{listError}</div> : error && <div role="alert">{error}</div>}
        {view === 'Kayıtlar' ? <section>
          <h3 className="mb-4">Bu profilde açılabilen kopyalar</h3>
          {!records && !listError && 'Yükleniyor…'}
          {records?.length === 0 && 'Henüz açılabilir kayıt yok.'}
          {records?.map(item => <button className="record" key={item.id} onClick={() => open(item)}>
            <UserRound/>{item.name}<span className="ml-auto muted">{item.day} · {item.id?.slice(0,8)}</span><ChevronRight/>
          </button>)}
          <p className="muted mt-5">Yedekleme, geri yükleme ve silme işlemleri için konsolda Menü 37’yi kullan.</p>
        </section> : <div className="columns">
          <section>
            <h3 className="flex gap-2 items-center"><UserRound size={20}/> Vaka bilgileri</h3>
            <p className="mt-2 muted">{form.day ? 'Görüşme · ' + form.day : 'İsim yerine kurgusal bir etiket kullan.'}</p>
            <fieldset disabled={busy} className="grid grid-cols-2 gap-5 my-7">
              <label className="col-span-2">Vaka etiketi<input value={form.name} maxLength={60} placeholder="Örn. Vaka 02" onChange={e => edit({name:e.target.value})}/></label>
              <label>Yaş<input inputMode="numeric" value={form.patient.age} onChange={e => edit({patient:{...form.patient,age:e.target.value}})}/></label>
              <label>Cinsiyet<select value={form.patient.gender} onChange={e => edit({patient:{...form.patient,gender:e.target.value}})}>
                <option value="unknown">Belirsiz</option><option value="female">Kadın</option><option value="male">Erkek</option>
              </select></label>
              {(['height_cm','weight_kg'] as const).map(key => <label key={key}>{key==='height_cm'?'Boy (cm)':'Ağırlık (kg)'}
                <input inputMode="decimal" value={form.patient[key]} onChange={e => edit({patient:{...form.patient,[key]:e.target.value.replace(',','.')}})}/>
              </label>)}
            </fieldset>
            <button className="primary w-full" disabled={!summary || busy || saved} onClick={save}>{saved ? <><Check/>Kaydedildi</> : <><Save/>Kopya kaydet</>}</button>
            <button disabled={busy} className="quiet mt-3 w-full" onClick={() => open(example)}>Örnek vakayı aç<ArrowRight/></button>
            <p className="muted mt-5 text-xs">Otomatik kayıt kapalı. Kaydetmediğin değişiklikler uygulama kapanınca silinir.</p>
          </section>
          <div aria-live="polite" className="grid gap-4">{summary ? <Result result={summary}/> : <section>{error ? 'Hesaplama için bilgileri kontrol et.' : 'Değerler bekleniyor…'}</section>}</div>
        </div>}
      </div>
    </main>
  </div>
}

createRoot(document.getElementById('root')!).render(<App/>)
