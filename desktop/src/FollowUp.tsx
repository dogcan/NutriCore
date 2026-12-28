import { useEffect, useState } from 'react'
import { CalendarPlus, Pencil } from 'lucide-react'
import { Form, message, request } from './api'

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
  const series = rows.map(r => Number(r.values[metric]))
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
  const [history, setHistory] = useState<History>()
  const [error, setError] = useState('')
  const [metric, setMetric] = useState('weight_kg')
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
  }, [active, id, revision, history])

  if (!id || !revision) return <section>Takip için Kayıtlar bölümünden v2 veya v3 danışanını aç. İlk kayıt için Değerlendirme bölümünü kullan.</section>
  if (!history) return error ? <p role="alert">{error}</p> : <p>Görüşmeler açılıyor…</p>
  const {rows, today, composition} = history
  const last = rows[rows.length-1]
  const correct = fields?.mode === 'correct'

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
    const warning = (drafts ? ' Kaydedilmemiş menü ve laboratuvar taslakları temizlenir.' : '') +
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
        <button disabled={dirty || busy} onClick={() => begin('correct')}><Pencil/>Son görüşmeyi düzelt</button>
        <button className="primary" disabled={dirty || busy || last.day >= today} onClick={() => begin('new')}><CalendarPlus/>Yeni görüşme</button>
      </div>}
    </div>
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
            if (window.confirm('Görüşme taslağı silinsin mi?')) {setFields(undefined); onDraft(false); setError('')}
          }}>Vazgeç</button>
        </div>
      </form>
    </section>}
    <section>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3>Ölçüm geçmişi</h3>
        <label>Grafikte göster<select value={metric} onChange={e => setMetric(e.target.value)}>
          {Object.entries(metrics).map(([k,v]) => <option key={k} value={k}>{v}</option>)}
        </select></label>
      </div>
      <Chart rows={rows} metric={metric}/>
      <p className="muted text-sm mb-4">Her tarihin son kaydı gösterilir. Eksik ölçümler boş kalır. Sıvı durumu, yöntem ve cihazı karşılaştırmadan önce kontrol et.</p>
      <div className="overflow-auto"><table>
        <thead><tr><th>Tarih</th><th>{metrics[metric]}</th><th>Kaynak</th><th>Sıvı</th><th>Yöntem ve cihaz</th></tr></thead>
        <tbody>{[...rows].reverse().map(row => <tr key={row.day}>
          <td>{dateText(row.day)}</td>
          <td>{row.values[metric] == null ? '—' : display(Number(row.values[metric]))}</td>
          <td>{row.values[metric] == null ? '—' : origin(row,metric)}</td>
          <td>{fluids[row.fluid]}</td><td>{[row.method, row.device].filter(Boolean).join(' · ') || '—'}</td>
        </tr>)}</tbody>
      </table></div>
    </section>
  </div>
}
