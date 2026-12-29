import { createPortal } from 'react-dom'
import { useEffect, useState } from 'react'
import { CalendarPlus, Pencil } from 'lucide-react'
import { Form, message, request } from './api'
import { Recovery } from './CaseDraft'

type Fields = Record<string, string>
type Row = {
  day: string, values: Fields, fluid: string, method: string | null,
  device: string | null, source: string | null, suitable: boolean
}
type History = { rows: Row[], today: string, composition: Fields | null }
type Props = {
  active: boolean, form: Form, busy: boolean, dirty: boolean, drafts: boolean,
  onBusy: (value: boolean) => void, onDraft: (value: boolean) => void,
  onSaved: (value: Form) => void
}

const tape: Fields = {waist_cm:'Bel', hip_cm:'Kalça', neck_cm:'Boyun', arm_cm:'Üst orta kol', calf_cm:'Baldır'}
const comp: Fields = {fat_pct:'Yağ (%)', fm_kg:'FM (kg)', ffm_kg:'FFM (kg)', smm_kg:'SMM (kg)',
  asm_kg:'ASM (kg)', grip_kg:'Kavrama (kg)', water_l:'TBW (L)', phase_deg:'Faz açısı (°)', frequency_khz:'Frekans (kHz)'}
const metrics: Fields = {
  weight_kg:'Ağırlık (kg)', bmi:'BKİ (kg/m²)', height_cm:'Boy (cm)',
  ...Object.fromEntries(Object.entries(tape).map(([k,v]) => [k,v+' (cm)'])),
  BFP:comp.fat_pct, FM:comp.fm_kg, FFM:comp.ffm_kg, SMM:comp.smm_kg, ASM:comp.asm_kg,
  FMI:'FMI (kg/m²)', FFMI:'FFMI (kg/m²)', ASMI:'ASMI (kg/m²)', Kavrama:comp.grip_kg,
  TBW:comp.water_l, PhA:comp.phase_deg, Frekans:comp.frequency_khz
}
const fluids: Fields = {unknown:'Belirsiz',clear:'Etki yok',edema:'Ödem',ascites:'Asit'}
function display(n: number) {
  if (!Number.isFinite(n)) return '—'
  return n !== 0 && (Math.abs(n) < 0.0001 || Math.abs(n) > 999999)
    ? n.toExponential(3).replace('.', ',') : n.toLocaleString('tr-TR', {maximumFractionDigits:4})
}
const dateText = (day: string) => day.split('-').reverse().join('.')

function Chart({rows, metric}: {rows: Row[], metric: string}) {
  const series = rows.map(r => r.values[metric] == null ? NaN : Number(r.values[metric]))
  const values = series.filter(Number.isFinite)
  if (!values.length) return <p className="muted my-5">Bu ölçüm henüz kaydedilmedi.</p>
  const start = Date.parse(rows[0].day)
  const duration = Date.parse(rows[rows.length-1].day) - start
  const low = Math.min(...values), high = Math.max(...values)
  const ticks = high === low ? [low] : [low, (low + high)/2, high]
  const x = (i: number) => duration ? 96 + 552 * (Date.parse(rows[i].day) - start) / duration : 372
  const y = (v: number) => high === low ? 94 : 160 - 132 * (v-low)/(high-low)
  return <svg className="visit-chart" viewBox="0 0 726 206" role="img" aria-label={metrics[metric]+' · Görüşme tarihleri'}>
    {ticks.map((v,i) => <g key={i}>
      <line x1="88" x2="660" y1={y(v)} y2={y(v)} stroke="var(--border)"/>
      <text x="79" y={y(v)+5} textAnchor="end">{display(v)}</text>
    </g>)}
    {series.map((v,i) => {
      if (!Number.isFinite(v)) return null
      const row = rows[i], prev = rows[i-1]
      const join = Number.isFinite(series[i-1]) && row.fluid === prev.fluid &&
        (metric in tape || ['weight_kg','height_cm','bmi'].includes(metric) ||
          (row.method === prev.method && row.device === prev.device && row.values.Frekans === prev.values.Frekans))
      return <g key={row.day}>
        {join && <line x1={x(i-1)} y1={y(series[i-1])} x2={x(i)} y2={y(v)} stroke="var(--accent)" strokeWidth="2"/>}
        <circle cx={x(i)} cy={y(v)} r="5" fill="var(--accent)">
          <title>{dateText(row.day)} · {display(v)}</title>
        </circle>
      </g>
    })}
    {(duration ? [0,rows.length-1] : [0]).map(i =>
      <text key={i} textAnchor="middle" x={x(i)} y="194">{dateText(rows[i].day)}</text>)}
  </svg>
}

function origin(row: Row, key: string) {
  if (key in tape && !row.suitable) return 'Girdi · uygunluk doğrulanmadı'
  return ['bmi','FMI','FFMI','ASMI'].includes(key) ||
    (['FM','FFM','BFP'].includes(key) && row.source !== key) ? 'Hesap' : 'Girdi'
}

export function FollowUp({active, form, busy, dirty, drafts, onBusy, onDraft, onSaved}: Props) {
  const [report, setReport] = useState<Report>()
  useEffect(() => { if (!active) setReport(undefined) }, [active])
  const [history, setHistory] = useState<History>()
  const [error, setError] = useState('')
  const [metric, setMetric] = useState('weight_kg')
  const [startDay, setStartDay] = useState('')
  const [retry, setRetry] = useState(0)
  const [fields, setFields] = useState<Fields>()
  const {id, revision, patient} = form

  useEffect(() => {
    if (!active || history || !id || !revision) return
    let current = true
    setError('')
    request<History>('followup_list', {client:id, case:revision})
      .then(data => { if (current) setHistory(data) })
      .catch(e => { if (current) setError(message(e)) })
    return () => { current = false }
  }, [active, id, revision, history, retry])

  if (!id || !revision) return <section>Takip için Kayıtlar bölümünden v2 veya v3 danışanını aç. İlk kayıt için Değerlendirme bölümünü kullan.</section>
  if (!history) return error ? <div role="alert">{error}
    <button className="ml-3" onClick={() => setRetry(n => n + 1)}>Tekrar dene</button>
  </div> : <p>Görüşmeler açılıyor…</p>
  const {rows, today, composition} = history
  const visible = startDay ? rows.filter(row => row.day >= startDay) : rows
  const measured = visible.filter(row => row.values[metric] != null)
  const latest = measured[measured.length - 1]
  const last = rows[rows.length-1]
  const correct = fields?.mode === 'correct'
  const visitValues: Fields = {}
  if (fields) {
    for (const key of ['mode','day','age','height_cm','weight_kg','fluid','method','device',...Object.keys(tape),...Object.keys(comp)]) {
      if (fields[key]!=null) visitValues[key] = String(fields[key])
    }
  }

  async function preview() {
    onBusy(true)
    setError('')
    try { setReport(await request<Report>('progress_report', {client:id, case:revision})) }
    catch (e) { setError(message(e)) }
    finally { onBusy(false) }
  }
  if (active && report) return createPortal(
    <ProgressReport data={report} close={() => setReport(undefined)}/>, document.body)

  function begin(mode: string) {
    setError('')
    onDraft(true)
    setFields({mode, age:String(patient.age), height_cm:String(patient.height_cm), fluid:'unknown',
      method:'', day:today, ...(mode === 'correct' ? {
        ...last.values, ...composition, day:last.day, fluid:last.fluid
      } : {})})
  }
  function change(key: string, value: string) {
    setFields(old => ({...old, [key]:value}))
  }
  function numeric(key: string, label: string, required = false) {
    return <label key={key}>{label}<input name={key} required={required} inputMode="decimal" value={fields?.[key] ?? ''}
      onChange={e => change(key, e.target.value.replace(',','.'))}/></label>
  }
  async function save() {
    if (!fields || busy || dirty) return
    const {mode, day, age, height_cm, weight_kg, fluid, method} = fields
    const select = (keys: string[]) => Object.fromEntries(keys.filter(k => fields[k]?.trim()).map(k => [k,fields[k].trim()]))
    const visit = {mode, day, age, height_cm, weight_kg, fluid, measures:select(Object.keys(tape)),
      composition:method ? {method, ...select(['device', ...Object.keys(comp)])} : null}
    const warning = (form.workspace ? ' Eski sürümün yerel vaka, görüşme ve laboratuvar taslakları kaldırılır.' : '') +
      (drafts ? ' Kaydedilmemiş menü ve laboratuvar taslakları temizlenir.' : '') +
      (correct && method ? ' Kompozisyon ölçümlerinin bu görüşmeye ait olduğunu doğrula.' : '')
    if (!window.confirm(day+' tarihli görüşme kaydedilsin mi? Önceki sürümler korunur.'+warning)) return
    onBusy(true)
    setError('')
    try {
      const saved = await request<Form>('followup_save', {client:id, case:revision, visit, confirmed:true})
      onSaved({...form, ...saved})
    } catch (e) { setError(message(e)) }
    finally { onBusy(false) }
  }

  return <div className="grid gap-5 visits">
    <div className="flex flex-wrap items-center justify-between gap-3">
      <div><h1>Danışan takibi</h1><p className="muted">{form.name} · {id.slice(0,8)} · {rows.length} görüşme</p></div>
      {!fields && <div className="flex flex-wrap gap-2">
        <button disabled={dirty || busy} onClick={preview}>Gelişim raporu</button>
        <button disabled={dirty || busy} onClick={() => begin('correct')}><Pencil/>Son görüşmeyi düzelt</button>
        <button className="primary" disabled={dirty || busy || last.day >= today} onClick={() => begin('new')}><CalendarPlus/>Yeni görüşme</button>
      </div>}
    </div>
    {!fields && error && <p role="alert">{error}</p>}
    {form.workspace && <Recovery kind="visit" id={id} revision={revision}
      fields={{values:visitValues}} dirty={!!fields} blocked={busy || dirty}
      restore={({values})=>{setError(''); setFields(values); onDraft(true)}}/>}
    {dirty && <p role="alert">Önce Değerlendirme bölümünde vaka değişikliklerini kaydet. Geçmiş kayıtlı değerleri gösteriyor.</p>}
    {!fields && last.day >= today && <p className="muted">Bugünün görüşmesi kayıtlı. Yeni görüşme için sonraki günü bekle.</p>}
    {fields && <section>
      <h3>{correct ? 'Son görüşmeyi düzelt' : 'Yeni görüşme'}</h3>
      <p className="muted my-3">Yaş ve boyu doğrula. Etiket, cinsiyet ve anamnez korunur. Ölçüm uygunluğu ve klinik karşılaştırma onayları sıfırlanır.</p>
      <form onSubmit={e => {e.preventDefault(); void save()}}>
        <fieldset disabled={busy} className="visit-fields">
          <label>Görüşme tarihi<input type="date" required readOnly={correct} max={today} value={fields.day} onChange={e => change('day',e.target.value)}/></label>
          {numeric('age','Görüşme yaşı',true)}
          {numeric('height_cm','Görüşme boyu (cm)',true)}
          {numeric('weight_kg','Görüşme ağırlığı (kg)',true)}
          <label>Sıvı durumu<select value={fields.fluid} onChange={e => change('fluid',e.target.value)}>
            {Object.entries(fluids).map(([k,v]) => <option key={k} value={k}>{v}</option>)}
          </select></label>
          {Object.keys(tape).map(k => numeric(k, metrics[k]))}
          <label>Kompozisyon yöntemi<select value={fields.method} onChange={e => change('method',e.target.value)}>
            <option value="">Ölçüm yok</option><option>BIA</option><option>DXA</option><option value="other">Diğer</option>
          </select></label>
          {fields.method && <>
            <label>Cihaz modeli<input value={fields.device ?? ''} onChange={e => change('device', e.target.value)}/></label>
            <p className="muted col-span-full">Yağ yüzdesi, FM ve FFM alanlarından en fazla birini gir. Su, faz ve frekans yalnız BIA içindir.</p>
            {Object.entries(comp).map(([k,v]) => numeric(k,v))}
          </>}
        </fieldset>
        {correct && <p className="muted my-3">Boş bırakılan ölçümler yeni sürümden çıkar. Kompozisyonu kaldırmak için Ölçüm yok seç.</p>}
        {error && <p role="alert">{error}</p>}
        <div className="flex gap-2 mt-4">
          <button className="primary" disabled={busy || dirty}>Görüşmeyi kaydet</button>
          <button type="button" disabled={busy} onClick={() => {
            if (window.confirm('Açık görüşme formu kapatılsın mı? Korumalı taslak saklanır.')) {setFields(undefined); onDraft(false); setError('')}
          }}>Vazgeç</button>
        </div>
      </form>
    </section>}
    <section>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3>Ölçüm geçmişi</h3>
        <label>Başlangıç tarihi<select value={startDay} onChange={e => setStartDay(e.target.value)}>
          <option value="">Tüm görüşmeler</option>
          {rows.slice(1).reverse().map(row =>
            <option key={row.day} value={row.day}>{dateText(row.day)}</option>)}
        </select></label>
        <label>Grafikte göster<select value={metric} onChange={e => setMetric(e.target.value)}>
          {Object.entries(metrics).map(([k,v]) => <option key={k} value={k}>{v}</option>)}
        </select></label>
      </div>
      <div role="status" className="my-3">
        <strong>{metrics[metric]} · {measured.length} / {visible.length} görüşmede kayıtlı</strong>
        {latest && <p>Son ölçüm · {dateText(latest.day)} · {display(Number(latest.values[metric]))} · {origin(latest, metric)}</p>}
        {startDay && <p className="muted">Başlangıç tarihi yalnızca bu grafik ve tabloyu sınırlar. Gelişim raporu tüm görüşmeleri içerir.</p>}
      </div>
      <Chart rows={visible} metric={metric}/>
      <p className="muted text-sm mb-4">Her tarihin son kaydı gösterilir. Eksik ölçümler boş kalır. Sıvı durumu, yöntem ve cihazı karşılaştırmadan önce kontrol et.</p>
      <div className="overflow-auto"><table>
        <thead><tr><th>Tarih</th><th>{metrics[metric]}</th><th>Kaynak</th><th>Sıvı</th><th>Yöntem ve cihaz</th></tr></thead>
        <tbody>{[...visible].reverse().map(row => <tr key={row.day}>
          <td>{dateText(row.day)}</td>
          <td>{row.values[metric] == null ? '—' : display(Number(row.values[metric]))}</td>
          <td>{row.values[metric] == null ? '—' : origin(row,metric)}</td>
          <td>{fluids[row.fluid]}</td><td>{[row.method, row.device].filter(Boolean).join(' · ') || '—'}</td>
        </tr>)}</tbody>
      </table></div>
    </section>
  </div>
}

type Link = {visit:string, revision:number, date:string}
type Report = {
  name:string, client:string, workspace:boolean, rows:(Row & {revision:number})[],
  plans:(Link & {title:string, version:number,
    nutrients:{name:string, code:string, unit:string, value:string|null, gaps:number[]}[],
    targets:{code:string, low:string, high:string, unit:string, status:string,
      difference:string|null, percent:string|null}[]})[],
  labs:(Link & {test:string, value:string, unit:string, reference:string, lab:string, sample:string, note:string})[]
}

export function ClientOverview({form, unsaved, navigate}:{
  form:Form, unsaved:boolean, navigate:(view:string)=>void
}) {
  const {id, revision} = form
  const [data, setData] = useState<Report>()
  const [error, setError] = useState('')
  const [attempt, retry] = useState(0)
  const [preview, setPreview] = useState(false)
  useEffect(() => {
    if (!id || !revision) return
    let current = true
    request<Report>('progress_report', {client:id, case:revision}).then(result => {
      if (current) setData(result)
    }).catch(e => { if (current) setError(message(e)) })
    return () => { current = false }
  }, [id, revision, attempt])

  if (preview && data) return createPortal(
    <ProgressReport data={data} close={()=>setPreview(false)} back="Genel bakışa dön"/>, document.body)
  const recent = data?.rows.slice(-6) ?? []
  const last = recent[recent.length-1]
  const plan = data?.plans[data.plans.length-1]
  const lab = data?.labs[data.labs.length-1]
  return <div className="content grid gap-5 visits">
    <div className="flex flex-wrap items-center justify-between gap-3">
      <h1>Genel bakış</h1>
      {data && <button className="primary" disabled={unsaved} onClick={()=>setPreview(true)}>Gelişim raporu</button>}
    </div>
    {unsaved && <p role="status">Yalnız kaydedilmiş bilgiler gösterilir. Rapor için açık taslakları kaydet veya kapat.</p>}
    {!id || !revision ? <section className="grid gap-4">
      <p>Görüşme geçmişi için Kayıtlar bölümünden v2 veya v3 danışanını aç. Yeni vakayı Değerlendirme bölümünde kaydet.</p>
      <button onClick={()=>navigate('Vaka değerlendirmesi')}>Değerlendirmeye git</button>
    </section> : error ? <section role="alert">{error}
      <button onClick={()=>{setError(''); retry(n=>n+1)}}>Tekrar dene</button>
    </section> : !data ? <p role="status">Danışan dosyası açılıyor…</p> : <>
      <section className="grid gap-3">
        <div className="flex flex-wrap justify-between items-center gap-3">
          <div className="min-w-0 break-all"><h2>{data.name}</h2>
            <p className="muted">{data.rows.length} görüşme · Son görüşme {dateText(last.day)}</p>
          </div>
          <button onClick={()=>navigate('Vaka değerlendirmesi')}>Vakayı incele</button>
        </div>
        <strong>Ağırlık · {last.values.weight_kg == null ? 'Ölçüm yok' : display(Number(last.values.weight_kg))+' kg'}</strong>
        {recent.length > 1 && <>
          <p className="muted">Son {recent.length} görüşme · Sıvı durumu değiştiğinde çizgi kesilir.</p>
          <Chart rows={recent} metric="weight_kg"/>
        </>}
        <button onClick={()=>navigate('Danışan takibi')}>Ölçümler ve görüşmeler</button>
      </section>
      {!data.workspace && <p>Plan ve laboratuvar geçmişi v3 dosyalarında kullanılabilir.</p>}
      <div className="grid gap-4 md:grid-cols-2">
        <section className="flex flex-col gap-3">
          <h2>Günlük planlar{data.workspace && ' · '+data.plans.length}</h2>
          {data.workspace && <p className="break-words">{plan ? dateText(plan.date)+' · '+plan.title : 'Kayıtlı plan yok.'}</p>}
          <button className="mt-auto" onClick={()=>navigate('Menü editörü')}>Menü editörüne git</button>
        </section>
        <section className="flex flex-col gap-3">
          <h2>Laboratuvar{data.workspace && ' · '+data.labs.length+' sonuç'}</h2>
          {data.workspace && <p>{lab ? 'Son sonuç tarihi · '+dateText(lab.date) : 'Kayıtlı sonuç yok.'}</p>}
          <button className="mt-auto" onClick={()=>navigate('Laboratuvar')}>Laboratuvara git</button>
        </section>
      </div>
    </>}
  </div>
}

function ProgressReport({data, close, back='Takibe dön'}:{data:Report, close:()=>void, back?:string}) {
  const {rows, plans, labs} = data
  useEffect(() => {
    const root = document.getElementById('root')!
    root.inert = true
    return () => { root.inert = false }
  }, [])
  const link = (item:Link) => dateText(item.visit)+' görüşmesi · vaka sürümü '+item.revision
  const sections = [
    ['visits','Görüşmeler'], ['charts','Grafikler'],
    ...(data.workspace ? [['plans','Planlar'],['labs','Laboratuvar']] : [])
  ]
  return <div className="progress-report visits" role="dialog" aria-modal="true" aria-label="Gelişim raporu"
      onKeyDown={e => {if (e.key === 'Escape') close()}}>
    <article>
      <div className="report-tools print:hidden">
        <button autoFocus onClick={close}>{back}</button>
        <nav aria-label="Rapor bölümleri">
          {sections.map(([id,label]) => <button key={id} onClick={() => {
            const heading = document.getElementById('report-'+id)
            heading?.focus({preventScroll:true})
            heading?.scrollIntoView({block:'start'})
          }}>{label}</button>)}
        </nav>
        <button className="primary" onClick={() => window.print()}>Yazdır / PDF kaydet</button>
      </div>
      <div className="report-heading">
        <h1>NutriCore · Gelişim raporu</h1>
        <p><strong>{data.name}</strong> · {data.client.slice(0,8)} · {rows.length} görüşme</p>
        {rows.length > 0 && <p>Görüşme dönemi · {dateText(rows[0].day)}
          {rows.length > 1 && ' – '+dateText(rows[rows.length-1].day)}</p>}
        {data.workspace && <p>{plans.length} günlük plan · {labs.length} laboratuvar sonucu</p>}
      </div>
      <p className="muted">Eğitim ve karar desteği içindir. Tanı koymaz. Yalnız kayıtlı verileri içerir.</p>
      <h2 id="report-visits" tabIndex={-1}>Görüşmeler</h2>
      {rows.map(r => <div className="report-entry" key={r.day}>
        <strong>{dateText(r.day)} · vaka sürümü {r.revision}</strong>
        <p>{[fluids[r.fluid],r.method,r.device].filter(Boolean).join(' · ')}</p>
        <p>{Object.keys(metrics).filter(k => r.values[k] != null).map(k =>
          metrics[k]+' '+display(Number(r.values[k]))+' ('+origin(r,k)+')').join(' · ')}</p>
      </div>)}
      <h2 id="report-charts" tabIndex={-1}>Ölçüm grafikleri</h2>
      <p>Eksik ölçümler boş bırakılır. Sıvı durumunu, yöntemi ve cihazı karşılaştırmadan önce kontrol et.</p>
      {Object.keys(metrics).filter(k => rows.some(r => r.values[k] != null)).map(k =>
        <figure key={k}><figcaption>{metrics[k]}</figcaption><Chart rows={rows} metric={k}/></figure>)}
      {!data.workspace ? <p>Plan ve laboratuvar arşivi için v3 gerekir.</p> : <>
        <h2 id="report-plans" tabIndex={-1}>Beslenme planları · son sürümler</h2>
        {plans.some(p => p.targets.length > 0) && <p className="muted">
          Karşılaştırma, plan kaydedildiğindeki hedeflere dayanır. Fark aralık içinde sıfırdır,
          dışında en yakın sınıra göre hesaplanır. Yüzde yalnız pozitif tek değerli hedeflerde gösterilir.
        </p>}
        {!plans.length && <p>Kayıtlı günlük plan yok.</p>}
        {plans.map((p,i) => <div className="report-entry" key={i}>
          <strong>{dateText(p.date)} · {p.title} · plan sürümü {p.version}</strong>
          <p>{link(p)}</p>
          <table><thead><tr><th>Besin ögesi</th><th>Toplam</th><th>Kayıtlı hedef</th>{p.targets.length > 0 && <th>Hedefe göre</th>}</tr></thead>
            <tbody>{p.nutrients.filter(n => ['energy','protein','fat','carb_total'].includes(n.code) ||
              p.targets.some(t => t.code === n.code)).map(n => {
              const t = p.targets.find(t => t.code === n.code)
              return <tr key={n.code}><td>{n.name}</td>
                <td>{n.value == null ? '—' : (n.gaps.length ? 'Kısmi ≥ ' : '')+n.value.replace('.',',')+' '+n.unit}</td>
                <td>{t ? (t.low === t.high ? t.low : t.low+'–'+t.high).replaceAll('.',',')+' '+t.unit : '—'}</td>
                {p.targets.length > 0 && <td>{t ? <>
                  {t.status}
                  {t.difference != null && <span> · {t.difference.replace('.',',')} {t.unit}</span>}
                  {t.percent != null && <span> · %{display(Number(t.percent))}</span>}
                </> : '—'}</td>}</tr>
            })}</tbody></table>
        </div>)}
        <h2 id="report-labs" tabIndex={-1}>Laboratuvar sonuçları</h2>
        {labs.length ? <p>{labs[0].note}</p> : <p>Kayıtlı sonuç yok.</p>}
        {labs.map((l,i) => <div className="report-entry" key={i}>
          <strong>{dateText(l.date)} · {l.test} · {l.value} {l.unit}</strong>
          <p>Referans {l.reference} {l.unit} · {l.lab} · {l.sample}</p>
          <p>{link(l)}</p>
        </div>)}
      </>}
    </article>
  </div>
}
