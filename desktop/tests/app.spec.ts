import { test, expect } from '@playwright/test'

test('case workflow and themes', async ({page}) => {
  await page.addInitScript(() => {
    let saved: any[] = []
    Object.assign(window, {__TAURI_INTERNALS__: {
      invoke: async (command:string, {payload}:any) => {
        if (command !== 'calculate') throw new Error('Unexpected command')
        if (payload.action === 'list') return saved
        if (payload.action === 'save' && payload.confirmed) {
          const record = {...payload.form, id:'test', day:'2026-12-15'}
          saved.push(record)
          return record
        }
        if (!payload.form.name || !payload.form.patient.age) return {error:'Eksik bilgi'}
        return {bmi:'31.02', category:'I. derece obezite', low:'56.65625',high:'76.5625',within:false}
      }
    }})
  })
  await page.goto('/')
  await expect(page.getByText('31,02')).toBeVisible()
  await page.screenshot({path:'test-results/light.png',fullPage:true})
  await page.setViewportSize({width:900,height:680})
  await page.getByText('Koyu tema').click()
  await expect(page.getByText('Açık tema')).toBeVisible()
  await expect.poll(() => page.evaluate(() => document.body.scrollWidth)).toBe(900)
  await page.screenshot({path:'test-results/dark.png',fullPage:true})
  await page.getByText('Yeni vaka').click()
  await expect(page.getByRole('alert')).toBeVisible()
  await expect(page.getByText('Kopya kaydet')).toBeDisabled()
  await page.getByText('Örnek vakayı aç').click()
  page.on('dialog', dialog => dialog.accept())
  await page.getByText('Kopya kaydet').click()
  await expect(page.getByText('Kaydedildi')).toBeVisible()
  await page.getByText('Kayıtlar',{exact:true}).click()
  await page.getByText('Örnek 01').click()
  await expect(page.getByText(/Görüşme/)).toBeVisible()
})

test('build, adjust, drag and clear a plan', async ({page}) => {
  await page.addInitScript(() => {
    Object.assign(window, {__TAURI_INTERNALS__: {
      invoke: async (_:string, {payload}:any) => {
        if (payload.action === 'diabetes_options') return {scope:'Tip doğrulandı',matched:'Diyabet planı',fields:{estimate:'KH tahmini (g)',ratio:'Öğün İ/K'},
          methods:{pump:'Manuel pompa'},kinds:{rapid:'Hızlı etkili'},confirm:'Kurgusal örneği doğruladım',warning:'Eğitim'}
        if (payload.action === 'diabetes') return {
          counting:{daily:'Günlük KH değişimi • 1,38',
            exercise:payload.scenario.insulin?.confirmed ? {
              summary:[payload.scenario.insulin.method,payload.scenario.insulin.kind,payload.scenario.insulin.total,
                payload.scenario.observations[0].ratio].join(' / '),warning:'Eğitim',rows:[],sources:[]
            } : null,explanation:'',sources:[],
            tables:payload.scenario.observations ? [{title:'İleri sayım',headers:['Tahmin'],rows:[[payload.scenario.observations[0].estimate]]}] : []},
          title:payload.scenario.profile,headers:['KH'],rows:[[payload.scenario.goals?.[0] ?? payload.scenario.carbs]],
          totals:[],fiber:'Lif',source:'ADA',url:'',note:''
        }
        if (payload.action === 'kidney_options') return {
          profiles:{G4:'G4'},weights:{dry:'Kuru'},checks:{matched:'Plan eşleşiyor'}
        }
        if (payload.action === 'kidney') return payload.scenario.matched
          ? {profile:'G4 değerlendirmesi',rows:[],sources:[],note:'Kurgusal örnek'}
          : {error:'Kapsam eksik'}
        if (payload.action === 'sports_options') return {scope:'Kapsam',matched:'Tam gün',
          profiles:{high:{title:'Yüksek',eligible:'Uygun',fields:{kg:'Ölçülen kg',start:'Başlangıç'}}}}
        if (payload.action === 'sports') return {title:'Sporcu '+payload.scenario.kg,tables:[],notes:[],sources:[]}
        if (payload.action === 'review_options') return {scope:'Uygun örnek', matched:'Eşleşen gün',
          profiles:{ht:{title:'Hipertansiyon',eligible:'Sodyum kapsamı',fields:{salt:'Ek tuz'}}}}
        if (payload.action === 'review') return payload.scenario.matched ? {
          title:'Hipertansiyon sonucu',tables:[{caption:'Tuz',headers:['g'],rows:[[payload.scenario.salt]]}],
          notes:[],sources:[]
        } : {error:'Kapsam eksik'}
        if (payload.action === 'optimize') return {count:2,note:'Öneri',rows:[],
          changes:[{index:0,meal:'Öğle',label:'Elma',before:'150',grams:payload.scenario.allowed[0]}]}
        if (payload.action === 'search') return [{fdc:'171688',name:'Elma',original:'Apples, raw'}]
        if (payload.action === 'plan') {
          const grams = Number(payload.meals[0].lines[0].grams)
          if (!grams) return {error:'Pozitif gram gir'}
          const nutrients = [{code:'energy',name:'Enerji',unit:'kcal',value:String(grams*0.52),gaps:[]}]
          return {meals:[nutrients], nutrients, shares:['100']}
        }
        return {error:'Vaka yok'}
      }
    }})
  })
  await page.goto('/')
  await page.getByRole('button',{name:'Menü editörü'}).click()
  await page.getByRole('searchbox').fill('elma')
  await page.getByRole('button',{name:/Elma/}).click()
  await expect(page.locator('.totals')).toContainText('52 kcal')
  await page.getByLabel('Net gram').fill('150')
  await expect(page.locator('.totals')).toContainText('78 kcal')
  await page.locator('.handle').dragTo(page.locator('.plan section').nth(1), {steps:15})
  await expect(page.locator('.plan section').nth(1)).toContainText('Elma')
  await expect(page.locator('.totals')).toContainText('78 kcal')
  await page.screenshot({path:'test-results/editor.png',fullPage:true})
  await page.setViewportSize({width:900,height:680})
  await expect.poll(() => page.evaluate(() => document.body.scrollWidth)).toBe(900)
  const review = page.locator('.review')
  await review.locator('summary').click()
  await review.getByLabel('Klinik profil').selectOption('ht')
  await review.getByLabel('Ek tuz').fill('1,5')
  await review.getByLabel('Eşleşen gün').check()
  await review.getByRole('button').click()
  await expect(review.getByRole('cell',{name:'1,5'})).toBeVisible()
  await review.locator('summary').first().click()
  const dm = page.locator('.diabetes')
  await dm.locator('summary').click()
  await dm.getByLabel('Diyabet tipi').selectOption('T1')
  await dm.getByLabel('Örnek yaşı').fill('45')
  await dm.getByLabel(/KH hedefi/).fill('41')
  await dm.getByLabel('Tip doğrulandı').check()
  await dm.getByLabel('Diyabet planı').check()
  await dm.getByRole('button').click()
  await expect(dm.getByRole('cell',{name:'41'})).toBeVisible()
  await expect(dm.getByText('Günlük KH değişimi • 1,38')).toBeVisible()
  await dm.getByLabel(/İleri KH sayımı/).check()
  await dm.getByLabel('KH tahmini (g)').fill('47')
  await dm.getByRole('button').click()
  await expect(dm.getByRole('cell',{name:'47'})).toBeVisible()
  await dm.getByLabel('İnsülin ünitesi alıştırması').check()
  await dm.getByLabel('Uygulama yöntemi').selectOption('pump')
  await dm.getByLabel('İnsülin türü').selectOption('rapid')
  await dm.getByLabel('Günlük toplam (ünite/24 saat)').fill('40')
  await dm.getByLabel('Öğün İ/K').fill('10')
  await dm.getByLabel('Kurgusal örneği doğruladım').check()
  await dm.getByRole('button').click()
  await expect(dm.getByText('pump / rapid / 40 / 10')).toBeVisible()
  await dm.getByLabel('Öğün İ/K').fill('12')
  await expect(dm.getByLabel('Kurgusal örneği doğruladım')).not.toBeChecked()
  await expect(dm.getByText('pump / rapid / 40 / 10')).toHaveCount(0)
  await dm.getByLabel('Diyabet tipi').selectOption('T2')
  await expect(dm.getByLabel('İnsülin ünitesi alıştırması')).not.toBeChecked()
  await expect(dm.getByLabel('KH tahmini (g)')).toHaveValue('')
  await expect(dm.getByRole('table')).toHaveCount(0)
  await expect(dm.getByLabel('Diyabet planı')).not.toBeChecked()
  await dm.getByLabel('Günlük KH hedefi').fill('150')
  await dm.getByLabel('Tip doğrulandı').check()
  await dm.getByLabel('Diyabet planı').check()
  await dm.getByRole('button').click()
  await expect(dm.getByRole('cell',{name:'150'})).toBeVisible()
  await page.getByText(/Kronik böbrek/).click()
  await page.getByLabel('Evre ve diyaliz').selectOption('G4')
  await page.getByText('KBH karşılaştırması yap').click()
  await expect(page.getByRole('alert')).toContainText('Kapsam eksik')
  await page.getByLabel('Plan eşleşiyor').check()
  await page.getByText('KBH karşılaştırması yap').click()
  await expect(page.getByText('G4 değerlendirmesi')).toBeVisible()
  const opt=page.locator('.optimize')
  await opt.locator('summary').click()
  await opt.locator('[name=energy]').fill('52')
  await opt.locator('[name=allowed]').fill('100')
  await opt.locator('[name=confirmed]').check()
  await opt.getByText('Önizleme oluştur').click()
  await expect(opt).toContainText('150 → 100 g')
  await expect(page.getByLabel('Net gram')).toHaveValue('150')
  await opt.locator('[name=energy]').fill('53')
  await expect(opt.getByText('Önizlemeyi plana uygula')).toHaveCount(0)
  await opt.getByText('Önizleme oluştur').click()
  await opt.getByText('Vazgeç').click()
  await expect(page.getByLabel('Net gram')).toHaveValue('150')
  const sport=page.locator('.sports')
  await sport.locator('summary').click()
  await sport.locator('select').selectOption('high')
  await sport.locator('[name=kg]').fill('70')
  await sport.locator('button').click()
  await expect(sport).toContainText('Sporcu 70')
  await dm.getByLabel('KH tahmini (g)').fill('10')
  await page.getByLabel('Net gram').fill('0')
  await expect(sport).not.toContainText('Sporcu 70')
  await expect(sport.locator('[name=kg]')).toHaveValue('')
  await expect(review.locator('table')).toHaveCount(0)
  await expect(review.getByLabel('Ek tuz')).toHaveValue('')
  await expect(dm.getByLabel('KH tahmini (g)')).toHaveValue('')
  await expect(dm.getByRole('table')).toHaveCount(0)
  await expect(dm.getByLabel('Diyabet planı')).not.toBeChecked()
  await expect(page.getByText('G4 değerlendirmesi')).toHaveCount(0)
  await expect(page.getByLabel('Plan eşleşiyor')).not.toBeChecked()
  await expect(page.getByRole('alert')).toContainText('Pozitif gram')
  await expect(page.locator('.totals')).not.toContainText('78 kcal')
  await page.getByLabel('Satırı kaldır').click()
  await expect(page.locator('.totals')).toContainText('İlk besini')
})

test('laboratory report remains local and can be cleared', async ({page}) => {
  await page.addInitScript(() => Object.assign(window,{__TAURI_INTERNALS__:{
    invoke:async (_:string,{payload}:any)=>payload.action==='laboratory' ?
      {...payload.scenario,state:'Referans içinde',reference:'≤ 3'} : {bmi:'25',low:'50',high:'80'}
  }}))
  await page.goto('/')
  await page.getByText('Laboratuvar',{exact:true}).click()
  const labs=page.locator('.labs')
  for(const [k,v] of Object.entries({test:'A',unit:'mg/L',lab:'B',sample:'Serum',date:'2026-01-01',value:'2',high:'3'}))
    await labs.locator('[name='+k+']').fill(v)
  await labs.locator('[name=right]').selectOption('≤')
  await labs.locator('[name=matched]').check()
  await labs.getByText('Karşılaştır ve ekle').click()
  await expect(labs.locator('table')).toContainText('2 mg/L')
  await expect(labs.locator('[name=matched]')).not.toBeChecked()
  await labs.getByRole('button',{name:'Tabloyu temizle'}).click()
  await expect(labs.locator('table')).toHaveCount(0)
})

test('apply a portion preview only to the selected line', async ({page}) => {
  await page.addInitScript(()=>Object.assign(window,{__TAURI_INTERNALS__:{
    invoke:async (_:string,{payload}:any)=>{
      if(payload.action==='search') return [{fdc:'171688',name:'Elma'}]
      if(payload.action==='plan') return {meals:[[]],nutrients:[],shares:null}
      if(payload.action==='optimize') return {changes:[{index:1,meal:'A',label:'Elma',before:'100',grams:'120'}],rows:[],note:'Test',count:2}
      return {error:'Eksik'}
    }
  }}))
  await page.goto('/')
  await page.getByRole('button',{name:'Menü editörü'}).click()
  for(let i=0;i<2;i++) {
    await page.getByRole('searchbox').fill('Elma')
    await page.getByRole('button',{name:/Elma/}).click()
  }
  const opt=page.locator('.optimize')
  await opt.locator('summary').click()
  await opt.locator('[name=energy]').fill('114')
  await opt.locator('[name=allowed]').last().fill('120')
  await opt.locator('[name=confirmed]').check()
  await opt.getByText('Önizleme oluştur').click()
  await opt.getByText('Önizlemeyi plana uygula').click()
  await expect(page.getByLabel('Net gram').first()).toHaveValue('100')
  await expect(page.getByLabel('Net gram').last()).toHaveValue('120')
  await expect(opt.getByText('Önizlemeyi plana uygula')).toHaveCount(0)
})
