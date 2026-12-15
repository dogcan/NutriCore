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
