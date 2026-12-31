import { useEffect, useMemo, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { CaseDraft } from './CaseDraft'
import { ChartLine, Utensils, Activity, ArrowRight, BookOpen, Check, ChevronRight, ClipboardList, Database, FlaskConical, FolderOpen, Leaf, Moon, Plus, Save, Sun, UserRound } from 'lucide-react'
import { OwnerContext, example, Form, message, request, Summary } from './api'
import { FollowUp, ClientOverview } from './FollowUp'
import { Backups } from './Backups'
import { ShieldCheck } from 'lucide-react'
import { Laboratory } from './Laboratory'
import { Editor } from './Editor'
import { useCloseGuard } from './closeGuard'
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

const pageSize = 50
const normalizeRecord = (value:string) => value.normalize('NFC').toLocaleLowerCase('tr-TR')

function RecordList({records, current, open}: {
  records: Form[], current?: string, open: (record: Form) => void
}) {
  const [query, setQuery] = useState('')
  const [page,setPage] = useState(0)
  const labels = useMemo(()=>records.map(record=>
    normalizeRecord([record.name, record.day, record.id?.slice(0,8)].join(' '))),[records])
  const matches = useMemo(()=>{
    if (!query.trim()) return records
    const terms = normalizeRecord(query.trim()).split(/\s+/)
    return records.filter((_,index)=>terms.every(term=>labels[index].includes(term)))
  },[records,labels,query])
  const lastPage = Math.max(0,Math.ceil(matches.length/pageSize)-1)
  const start = Math.min(page,lastPage)*pageSize
  function search(value:string) {
    setQuery(value)
    setPage(0)
  }
  return <>
    <div className="flex items-center gap-3 mb-3">
      <input type="search" autoComplete="off" spellCheck={false} className="min-w-0 flex-1"
        aria-label="Kayıtlarda ara" placeholder="Vaka etiketi, tarih veya kısa kimlik"
        value={query} onChange={event => search(event.target.value)}/>
      {query && <button onClick={() => search('')}>Aramayı temizle</button>}
    </div>
    <p role="status" className="muted mb-3">{matches.length
      ? matches.length + ' / ' + records.length + ' kayıt'
      : 'Eşleşen kayıt yok. Aramayı değiştir veya temizle.'}</p>
    {lastPage>0 && <nav className="flex flex-wrap items-center justify-between gap-2 mb-3" aria-label="Kayıt sayfaları">
      <button disabled={start===0} onClick={()=>setPage(start/pageSize-1)}>Önceki sayfa</button>
      <span aria-live="polite">{start+1}–{Math.min(start+pageSize,matches.length)} / {matches.length}</span>
      <button disabled={page>=lastPage} onClick={()=>setPage(page+1)}>Sonraki sayfa</button>
    </nav>}
    {matches.slice(start,start+pageSize).map(item => <button className="record" key={item.id} onClick={() => open(item)}>
      <UserRound/>{item.name}
      {item.hasDraft && <strong className="text-sm">Vaka taslağı var</strong>}
      {item.visitDraft && <strong className="text-sm">Görüşme taslağı var</strong>}
      {item.labDraft && <strong className="text-sm">Laboratuvar taslağı var</strong>}
      {current && item.id === current && <strong className="text-sm">Açık danışan</strong>}
      <span className="ml-auto muted">{item.day} · {item.id?.slice(0,8)}</span><ChevronRight/>
    </button>)}
  </>
}

function App() {
  const [dark, setDark] = useState(false)
  const [view, setView] = useState('Vaka değerlendirmesi')
  const [form, setForm] = useState<Form>(example)
  const [summary, setSummary] = useState<Summary>()
  const [error, setError] = useState('')
  const [listError, setListError] = useState('')
  type Listing = {records: Form[], unreadable: number}
  const [listing, setListing] = useState<Listing>()
  const records = listing?.records
  const listRequest = useRef(0)
  const [saved, setSaved] = useState<boolean | 'copy'>(false)
  const [busy, setBusy] = useState(false)
  const [warning, setWarning] = useState('')
  useEffect(() => {
    function warn(event:Event) { setWarning((event as CustomEvent<string>).detail) }
    window.addEventListener('backup-warning', warn)
    return () => window.removeEventListener('backup-warning', warn)
  }, [])
  const [workspace, setWorkspace] = useState(0)
  const [planDirty, setPlanDirty] = useState(false)
  const [labDirty, setLabDirty] = useState(false)
  const [dirty, setDirty] = useState(false)
  const [visitDirty, setVisitDirty] = useState(false)
  const unsaved = dirty || planDirty || labDirty || visitDirty
  const guard = useCloseGuard(unsaved)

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
    if (busy) return
    if (unsaved && !window.confirm('Vaka değişince kaydedilmemiş düzenlemeler silinir. Korumalı taslaklar saklanır. Devam edilsin mi?')) return
    setWorkspace(value => value + 1)
    setVisitDirty(false)
    setPlanDirty(false)
    setLabDirty(false)
    setSummary(undefined)
    setError('')
    setForm({...record})
    setSaved(false)
    setDirty(false)
    setView('Vaka değerlendirmesi')
  }

  function visitSaved(record: Form) {
    setWorkspace(value => value + 1)
    setForm(record)
    setSummary(undefined)
    setVisitDirty(false)
    setPlanDirty(false)
    setLabDirty(false)
    setSaved(true)
  }

  function edit(update: Partial<Form>) {
    setForm({...form, ...update})
    setSaved(false)
    setDirty(true)
  }

  async function list() {
    const token = ++listRequest.current
    setView('Kayıtlar')
    setListing(undefined)
    setListError('')
    try {
      const result = await request<Listing | Form[]>('list', {includeStatus:true})
      if (token === listRequest.current) {
        setListing(Array.isArray(result) ? {records:result, unreadable:0} : result)
      }
    } catch (e) {
      if (token === listRequest.current) setListError(message(e))
    }
  }

  async function save(update = false) {
    const question = update
      ? 'Aynı danışana yeni vaka sürümü eklensin mi? Önceki sürümler korunur. Eski sürümün yerel vaka, görüşme ve laboratuvar taslakları kaldırılır.'
      : 'Yalnız vaka ayrı kopya olarak kaydedilsin mi?'
    if (!window.confirm(question + ' Menü ve laboratuvar kaydedilmez. Ölçümler değiştiyse eski kompozisyon aktarılmaz.')) return
    setBusy(true)
    try {
      const data = await request<Pick<Form, 'id' | 'day' | 'revision' | 'workspace'>>(update ? 'update' : 'save', {form, confirmed: true})
      if (update || !form.id) setForm({...form, ...data})
      const copied = Boolean(form.id && !update)
      setSaved(copied ? 'copy' : true)
      setDirty(Boolean(copied && form.revision && dirty))
      setError('')
    } catch (e) { setError(message(e)) }
    finally { setBusy(false) }
  }

  if (guard === 'waiting') return <p role="status">Çalışma alanı açılıyor…</p>
  if (guard === 'failed') return <p role="alert">Kapanış koruması başlatılamadı. NutriCore uygulamasını yeniden başlat.</p>

  return <div className="shell" data-dark={dark}>
    <aside>
      <div className="brand"><Leaf size={30}/> NutriCore</div>
      <div className="caption">Çalışma alanı</div>
      <button aria-current={view === 'Genel bakış'} disabled={busy} onClick={() => setView('Genel bakış')}><UserRound/>Genel bakış</button>
      <button aria-current={view === 'Vaka değerlendirmesi'} disabled={busy} onClick={() => setView('Vaka değerlendirmesi')}><ClipboardList/>Değerlendirme</button>
      <button aria-current={view === 'Kayıtlar'} disabled={busy} onClick={list}><FolderOpen/>Kayıtlar</button>
      <button aria-current={view === 'Danışan takibi'} disabled={busy} onClick={() => setView('Danışan takibi')}><ChartLine/>Danışan takibi</button>
      <button aria-current={view === 'Menü editörü'} disabled={busy} onClick={() => setView('Menü editörü')}><Utensils/>Menü editörü</button>
      <button aria-current={view === 'Laboratuvar'} disabled={busy} onClick={() => setView('Laboratuvar')}><FlaskConical/>Laboratuvar</button>
      <button aria-current={view === 'Yedekler'} disabled={busy} onClick={() => setView('Yedekler')}><ShieldCheck/>Yedekler</button>
      <div className="mt-auto px-3 py-5 flex items-center gap-2 text-xs"><Database size={15}/> Yerel çalışma · v0.9.0</div>
    </aside>
    <main>
      <header>
        <span className="flex gap-2 items-center muted"><FlaskConical size={17}/> Eğitim modu · Yalnız kurgusal vakalar</span>
        <button className="quiet" onClick={() => setDark(!dark)}>{dark ? <Sun/> : <Moon/>}{dark ? 'Açık tema' : 'Koyu tema'}</button>
      </header>
      {form.id && <div className="flex flex-wrap items-center gap-3 px-[4.5%] py-2 text-sm">
        <UserRound size={16}/><strong className="min-w-0 break-all">{form.name}</strong>
        <span className="muted">{form.id.slice(0,8)} · {form.workspace ? 'v3' : form.revision ? 'v2' : 'v1'}</span>
        {unsaved && <span className="ml-auto">Kaydedilmemiş değişiklikler</span>}
      </div>}
      {warning && <div className="backup-warning" role="alert">{warning}
        <button onClick={() => setWarning('')}>Uyarıyı kapat</button>
      </div>}
      {view === 'Yedekler' && <Backups busy={busy} onBusy={setBusy} unsaved={unsaved}/>}
      <OwnerContext.Provider value={form.workspace && form.id && form.revision
        ? {client:form.id,case:form.revision,name:form.name,blocked:dirty || busy} : undefined}>
      <div key={workspace}>
        {view === 'Genel bakış' && <ClientOverview key={form.id+':'+form.revision}
          form={form} unsaved={unsaved} navigate={setView}/>}
        <div hidden={view !== 'Danışan takibi'} className="content">
          <FollowUp key={form.revision} active={view === 'Danışan takibi'} form={form}
            busy={busy} dirty={dirty} drafts={planDirty || labDirty} onBusy={setBusy}
            onDraft={setVisitDirty} onSaved={visitSaved}/>
        </div>
        <div hidden={view !== 'Menü editörü'} className="content">
          <Editor active={view === 'Menü editörü'} onDirty={setPlanDirty} onBusy={setBusy}/>
        </div>
        <div hidden={view !== 'Laboratuvar'} className="content"><Laboratory onDirty={setLabDirty}/></div>
      </div>
      </OwnerContext.Provider>
      {form.workspace && form.id && form.revision && <div hidden={view!=='Vaka değerlendirmesi'} className="px-[4.5%] mt-4">
        <CaseDraft key={workspace+':'+form.id+':'+form.revision} form={form} dirty={dirty}
          blocked={busy || visitDirty} restore={edit}/>
      </div>}
      <div hidden={view !== 'Kayıtlar' && view !== 'Vaka değerlendirmesi'} className="content">
        <div className="flex justify-between items-center mb-6">
          <h1>{view}</h1>
          <button disabled={busy} onClick={() => open({name:'', patient:{age:'',gender:'unknown',height_cm:'',weight_kg:''}})}><Plus/>Yeni vaka</button>
        </div>
        {view === 'Kayıtlar' ? listError && <div role="alert">{listError} <button onClick={list}>Tekrar dene</button></div> : error && <div role="alert">{error}</div>}
        {view === 'Kayıtlar' ? <section>
          {unsaved && <div className="mb-5">
            <h3>Kaydedilmemiş taslaklar</h3>
            <p className="muted my-2">{form.name || 'Yeni vaka'}{form.id && ' · ' + form.id.slice(0,8)}</p>
            <div className="flex flex-wrap gap-2">
              {dirty && <button onClick={() => setView('Vaka değerlendirmesi')}>Vaka taslağına dön</button>}
              {visitDirty && <button onClick={() => setView('Danışan takibi')}>Görüşme taslağına dön</button>}
              {planDirty && <button onClick={() => setView('Menü editörü')}>Menü taslağına dön</button>}
              {labDirty && <button onClick={() => setView('Laboratuvar')}>Laboratuvar taslağına dön</button>}
            </div>
          </div>}
          <h3 className="mb-4">Bu profilde açılabilen kopyalar</h3>
          {!records && !listError && 'Yükleniyor…'}
          {listing && listing.unreadable > 0 && <div role="alert" className="mb-3">
            {listing.unreadable} kayıt açılamadı. Yedekler bölümünden mevcut yedekleri kontrol et.
            <button onClick={list}>Listeyi yenile</button>
          </div>}
          {records?.length === 0 && !listing?.unreadable && 'Henüz açılabilir kayıt yok.'}
          {records && records.length > 0 && <RecordList records={records} current={form.id} open={open}/>}
          <p className="muted mt-5">Tam yedekler için Yedekler ekranını, tek vaka yedeği ve silme için konsolda Menü 37’yi kullan.</p>
        </section> : <div className="columns">
          <section>
            <h3 className="flex gap-2 items-center"><UserRound size={20}/> Vaka bilgileri</h3>
            <p className="mt-2 muted">{form.id && form.day ? 'Görüşme · ' + form.day : 'İsim yerine kurgusal bir etiket kullan.'}</p>
            {visitDirty && <p className="muted">Düzenlemeye devam etmek için Danışan takibi bölümündeki taslağı kaydet veya kapat.</p>}
            <fieldset disabled={busy || visitDirty} className="grid grid-cols-2 gap-5 my-7">
              {!form.id && <label className="col-span-2">İlk görüşme tarihi (boşsa bugün)<input type="date" value={form.day ?? ''} onChange={e => edit({day:e.target.value})}/></label>}
              <label className="col-span-2">Vaka etiketi<input value={form.name} maxLength={60} placeholder="Örn. Vaka 02" onChange={e => edit({name:e.target.value})}/></label>
              <label>Yaş<input inputMode="numeric" value={form.patient.age} onChange={e => edit({patient:{...form.patient,age:e.target.value}})}/></label>
              <label>Cinsiyet<select value={form.patient.gender} onChange={e => edit({patient:{...form.patient,gender:e.target.value}})}>
                <option value="unknown">Belirsiz</option><option value="female">Kadın</option><option value="male">Erkek</option>
              </select></label>
              {(['height_cm','weight_kg'] as const).map(key => <label key={key}>{key==='height_cm'?'Boy (cm)':'Ağırlık (kg)'}
                <input inputMode="decimal" value={form.patient[key]} onChange={e => edit({patient:{...form.patient,[key]:e.target.value.replace(',','.')}})}/>
              </label>)}
            </fieldset>
            <button className="primary w-full" disabled={!summary || busy || visitDirty || !!saved} onClick={() => save()}>{saved ? <><Check/>{saved === 'copy' ? 'Ayrı kopya kaydedildi' : 'Kaydedildi'}</> : <><Save/>Kopya kaydet</>}</button>
            {saved === 'copy' && <p role="status">Açık danışanın asıl kaydı değişmedi.</p>}
            {form.revision && <button disabled={!summary || busy || visitDirty || !dirty} className="mt-3 w-full" onClick={() => save(true)}>Vakayı güncelle</button>}
            <button disabled={busy} className="quiet mt-3 w-full" onClick={() => open(example)}>Örnek vakayı aç<ArrowRight/></button>
            <p className="muted mt-5 text-xs">Vaka otomatik kaydedilmez. Korunmayan değişiklikler uygulama kapanınca silinir.</p>
          </section>
          <div aria-live="polite" className="grid gap-4">{summary ? <Result result={summary}/> : <section>{error ? 'Hesaplama için bilgileri kontrol et.' : 'Değerler bekleniyor…'}</section>}</div>
        </div>}
      </div>
    </main>
  </div>
}

createRoot(document.getElementById('root')!).render(<App/>)
