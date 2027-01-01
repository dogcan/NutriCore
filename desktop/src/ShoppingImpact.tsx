import {decimal} from './menuNumbers'
import {tl} from './WeekShopping'

type Quantity = {
  grams:string, display:string, rawGrams?:string, rawDisplay?:string, packages?:string
}
type Change = {
  fdc:string, name:string, source:string, before:Quantity|null, after:Quantity|null,
  increase:boolean, grams:string, display:string, unitCents?:string, deltaCents?:string
}
export type Impact = {changes:Change[],missing:number,deltaCents:string|null}

function grams(display:string,exact:string) {
  return decimal(display)+' g'+(exact.includes('/') ? ' (tam '+exact+' g)' : '')
}

function Amount({value}:{value:Quantity|null}) {
  if (!value) return <>Listede yok</>
  return <>
    <b>{grams(value.display,value.grams)}</b>
    {value.rawDisplay && value.rawGrams &&
      <span className="block muted">Çiğ · {grams(value.rawDisplay,value.rawGrams)}</span>}
    {value.packages && <span className="block">{value.packages} paket</span>}
  </>
}

export function costChange(cents:string) {
  const value=BigInt(cents)
  if (value===0n) return 'Maliyet değişmiyor.'
  return value<0n ? tl(-value)+' azalış' : tl(value)+' artış'
}

export function ShoppingImpact({impact}:{impact:Impact}) {
  const {changes,missing,deltaCents}=impact
  if (!changes.length) return <p className="mt-3">Haftalık net malzeme miktarları aynı kalıyor.</p>
  return <details className="my-3 rounded-lg bg-[var(--surface)] p-3">
    <summary>Haftalık alışverişe etkisi · {changes.length} malzeme</summary>
    <p className="my-2">Mevcut ve önerilen haftanın net miktarları karşılaştırılır.
      Çiğ miktar ve paket hesabı için açık listedeki tamamlanmış ölçümler kullanılır.</p>
    <p className="my-2 font-semibold">{deltaCents===null
      ? 'Değişen '+missing+' malzemede fiyat eksik. Maliyet farkı bilinmiyor.'
      : 'Değişen malzemelerin toplam etkisi · '+costChange(deltaCents)}</p>
    <table className="w-full table-fixed text-left">
      <caption className="sr-only">Haftalık malzeme farkları</caption>
      <thead><tr><th scope="col">Malzeme</th><th scope="col">Mevcut</th>
        <th scope="col">Seçenek</th><th scope="col">Değişim</th></tr></thead>
      <tbody>{changes.map(row=><tr className="align-top" key={row.fdc+'|'+row.source}>
        <th scope="row">{row.name}
          <small className="block muted font-normal">FDC {row.fdc} · {row.source}</small>
        </th>
        <td><Amount value={row.before}/></td>
        <td><Amount value={row.after}/></td>
        <td>
          <b>{!row.before?'Eklenir':!row.after?'Çıkar':row.increase?'Artar':'Azalır'}</b>
          <span className="block">{grams(row.display,row.grams)}</span>
          {row.deltaCents!==undefined && row.unitCents!==undefined && <>
            <small className="block muted">Paket · {tl(row.unitCents)}</small>
            <span>{costChange(row.deltaCents)}</span>
          </>}
          {row.deltaCents===undefined && <small className="block muted">Fiyat eksik</small>}
        </td>
      </tr>)}</tbody>
    </table>
    <p className="muted mt-2">Paket sayıları her haftanın toplamından ayrı hesaplanır.
      Fark yalnız değişen malzemeleri kapsar. Haftanın bütçeye uygunluğunu göstermez.</p>
  </details>
}
