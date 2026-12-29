import { test, expect } from '@playwright/test'

test('dated measurements, draft protection and owner isolation', async ({page}) => {
  await page.addInitScript(() => {
    const patient = {age:45,gender:'male',height_cm:175,weight_kg:90}
    const a = {id:'a',name:'Vaka A',revision:'a3',patient,day:'2025-03-01'}
    const b = {...a,id:'b',name:'Vaka B',revision:'b1',patient:{...patient,weight_kg:78}}
    const rows = [
      {day:'2025-01-01',values:{weight_kg:'92',Kavrama:'0'},fluid:'clear'},
      {day:'2025-01-08',values:{weight_kg:'91',Kavrama:null},fluid:'clear'},
      {day:a.day,values:{weight_kg:'90',Kavrama:'21'},fluid:'clear'}
    ]
    let attempt = 0
    let loads = 0
    Object.assign(window,{__TAURI_INTERNALS__:{invoke:async (_:string,{payload}:any) => {
      if (payload.action === 'list') return [a,b]
      if (payload.action === 'summary') return {bmi:'25',category:'Test',low:'50',high:'80',within:false}
      if (payload.action === 'progress_report' && payload.client === 'a' && payload.case === 'a3') {
        const link = {date:a.day, visit:rows[0].day, revision:1}
        return {name:a.name,client:a.id,workspace:true,rows:rows.map((row,i)=>({...row,revision:i+1})),
          plans:[{...link,title:'Örnek plan',version:2,targets:[
            {code:'energy',unit:'kcal',low:'300',high:'300',status:'altında',difference:'-60',percent:'80'}],
            nutrients:[{code:'energy',name:'Enerji'+'X'.repeat(90),unit:'kcal',value:'240',gaps:[]}]}],
          labs:Array.from({length:24},(_,i)=>({...link,test:i ? 'Örnek '+i : 'Ölçüm A',
            unit:'mg/L',value:'2,05001',lab:'X',sample:'Serum',reference:'≥ 0'}))}
      }
      if (payload.action === 'followup_list' && ++loads === 1) {
        return {error:'Geçici hata'}
      }
      if (payload.action === 'followup_list') return {today:'2025-04-01',composition:null,
        rows:payload.client === 'a' ? rows : [{day:b.day,values:{weight_kg:'78'},fluid:'clear'}]}
      if (payload.action === 'followup_save' && payload.confirmed && payload.case === 'a3' &&
          payload.client === 'a' && payload.visit.weight_kg === '88.5' && payload.visit.mode === 'new') {
        if (++attempt === 1) return {error:'Vaka değişti'}
        rows.push({day:payload.visit.day,values:{weight_kg:'88.5'},fluid:'unknown'})
        return {...a,revision:'a4',day:payload.visit.day,patient:{...patient,weight_kg:88.5}}
      }
      return {error:'Beklenmeyen işlem'}
    }}})
  })
  await page.setViewportSize({width:900,height:680})
  await page.goto('/')
  const nav = (name:string) => page.locator('aside').getByText(name,{exact:true}).click()
  const track = () => nav('Danışan takibi')
  const button = (name:string) => page.getByRole('button',{name,exact:true})
  await nav('Genel bakış')
  await expect(button('Değerlendirmeye git')).toBeVisible()
  await nav('Kayıtlar')
  await page.getByRole('button',{name:/^Vaka A /}).click()
  await nav('Genel bakış')
  await expect(page.getByText('Ağırlık · 90 kg')).toBeVisible()
  await expect(page.getByText('01.03.2025 · Örnek plan')).toBeVisible()
  await expect(page.getByText('Laboratuvar · 24 sonuç')).toBeVisible()
  await button('Gelişim raporu').click()
  await button('Genel bakışa dön').click()
  await button('Menü editörüne git').click()
  await expect(page.locator('aside [aria-current=true]')).toHaveText('Menü editörü')
  await nav('Genel bakış')
  await button('Laboratuvara git').click()
  await expect(page.locator('aside [aria-current=true]')).toHaveText('Laboratuvar')
  await nav('Genel bakış')
  await button('Ölçümler ve görüşmeler').click()
  await track()
  await button('Tekrar dene').click()
  await button('Gelişim raporu').click()
  const report = page.getByRole('dialog')
  await expect(report).toContainText('240 kcal')
  await expect(report).toContainText('altında · -60 kcal · %80')
  await expect(report).toContainText('Ölçüm A · 2,05001')
  await expect(report).toContainText('01.01.2025 – 01.03.2025')
  await expect(report).toContainText('1 günlük plan · 24 laboratuvar sonucu')
  const navigation = report.getByRole('navigation')
  await navigation.getByText('Laboratuvar').click()
  await expect(report.locator('#report-labs')).toBeFocused()
  await expect(report.locator('#report-labs')).toBeInViewport()
  await navigation.getByText('Planlar').click()
  await expect(report.locator('#report-plans')).toBeFocused()
  await expect(report.getByRole('table')).toBeInViewport()
  expect(await report.evaluate(el=>el.scrollWidth <= el.clientWidth)).toBe(true)
  await expect(report.locator('circle')).toHaveCount(5)
  await page.emulateMedia({media:'print'})
  await expect(page.locator('#root')).toBeHidden()
  await expect(report.locator('button').first()).toBeHidden()
  await expect(navigation).toBeHidden()
  await expect(report.locator('thead')).toHaveCSS('display','table-header-group')
  await expect(report.locator('figure').first()).toHaveCSS('break-inside','avoid')
  await expect(report).toBeVisible()
  const pdf = await page.pdf({format:'A4'})
  expect(pdf.toString('ascii',0,5)).toBe('%PDF-')
  expect(pdf.toString('latin1').match(/\/Type\s*\/Page\b/g)?.length).toBeGreaterThan(1)
  await page.emulateMedia({media:'screen'})
  await button('Takibe dön').click()
  const points = page.locator('.visit-chart circle')
  await expect(points).toHaveCount(3)
  const x = await points.evaluateAll(list => list.map(n => Number(n.getAttribute('cx'))))
  expect(x[1]-x[0]).toBeLessThan((x[2]-x[1])/2)
  await page.getByLabel('Grafikte göster').selectOption('Kavrama')
  await expect(points).toHaveCount(2)
  await expect(page.locator('.visit-chart line[stroke-width]')).toHaveCount(0)
  await expect(page.locator('.visits tbody')).toContainText('0Girdi')
  const start = page.getByRole('combobox',{name:'Başlangıç tarihi',exact:true})
  const summary = page.locator('.visits [role=status]')
  await expect(summary).toContainText('2 / 3 görüşmede kayıtlı')
  await start.selectOption('2025-01-08')
  await expect(summary).toContainText('1 / 2 görüşmede kayıtlı')
  await expect(points).toHaveCount(1)
  await expect(page.locator('.visits tbody tr')).toHaveCount(2)
  await button('Gelişim raporu').click()
  await expect(report.locator('circle')).toHaveCount(5)
  await button('Takibe dön').click()
  await expect(start).toHaveValue('2025-01-08')
  await button('Yeni görüşme').click()
  const weight = page.getByLabel('Görüşme ağırlığı (kg)')
  await expect(weight).toHaveValue('')
  await weight.fill('88,5')
  await nav('Kayıtlar')
  await button('Görüşme taslağına dön').click()
  await expect(weight).toBeVisible()
  await expect(weight).toHaveValue('88.5')
  await expect.poll(() => page.evaluate(() => document.body.scrollWidth)).toBe(900)
  await nav('Değerlendirme')
  await expect(page.getByLabel('Vaka etiketi')).toBeDisabled()
  page.once('dialog', dialog => dialog.dismiss())
  await button('Yeni vaka').click()
  await track()
  await expect(weight).toHaveValue('88.5')
  page.on('dialog', dialog => dialog.accept())
  await button('Görüşmeyi kaydet').click()
  await expect(page.getByRole('alert')).toHaveText('Vaka değişti')
  await expect(weight).toHaveValue('88.5')
  await button('Görüşmeyi kaydet').click()
  await expect(points).toHaveCount(4)
  await expect(start).toHaveValue('')
  await expect(button('Yeni görüşme')).toBeDisabled()
  await expect(page.locator('.visits tbody')).toContainText('88,5')
  await start.selectOption('2025-04-01')
  await nav('Kayıtlar')
  await page.getByRole('button',{name:/^Vaka B /}).click()
  await track()
  await expect(points).toHaveCount(1)
  await expect(start).toHaveValue('')
  await expect(page.locator('.visits tbody')).toContainText('78')
  await expect(page.locator('.visits tbody')).not.toContainText('88,5')
})
