import {decimal} from './menuNumbers'

type Fields = {upperMg:string, sign:string, saltG:string, source:string}
export type SodiumInput = {
  days:Record<string,Fields>,
  scope:boolean, eligible:boolean, exclusions:boolean, saltConfirmed:boolean, approved:boolean
}
export type SodiumLimit = {upperMg:string, sign:string, outsideMg:string, foodLimitMg:string, source:string}
export type SodiumAmounts = {foodMg:string, totalMg:string, exactFood:string, exactTotal:string}

const blank:Fields = {upperMg:'',sign:'',saltG:'',source:''}
export const emptySodium:SodiumInput = {
  days:{},scope:false,eligible:false,exclusions:false,saltConfirmed:false,approved:false
}
const checks = [
  ['scope','Kurgusal yetişkinin kapsamını doğruladım. Gebelik, emzirme, akut hastalık veya beslenme riski yok.'],
  ['eligible','Tuz kaybı veya özel sodyum gereksinimi yok.'],
  ['exclusions','Hastalık ve ilaç kaynaklı dışlamaları kontrol ettim. Hiponatremi veya akut su tutulumu riski yok. Hekim gözetiminde diyet gerekmiyor.'],
  ['saltConfirmed','Yalnız plan dışındaki standart sofra tuzunu bildirdim. Besin ve tariflerde sayılan tuzu eklemedim.']
] as const

function complete(fields?:Fields) {
  return !!(fields?.sign && fields.upperMg.trim() && fields.saltG.trim() && fields.source.trim())
}

export function sodiumSettings(input:SodiumInput, owner:{client:string,case:string}, date:string, week?:string[]) {
  const {days,...review}=input
  const declaration=(day:string)=>({...review,...days[day],client:owner.client,case:owner.case,date:day})
  return week ? {weekSodium:Object.fromEntries(week.map(day=>[day,declaration(day)]))} : {sodium:declaration(date)}
}

function WeekFields({dates,days,change}:{
  dates:string[], days:Record<string,Fields>, change:(next:Record<string,Fields>)=>void
}) {
  const first=days[dates[0]]
  const untouched=dates.slice(1).filter(day=>!Object.values(days[day] ?? blank).some(Boolean))
  function edit(day:string,fields:Partial<Fields>) {
    change({...days,[day]:{...blank,...days[day],...fields}})
  }
  return <>
    <p>Her tarihi ayrı kontrol et. İlk günün değerlerini yalnız tüm alanları boş olan günlere kopyalayabilirsin.
      Hafta başlangıcını değiştirmek sodyum beyanlarını temizler.</p>
    <table className="w-full table-fixed text-left">
      <caption className="text-left font-semibold">Günlük beyanlar · {dates.filter(d=>complete(days[d])).length}/7 gün dolu</caption>
      <thead><tr><th className="w-24">Tarih</th><th className="w-20">İşaret</th>
        <th className="w-24">Sınır (mg)</th><th className="w-24">Dış tuz (g)</th><th>Kaynak</th></tr></thead>
      <tbody>{dates.map(day=>{
        const fields=days[day] ?? blank
        return <tr key={day}>
          <th scope="row">{day}</th>
          <td><select aria-label={day+' karşılaştırma'} value={fields.sign} onChange={e=>edit(day,{sign:e.target.value})}>
            <option value="">Seç</option><option value="<">&lt;</option><option value="<=">≤</option>
          </select></td>
          <td><input data-menu-field={day+'/ht:food-na'} aria-label={day+' sodyum sınırı (mg)'} inputMode="decimal" value={fields.upperMg}
            onChange={e=>edit(day,{upperMg:e.target.value})}/></td>
          <td><input aria-label={day+' plan dışı tuz (g)'} inputMode="decimal" value={fields.saltG}
            onChange={e=>edit(day,{saltG:e.target.value})}/></td>
          <td><input aria-label={day+' sınırın kaynağı'} maxLength={160} value={fields.source}
            onChange={e=>edit(day,{source:e.target.value})}/></td>
        </tr>
      })}</tbody>
    </table>
    <button type="button" disabled={!complete(first) || !untouched.length}
      onClick={()=>change({...days,...Object.fromEntries(untouched.map(day=>[day,{...first}]))})}>
      İlk günü boş günlere kopyala ({untouched.length})
    </button>
  </>
}

export function MenuSodium({value,change,date,name,week,combined}:{
  combined:boolean,
  value?:SodiumInput, change:(next?:SodiumInput)=>void, date:string, name:string, week?:string[]
}) {
  function edit(fields:Partial<SodiumInput>) {
    change({...emptySodium,...value,...fields,approved:false})
  }
  const daily=value?.days[date] ?? blank
  function editDay(fields:Partial<Fields>) {
    edit({days:{[date]:{...daily,...fields}}})
  }
  return <div className="metric mt-4 text-sm sodium-input">
    {combined ? <strong>{week?'Yedi günün sodyum sınırları':'Günlük sodyum sınırı'}</strong> :
      <label><input type="checkbox" checked={!!value}
        onChange={e=>change(e.target.checked ? emptySodium : undefined)}/>
        {week?'Yedi günün sodyum sınırlarını dene':'Günlük sodyum sınırını dene'}</label>}
    {value && (!week || week.length===7) && <div className="grid grid-cols-1 gap-3 mt-3">
      <p className="wrap-anywhere"><strong>{name} · {week ? week[0]+' – '+week[6] : date}</strong>
        Yalnız bu arama için kurgusal sınır.
        Kişisel bilgi yazma. Kaynak ve onaylar kullanıcı beyanıdır.</p>
      {week ? <WeekFields dates={week} days={value.days} change={days=>edit({days})}/> : <>
      <div className="portion-fields" style={{gridTemplateColumns:'repeat(3,minmax(0,1fr))'}}>
        <label>Karşılaştırma<select value={daily.sign} onChange={e=>editDay({sign:e.target.value})}>
          <option value="">İşaret seç</option>
          <option value="<">&lt; Altında</option>
          <option value="<=">≤ En çok</option>
        </select></label>
        <label>Sodyum sınırı (mg)<input data-menu-field="ht:food-na" inputMode="decimal" value={daily.upperMg}
          onChange={e=>editDay({upperMg:e.target.value})}/></label>
        <label>Plan dışı tuz (g)<input inputMode="decimal" value={daily.saltG}
          onChange={e=>editDay({saltG:e.target.value})}/></label>
      </div>
      <label className="flex-wrap">Sınırın kaynağı<input maxLength={160} value={daily.source}
        onChange={e=>editDay({source:e.target.value})}/></label>
      </>}
      <p>En çok iki ondalık basamak kullan. Ek tuz yoksa 0 gir. Bilinmiyorsa aramayı başlatma.
        WHO dönüşümüyle 1 g standart tuz yaklaşık 400 mg sodyum sağlar. Tuz ikameleri kapsam dışıdır.</p>
      {checks.map(([key,text])=><label key={key}><input type="checkbox" checked={value[key]}
        onChange={e=>edit({[key]:e.target.checked})}/>{text}</label>)}
      <label><input type="checkbox" checked={value.approved}
        disabled={!(week ?? [date]).every(day=>complete(value.days[day])) ||
          checks.some(([key])=>!value[key])}
        onChange={e=>change({...value,approved:e.target.checked})}/>
        {week ? 'Bu vaka sürümü için yedi günün öğünlerini, sınırlarını, kaynaklarını ve dış tuz beyanlarını doğruladım.'
          : 'Bu vaka sürümü ve plan günü için tüm öğünleri, sınırı ve kaynağını doğruladım.'}</label>
      <p className="muted">Editöre yalnız öğünler aktarılır. Sınır ve dış tuz kaydedilmez.
        {week && ' Plan dışı tuz alışveriş listesine eklenmez.'} Arama türünü değiştirmek için denemeyi kapat.</p>
    </div>}
  </div>
}

export function WeekSodiumTotals({days}:{days:{date?:string,sodium?:SodiumAmounts,sodiumLimit?:SodiumLimit}[]}) {
  return <details className="my-3">
    <summary>Yedi günün sodyum toplamları</summary>
    <table className="w-full text-left">
      <caption className="text-left my-2">Sodyum (mg) · Her tarih kendi sınırıyla karşılaştırıldı.</caption>
      <thead><tr><th>Tarih</th><th>Besinler</th><th>Dış katkı</th><th>Toplam</th><th>Sınır</th></tr></thead>
      <tbody>{days.map(({date,sodium,sodiumLimit:limit})=>sodium && limit && <tr key={date}>
        <th scope="row">{date}</th><td title={sodium.exactFood}>{decimal(sodium.foodMg)}</td>
        <td>{decimal(limit.outsideMg)}</td><td title={sodium.exactTotal}>{decimal(sodium.totalMg)}</td>
        <td>{limit.sign==='<'?'<':'≤'} {decimal(limit.upperMg)}</td>
      </tr>)}</tbody>
    </table>
  </details>
}

export function SodiumResult({limit,amounts}:{limit:SodiumLimit,amounts?:SodiumAmounts}) {
  const sign=limit.sign==='<' ? '<' : '≤'
  return <div className="metric my-3 wrap-anywhere">
    <strong>Günlük sodyum {sign} {decimal(limit.upperMg)} mg · {limit.source}</strong>
    <p>Plan dışı tuzdan {decimal(limit.outsideMg)} mg · Besinlerden {sign} {decimal(limit.foodLimitMg)} mg gerekli</p>
    {amounts && <p className="mt-2">Besinler <span title={amounts.exactFood+' mg'}>{decimal(amounts.foodMg)} mg</span>
      {' + '}dış katkı {decimal(limit.outsideMg)} mg = <strong style={{display:'inline'}} title={amounts.exactTotal+' mg'}>
        {decimal(amounts.totalMg)} mg</strong> · Girilen sınır sağlandı.</p>}
    {amounts?.totalMg.startsWith('≈') && <p className="muted">≈ yaklaşık gösterimdir. Karar tam değerle verildi.
      Kesri görmek için miktarın üzerine gel.</p>}
  </div>
}
