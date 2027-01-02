import {useImperativeHandle, useLayoutEffect, useRef, useState, type Ref} from 'react'
import {message} from './api'
import {decimal} from './menuNumbers'

type PriceInfo = {currency:'TRY', date:string, region:string, source:string}
export type Measurement = {raw:string, net:string, package:string, evidence:string, price?:PriceInfo & {amount:string}}
export type Basis = Measurement & {
  fdc:string, source:string
}
export type Purchase = Omit<Basis,'price'> & {
  grams:string, rawGrams:string, rawDisplay:string, packages:string|null,
  price?:PriceInfo & {unitCents:string, totalCents:string}
}
export type Ingredient = {
  fdc:string, name:string, source:string, grams:string, display:string, purchase?:Purchase,
  parts:{date:string, meal:string, line:number, recipe:number|null, revision:number|null, grams:string}[]
}

type Calculate = (basis:Basis)=>Promise<Purchase>
type Publish = (row:Ingredient, result?:Purchase, basis?:Basis)=>void
const empty:Measurement={raw:'',net:'',package:'',evidence:''}

export function tl(cents:string|bigint) {
  const value=BigInt(cents)
  return (value/100n).toLocaleString('tr-TR')+','+String(value%100n).padStart(2,'0')+' TL'
}

function budgetCents(value:string) {
  if (!value) return undefined
  const parts=/^([0-9]{1,9})(?:[.,]([0-9]{1,2}))?$/.exec(value)
  if (!parts) return null
  return BigInt(parts[1])*100n+BigInt((parts[2] ?? '').padEnd(2,'0'))
}

export function comparison(limit:bigint, sum:bigint, missing:number) {
  if (missing) {
    // Every package price is nonnegative, so a partial sum can already prove an overrun.
    if (sum>limit) return 'Bütçe en az '+tl(sum-limit)+' aşıldı.'
    return 'Eksik fiyatlar nedeniyle bütçeye uygunluk doğrulanamadı.'
  }
  if (sum>limit) return 'Bütçe '+tl(sum-limit)+' aşıldı.'
  if (sum===limit) return 'Toplam bütçeye eşit.'
  return 'Kalan bütçe · '+tl(limit-sum)
}

export function CostSummary({rows,limit}:{rows:Ingredient[],limit?:bigint|null}) {
  const prices=rows.flatMap(row=>row.purchase?.price ? [row.purchase.price] : [])
  const missing=rows.length-prices.length
  const sum=prices.reduce((total,p)=>total+BigInt(p.totalCents),0n)
  return <div className="my-2 wrap-anywhere" aria-live="polite">
    {!prices.length ? 'Fiyat girilmedi. Haftalık maliyet bilinmiyor.' : <>
      <strong className="inline!">{missing ? 'Bilinen ara toplam' : 'Haftalık toplam'} · {tl(sum)}</strong>
      {' · '+prices.length+'/'+rows.length+' malzeme fiyatlandırıldı.'}
      {!!missing && ' '+missing+' malzemenin fiyatı eksik. Haftalık toplam bilinmiyor.'}
    </>}
    {limit===null && <p>Bütçe geçersiz. Karşılaştırma yapılmadı.</p>}
    {limit!=null && <p className="mt-1">Haftalık bütçe · {tl(limit)} · <strong className="inline!">{comparison(limit,sum,missing)}</strong></p>}
  </div>
}

export function PurchaseResult({value:p}:{value:Purchase}) {
  return <div className="wrap-anywhere">
    <b>Çiğ alım · {decimal(p.rawDisplay)} g</b>
    {p.rawGrams.includes('/') && <span> (tam {p.rawGrams} g)</span>}
    <p>{p.packages ? p.packages+' paket × '+decimal(p.package)+' g' : 'Paket gramı belirtilmedi.'}</p>
    <small>Kullanıcı ölçümü · {decimal(p.raw)} g çiğ → {decimal(p.net)} g hazır · {p.evidence}</small>
    {p.price && <>
      <p><b>{p.packages} × {tl(p.price.unitCents)} = {tl(p.price.totalCents)}</b></p>
      <small>Fiyat · {p.price.region} · {p.price.date} · {p.price.source}</small>
    </>}
  </div>
}

export function readyToCalculate(values:Measurement) {
  const {price}=values
  return Boolean(values.raw && values.net && values.evidence.trim() && (!price ||
    (values.package && price.amount && price.region.trim() && price.date && price.source.trim())))
}

export function PurchaseFields({values,edit}:{values:Measurement,edit:(next:Measurement)=>void}) {
  const price=values.price
  return <>
    <p className="my-2">Aynı örneğin çiğ ağırlığını ve listedeki hazırlama biçiminde elde edilen net ağırlığı gir.
      Paket için ambalaj hariç çiğ ürün gramını kullan.</p>
    <div className="grid gap-2 sm:grid-cols-3">
      {([['raw','Çiğ örnek (g)'],['net','Hazır net (g)'],['package','Paket (g, isteğe bağlı)']] as const)
        .map(([key,label])=><label key={key} className="min-w-0 flex flex-col items-start!">{label}
          <input inputMode="decimal" value={values[key]} onChange={e=>edit({...values,[key]:e.target.value})}/>
        </label>)}
    </div>
    <label className="flex flex-col items-start! mt-2">Ölçüm dayanağı
      <input value={values.evidence} maxLength={160} placeholder="Ölçüm veya etiket kaynağı"
        onChange={e=>edit({...values,evidence:e.target.value})}/>
    </label>
    <label className="package-price mt-2 flex items-center gap-2">
      <input type="checkbox" checked={!!price} onChange={e=>edit({...values,price:e.target.checked
        ? {amount:'',currency:'TRY',date:'',region:'',source:''} : undefined})}/>
      Paket fiyatı ekle
    </label>
    {price && <>
      <p className="muted my-2">Paket gramını ve aşağıdaki dört alanı doldur. Fiyat bilinmiyorsa seçimi kaldır.</p>
      <div className="grid gap-2 sm:grid-cols-2">
        {([['amount','Paket fiyatı (TL)'],['date','Fiyat tarihi'],['region','Bölge'],['source','Fiyat kaynağı']] as const)
          .map(([key,label])=><label key={key} className="min-w-0 flex flex-col items-start!">{label}
            <input type={key==='date'?'date':'text'} inputMode={key==='amount'?'decimal':undefined}
              maxLength={key==='amount'?12:100} value={price[key]}
              onChange={e=>edit({...values,price:{...price,[key]:e.target.value}})}/>
          </label>)}
      </div>
    </>}
  </>
}

function PurchaseForm({row,calculate,publish,disabled}:{
  row:Ingredient,calculate:Calculate,publish:Publish,disabled:boolean
}) {
  const [values,setValues]=useState(empty)
  const result=row.purchase
  const [error,setError]=useState('')
  const [busy,setBusy]=useState(false)
  const serial=useRef(0)
  useLayoutEffect(()=>()=>{serial.current++},[])

  function edit(next:typeof empty) {
    serial.current++
    setBusy(false)
    setValues(next)
    setError('')
    if (result) publish(row)
  }
  async function run() {
    const id=++serial.current
    setBusy(true)
    setError('')
    try {
      const basis={fdc:row.fdc,source:row.source,...values}
      const data=await calculate(basis)
      if (serial.current!==id) return
      if (data.fdc!==row.fdc || data.source!==row.source || data.grams!==row.grams)
        throw new Error('Alışveriş listesi değişti. Haftayı yeniden aç.')
      publish(row,data,basis)
    } catch(e) {
      if (serial.current===id) setError(message(e))
    } finally {
      if (serial.current===id) setBusy(false)
    }
  }
  return <details className="metric my-2" data-fdc={row.fdc} data-source={row.source}>
    <summary>Satın alma hesabı{result && ' · '+decimal(result.rawDisplay)+' g çiğ'}</summary>
    <fieldset disabled={disabled} className="min-w-0">
      <PurchaseFields values={values} edit={edit}/>
      <div className="flex gap-2 flex-wrap mt-3">
        <button type="button" disabled={busy || !!result || !readyToCalculate(values)}
          onClick={run}>Alım miktarını hesapla</button>
        <button type="button" onClick={()=>edit(empty)}>Ölçümü temizle</button>
      </div>
    </fieldset>
    {error && <p role="alert">{error}</p>}
    {busy && <p role="status">Hafta doğrulanıyor…</p>}
    {result && <div role="status" className="mt-2"><PurchaseResult value={result}/></div>}
  </details>
}

export type ShoppingItem = Pick<Ingredient,'fdc'|'source'|'name'>
export type ShoppingAccess = {open:(item?:ShoppingItem)=>void}
type ShoppingProps = {
  rows:Ingredient[],scope:string,calculate:Calculate,publish?:Publish,disabled?:boolean,
  onBudget?:(limit:bigint|null|undefined)=>void
  onBasis?:(row:Ingredient,basis?:Basis)=>void
}

export function WeekShopping({scope,ref,...props}:ShoppingProps & {ref?:Ref<ShoppingAccess>}) {
  const list=useRef<HTMLDetailsElement>(null)
  useImperativeHandle(ref,()=>({
    open(item) {
      const root=list.current
      if (!root) return
      let input:HTMLInputElement|null
      if (item) {
        const form=Array.from(root.querySelectorAll<HTMLDetailsElement>('details[data-fdc]'))
          .find(el=>el.dataset.fdc===item.fdc && el.dataset.source===item.source)
        if (!form) return
        const row=form.parentElement?.closest('details')
        if (row) row.open=true
        form.open=true
        const fields=Array.from(form.querySelectorAll<HTMLInputElement>('input'))
        input=fields.find(field=>field.type==='checkbox' ? !field.checked : !field.value.trim()) ?? fields[0]
      } else input=root.querySelector<HTMLInputElement>('input[data-week-budget]')
      root.open=true
      input?.focus({preventScroll:true})
      input?.scrollIntoView({block:'center'})
    }
  }),[])
  return <details ref={list} className="my-4">
    <summary>Haftalık alışveriş listesi · {props.rows.length} malzeme</summary>
    <p className="muted my-2">Malzemeyi açarak yedi günün net miktarını ve katkılarını incele.
      Ölçümler, fiyatlar ve bütçe yalnız açık listeye aittir ve kaydedilmez. Kişisel bilgi yazma.
      {props.publish ? ' Hesaplar ve dayanakları alışveriş çıktısına eklenir.' :
        ' Hafta değişince ölçümler temizlenir.'}</p>
    <ShoppingRows key={scope} {...props}/>
  </details>
}

function ShoppingRows({rows:initial,calculate,publish,onBudget,onBasis,disabled=false}:Omit<ShoppingProps,'scope'>) {
  // The archive owns the rows for printing. Preview calculations live only for this week token.
  const [preview,setPreview]=useState(initial)
  const [budget,setBudget]=useState('')
  const limit=budgetCents(budget)
  const rows=publish ? initial : preview
  const update:Publish=publish ?? ((row,purchase,basis)=>{
    onBasis?.(row,basis)
    setPreview(prev=>prev.map(r=>r.fdc===row.fdc && r.source===row.source ? {...r,purchase} : r))
  })
  function editBudget(value:string) {
    setBudget(value)
    onBudget?.(budgetCents(value))
  }
  return <>
    <div className="metric my-2">
      <div className="flex flex-wrap items-center gap-2">
        <label className="flex items-center flex-wrap gap-2">Haftalık bütçe (TL, isteğe bağlı)
          <input data-week-budget="" className="max-w-44 mt-0!" inputMode="decimal" placeholder="Örn. 500,00"
            disabled={disabled} value={budget} aria-invalid={limit===null}
            onChange={e=>editBudget(e.target.value)}/>
        </label>
        {budget && <button type="button" disabled={disabled} onClick={()=>editBudget('')}>Bütçeyi temizle</button>}
      </div>
      {limit===null && <p role="alert">Sıfır veya pozitif bir TL tutarı gir.
        En fazla 9 tam ve 2 ondalık basamak kullan. Binlik ayırıcı kullanma.</p>}
      <CostSummary rows={rows} limit={limit}/>
      {limit!=null && <small>Bütçe yalnız karşılaştırma içindir. Menü seçimini değiştirmez.</small>}
    </div>
    {rows.map(row=><details key={row.fdc+'|'+row.source} className="py-2 wrap-anywhere">
      <summary>{row.name} · {row.display.replace('.',',')} g{row.purchase?.price
        ? ' · '+tl(row.purchase.price.totalCents) : limit!=null && ' · Fiyat eksik'}</summary>
      <p className="muted my-1">FDC {row.fdc} · {row.source} · Toplam {row.grams} g</p>
      <PurchaseForm row={row} calculate={calculate} publish={update} disabled={disabled}/>
      {row.parts.map((part,i)=><p key={i}>
        {part.date} · {part.meal} · {part.line}. satır · {part.recipe
          ? 'Tarif '+part.recipe+' v'+part.revision : 'Doğrudan'} · {part.grams} g
      </p>)}
    </details>)}
  </>
}
