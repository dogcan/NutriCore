import { test, expect } from '@playwright/test'

test.beforeEach(async ({page}) => {
  await page.addInitScript(() => {
    const state = {actions:[] as string[], enabled:false}
    Object.assign(window,{backupTest:state,__TAURI_INTERNALS__:{
      invoke:async (command:string,{payload,mode}:any)=>{
        if (command==='backup_path') return mode==='restore'?'C:\\Trial\\separate.sqlite3':'C:\\Trial\\demo.ncb'
        state.actions.push(payload.action)
        switch(payload.action) {
          case 'summary': return {bmi:'24',low:'50',high:'80',within:true}
          case 'save': return {id:'1',backupWarning:'Kayıt başarılı. Günlük yedek doğrulanamadı.'}
          case 'backup_export':
            if (!payload.confirmed || payload.repeat!==payload.password) throw Error('confirmation')
            return {counts:[2,4,12]}
          case 'backup_check': return {counts:[2,4,12],schema:3,fingerprint:'verified'}
          case 'backup_restore':
            if (!payload.confirmed || payload.fingerprint!=='verified') throw Error('preview missing')
            return {counts:[2,4,12]}
          case 'backup_policy': state.enabled=payload.enabled
          case 'backup_status': return {enabled:state.enabled,keep:7,copies:[
            {day:'2026-01-01',id:'sample',available:false}
          ]}
        }
        return {error:'Test'}
      }
    }})
  })
  await page.goto('/')
})

test('portable backup requires two matching entries and clears both fields',async ({page})=>{
  await page.getByLabel('Vaka etiketi').fill('Taslak')
  await page.getByRole('button',{name:'Yedekler'}).click()
  await expect(page.getByText(/Kaydedilmemiş değişikliklerin var/)).toBeVisible()
  await page.getByRole('button',{name:'Seç',exact:true}).click()
  const password=page.getByLabel('Yedek parolası')
  const repeat=page.getByLabel('Parolayı tekrar gir')
  await password.fill('demo')
  await repeat.fill('different')
  await page.getByRole('button',{name:'Yedek oluştur'}).click()
  await expect(page.getByRole('alert')).toContainText('eşleşmiyor')
  expect(await page.evaluate(()=>(window as any).backupTest.actions)).not.toContain('backup_export')
  await repeat.fill('demo')
  page.once('dialog',d=>d.accept())
  await page.getByRole('button',{name:'Yedek oluştur'}).click()
  await expect(page.getByRole('status')).toContainText('2 danışan')
  await expect(password).toHaveValue('')
  await expect(repeat).toHaveValue('')
  await page.locator('aside').getByText('Değerlendirme').click()
  await expect(page.getByLabel('Vaka etiketi')).toHaveValue('Taslak')
})

test('changing the archive invalidates approval and restore binds the preview',async ({page})=>{
  await page.getByRole('button',{name:'Yedekler'}).click()
  await page.getByText('Doğrula ve geri yükle').click()
  const source=page.getByLabel('Yedek dosyası (.ncb)')
  const restore=page.getByRole('button',{name:'Ayrı dosyaya geri yükle'})
  for (const path of ['one','two']) {
    await source.fill(path+'.ncb')
    await expect(restore).toHaveCount(0)
    await page.getByLabel('Yedek parolası').fill('demo')
    await page.getByText('Yedeği doğrula').click()
    await expect(page.getByRole('status')).toContainText('v3')
    await expect(page.getByLabel('Geri yükleme için aynı parolayı gir')).toHaveValue('')
  }
  await page.getByRole('button',{name:'Seç',exact:true}).last().click()
  await page.getByLabel('Geri yükleme için aynı parolayı gir').fill('demo')
  page.once('dialog',d=>d.dismiss())
  await restore.click()
  expect(await page.evaluate(()=>(window as any).backupTest.actions)).not.toContain('backup_restore')
  page.once('dialog',d=>d.accept())
  await restore.click()
  await expect(page.getByRole('status')).toContainText('Etkin dosya değişmedi')
})

test('daily copy is opt-in and a backup warning leaves the saved state intact',async ({page})=>{
  page.on('dialog',d=>d.accept())
  await page.getByText('Kopya kaydet').click()
  await expect(page.getByText('Kaydedildi',{exact:true})).toBeVisible()
  await expect(page.getByRole('alert')).toContainText('Günlük yedek')
  await page.getByRole('button',{name:'Yedekler'}).click()
  await page.getByText('Günlük kopyalar').click()
  await expect(page.getByRole('button',{name:'Yedek doğrulanamadı'})).toBeDisabled()
  await page.getByText('Etkinleştir').click()
  await expect(page.getByText('Otomatik kopyalama açık')).toBeVisible()
  await page.getByText('Bu oturumdaki teknik hatalar',{exact:false}).click()
  await expect(page.locator('.backups details')).toContainText('DAILY')
  await expect(page.locator('.backups details')).not.toContainText('Örnek')
})
