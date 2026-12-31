export const labels:Record<string,string> = {energy:'Enerji',protein:'Protein',carb_total:'Toplam KH',fat:'Yağ'}
export const decimal = (value:string)=>value.replace('.',',')
const display = new Intl.NumberFormat('tr-TR',{maximumFractionDigits:4})

export function summaryNumber(text:string) {
  const value = Number(text)
  if (!Number.isFinite(value) || (value===0 && /[1-9]/.test(text.split(/[Ee]/)[0]))) return decimal(text)
  if (value!==0 && Math.abs(value)<0.0001) return decimal(value.toExponential(2))
  return display.format(value)
}
