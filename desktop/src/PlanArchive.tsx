import { useEffect, useRef, useState } from 'react'
import type { Meal } from './Editor'
import { message, request, type Owner } from './api'
import { ArchivedWeek } from './ArchivedWeek'

type Info = {
  id:string, series:string, version:number, title:string, date:string, note:string,
  created:string, kind:'plan'|'meal'|'draft', source?:string, case:string, week?:string
}
type Change = {
  meal:string, at:string, occurrence:number, food:string, fdc:string|null,
  recipe:number|null, revision:number|null, before:string|null, after:string|null
}

function Changes({owner, selected}:{owner:Owner, selected:Info}) {
  const [rows,setRows] = useState<Change[]>()
  const [error,setError] = useState('')
  useEffect(()=>{
    let active = true
    request<Change[]>('plan_changes',{...owner,id:selected.id})
      .then(data=>{if(active) setRows(data)})
      .catch(e=>{if(active) setError(message(e))})
    return ()=>{active=false}
  },[owner.client,owner.case,selected.id])

  if (error) return <p role="alert">{error}</p>
  if (!rows) return <p role="status">Sürümler karşılaştırılıyor…</p>
  const added = rows.filter(row => row.before == null).length
  const removed = rows.filter(row => row.after == null).length
  return <div className="mt-4 text-sm" aria-live="polite">
    <h4 className="font-semibold">{selected.title} · v{selected.version-1} → v{selected.version}</h4>
    {!rows.length && <p>Öğünlerde besin veya gramaj değişikliği yok.</p>}
    {rows.length > 0 && <p className="muted my-2">
      {added} satır eklendi · {removed} satır çıkarıldı · {rows.length-added-removed} satırda gramaj değişti
    </p>}
    {rows.map((r,i)=><div key={i} className="nutrient wrap-anywhere">
      <span>{r.meal} {r.at}{r.occurrence>1 && ' ('+r.occurrence+')'} · {r.food}
        {r.fdc && ' · FDC '+r.fdc}{r.recipe != null && ' · Tarif '+r.recipe+' v'+r.revision}</span>
      <strong className="block">{r.before == null ? 'Eklendi' : r.after == null ? 'Çıkarıldı' : 'Gramaj değişti'}
        {' · '}{[r.before,r.after].filter(g=>g!=null).map(g=>g!.replace('.',',')+' g').join(' → ')}</strong>
    </div>)}
  </div>
}

type Opened = Info & {meals:Meal[]}
type Props = {
  owner:Owner, meals:Meal[], load:(rows:Meal[], dirty:boolean, source?:string)=>void, onEdit:()=>void, busy:boolean, lock:(busy:boolean)=>void
  date:string, setDate:(value:string)=>void, auto:boolean, setAuto:(value:boolean)=>void, archiveVersion:number
}
const titles = {plan:'Plan',meal:'Öğün',draft:'Taslak'}
const today = () => new Date().toLocaleDateString('sv-SE')

export function PlanArchive({owner, meals, load, onEdit, busy, lock, date, setDate, auto, setAuto, archiveVersion}:Props) {
  const [title,setTitle] = useState('Günlük plan')
  const [note,setNote] = useState('')
  const [list,setList] = useState<Info[]>([])
  const [showChanges,setShowChanges] = useState(false)
  const [selection,setSelection] = useState('')
  const [query,setQuery] = useState('')
  const [filter,setFilter] = useState('all')
  const [opened,setOpened] = useState<Info>()
  const [error,setError] = useState('')
  const [status,setStatus] = useState('')
  const [writing,setWriting] = useState(false)
  const lastAuto = useRef<string | undefined>(undefined)
  const lastSave = useRef<string | undefined>(undefined)
  const signature = JSON.stringify([date,title,note,meals,owner.case])
  const [refresh,setRefresh] = useState(0)
  const newest = new Map<string,Info>()
  for (const item of list) {
    if (item.kind !== 'plan') continue
    const previous = newest.get(item.series)
    if (!previous || previous.version < item.version) newest.set(item.series,item)
  }
  const normalize = (text:string) => text.normalize('NFC').toLocaleLowerCase('tr-TR')
  const terms = normalize(query.trim()).split(/\s+/)
  const visible = list.filter(item => {
    if (filter === 'week' ? item.week!==item.id : filter === 'latest' ? newest.get(item.series) !== item :
        filter !== 'all' && item.kind !== filter) return false
    const text = normalize([item.title,item.date,item.note,item.series.slice(0,8),'v'+item.version].join(' '))
    return terms.every(term => text.includes(term))
  })
  const selected = visible.find(x=>x.id===selection)
  const latest = selected && newest.get(selected.series)
  const base = opened?.kind==='draft' ? list.find(x=>x.id===opened.source) : opened
  const filled = meals.filter(m=>m.lines.length)
  const disabled = owner.blocked || busy || writing

  function filterArchive(text:string, kind:string) {
    setQuery(text)
    setFilter(kind)
    setSelection('')
    setShowChanges(false)
  }

  useEffect(()=>{
    let active = true
    request<Info[]>('plan_list',owner).then(rows=>{
      if (active) setList(rows)
    }).catch(e=>{if (active) setError(message(e))})
    return ()=>{active=false}
  },[owner.client,owner.case,refresh,archiveVersion])

  function payload(draft:boolean) {
    return {...owner,date,title,note,source:base?.id,meals:draft ? meals : filled,confirmed:true}
  }

  useEffect(()=>{
    if (!auto || disabled || !meals.length || lastSave.current===signature) return
    setStatus('Son düzenlemeler henüz korunmadı.')
    const timer = setTimeout(async ()=>{
      setWriting(true)
      try {
        const result = await request<Opened>('plan_save',{...payload(true),kind:'draft',clearDraft:lastAuto.current})
        lastSave.current=signature
        lastAuto.current=result.id
        setStatus('Korumalı taslak kaydedildi.')
        setRefresh(n=>n+1)
      } catch(e) {
        setError(message(e))
        setAuto(false)
      } finally {setWriting(false)}
    },1400)
    return ()=>clearTimeout(timer)
  },[auto,disabled,signature])

  async function run(mode:'refresh'|'open'|'template'|'restore'|'plan'|'draft'|'revise', recordId=selection) {
    if (disabled) return
    const questions = {
      template:'Açık menü ve bağlı formlar değişecek. Seçilen öğünler kayıtlı besin değerleriyle bugüne kopyalansın mı? Eski hedefler ve not aktarılmaz. Otomatik taslak kapanır.',
      refresh:'Seçilen planı güncel katalogla yeniden hesaplayıp taslağa al? Kaydedilmiş plan korunur.',
      open:'Düzenleyicideki plan ve bağlı formlar seçilen kayıtla değişsin mi?',
      restore:'Seçili eski sürüm yeni sürüm olarak kaydedilip açık planın yerine açılsın mı?',
      plan:'Dolu öğünler ayrı bir plan olarak kaydedilsin mi?',
      draft:'Boş öğünler dahil tüm öğünler kurtarma taslağı olarak saklansın mı?',
      revise:'Bu plana yeni sürüm eklensin mi?'
    }
    const notice = mode==='draft' ? ' Bağlı örnek formlar sıfırlanır.' : ['plan','revise'].includes(mode)
      ? ' Kayıttan sonra yalnız dolu öğünler açılır. Bağlı örnek formlar sıfırlanır.' : ''
    if (!window.confirm(questions[mode] + notice)) return
    lock(true)
    setError('')
    setStatus('')
    try {
      let result:Opened
      if (mode==='open' || mode==='restore' || mode==='refresh' || mode==='template') {
        result=await request<Opened>(mode==='restore'?'plan_restore':'plan_open',
          {...owner,id:recordId,refresh:mode==='refresh',base:latest?.id,confirmed:true})
      } else {
        result=await request<Opened>('plan_save',{...payload(mode==='draft'),kind:mode==='draft'?'draft':'plan',
          base:mode==='revise'?base?.id:undefined,
          clearDraft:opened?.kind==='draft'?opened.id:lastAuto.current})
      }
      setAuto(false)
      lastAuto.current=undefined
      setShowChanges(false)
      if (mode==='template') {
        setOpened(undefined)
        setSelection('')
        setTitle('Günlük plan')
        setDate(today())
        setNote('')
        load(result.meals,true)
        setStatus('Şablon uygulandı. Kayıtlı besin değerleri kullanıldı. Yeni plan henüz kaydedilmedi.')
        return
      }
      setOpened(result)
      setQuery('')
      setFilter('all')
      setSelection(result.id)
      setTitle(result.title)
      setDate(result.date)
      setNote(result.note)
      setStatus(mode==='refresh'?'Güncel katalogla hesaplanan taslak açıldı.':mode==='open'?'Kayıt açıldı.':'Kaydedildi.')
      setRefresh(n=>n+1)
      load(result.meals, mode==='refresh', result.id)
    } catch(e) {setError(message(e))}
    finally {lock(false)}
  }

  return <section className="mb-5">
    <h3>{owner.name} · Plan arşivi</h3>
    <p className="muted text-sm mt-2">{opened ? titles[opened.kind]+' · '+opened.series.slice(0,8)+' · v'+opened.version : 'Yeni plan'}
      {opened && opened.case!==owner.case && ' · Önceki vaka sürümünden'}
      {' · Planlarda yalnız dolu öğünler, taslaklarda tüm öğünler saklanır.'}</p>
    {filled.length<meals.length && <p className="muted text-sm mt-2">
      Boş öğün içeren taslaklar için güncel NutriCore gerekir. Eski paketler arşivi açamayabilir.
    </p>}
    {owner.blocked && !busy && <p role="alert">Önce vaka değişikliklerini kaydet.</p>}
    <fieldset disabled={disabled} className="min-w-0">
      <div className="grid gap-3 my-4 sm:grid-cols-3" onChangeCapture={onEdit}>
        <label>Plan tarihi<input type="date" value={date} onChange={e=>setDate(e.target.value)}/></label>
        <label>Plan başlığı<input maxLength={100} value={title} onChange={e=>setTitle(e.target.value)}/></label>
        <label>Sürüm notu<input maxLength={500} value={note} onChange={e=>setNote(e.target.value)}/></label>
      </div>
      <div className="flex flex-wrap gap-2 mb-4">
        <button className="primary" disabled={!filled.length} onClick={()=>run('plan')}>Ayrı plan kaydet</button>
        <button disabled={!filled.length || base?.kind!=='plan' || base.date!==date}
          onClick={()=>run('revise')}>Yeni sürüm kaydet</button>
        <button disabled={!meals.length} onClick={()=>run('draft')}>Taslağı sakla</button>
        <label className="flex items-center gap-2"><input type="checkbox" checked={auto}
          onChange={e=>{lastSave.current=undefined;setAuto(e.target.checked)}}/>Otomatik taslak</label>
      </div>
      <div className="grid gap-3 sm:grid-cols-2">
        <label>Arşivde ara<input autoComplete="off" spellCheck={false} value={query}
          placeholder="Başlık, tarih, not veya seri" onChange={e=>filterArchive(e.target.value,filter)}/></label>
        <label>Arşiv görünümü<select value={filter} onChange={e=>filterArchive(query,e.target.value)}>
          <option value="all">Tüm kayıtlar</option>
          <option value="week">Haftalık menüler</option>
          <option value="latest">Planların son sürümleri</option>
          <option value="plan">Tüm plan sürümleri</option>
          <option value="draft">Taslaklar</option>
          <option value="meal">Öğünler</option>
        </select></label>
      </div>
      {(query || filter !== 'all') && <div className="my-2 flex flex-wrap items-center gap-3">
        <span role="status">{visible.length ? visible.length+' / '+list.length+' kayıt' : 'Eşleşen arşiv kaydı yok.'}</span>
        <button type="button" onClick={()=>filterArchive('','all')}>Filtreleri temizle</button>
      </div>}
      <label>{filter==='week'?'Kayıtlı haftalar':'Planlar ve sürümler'}
        <select value={selected?.id ?? ''} onChange={e=>{setShowChanges(false); setSelection(e.target.value)}}>
          <option value="">Kayıt seç</option>
          {visible.map(x=><option key={x.id} value={x.id}>
            {filter==='week'?'Hafta':titles[x.kind]} · {x.date} · {x.title} · {x.series.slice(0,8)} v{x.version} · {x.note} · {new Date(x.created).toLocaleString('tr-TR')}
          </option>)}
        </select>
      </label>
      {filter==='week' ? <>
        {!visible.length && !query && <p className="muted">Kayıtlı hafta yok.</p>}
        {selected?.week && <ArchivedWeek key={owner.client+owner.case+selected.week+':'+refresh}
          owner={owner} id={selected.week} title={selected.title} open={id=>run('open',id)}/>}
        <button className="mt-3" onClick={()=>setRefresh(n=>n+1)}>Listeyi yenile</button>
      </> : <div className="flex flex-wrap gap-2 mt-3">
        <button disabled={!selected} onClick={()=>run('open')}>Seçileni aç</button>
        <button disabled={!selected} onClick={()=>run('template')}>Şablon olarak kullan</button>
        <button disabled={selected?.kind!=='plan'} onClick={()=>run('refresh')}>Güncel katalogla aç</button>
        <button disabled={selected?.kind!=='plan' || latest===selected} onClick={()=>run('restore')}>Eski sürümü geri yükle</button>
        {selected?.kind==='plan' && selected.version>1 &&
          <button aria-expanded={showChanges} onClick={()=>setShowChanges(v=>!v)}>
            {showChanges?'Değişiklikleri gizle':'Önceki sürümle karşılaştır'}
          </button>}
        <button onClick={()=>setRefresh(n=>n+1)}>Listeyi yenile</button>
      </div>}
    </fieldset>
    {showChanges && selected?.kind==='plan' && selected.version>1 &&
      <Changes key={owner.client+owner.case+selected.id} owner={owner} selected={selected}/>}
    <p role="status" className="muted mt-2 text-sm">{busy || writing?'İşlem sürüyor…':status}</p>
    {error && <p role="alert">{error}</p>}
  </section>
}
