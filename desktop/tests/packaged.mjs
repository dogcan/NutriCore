// Run after the desktop build, under the synthetic profile created by check_bundle.py.
import assert from 'node:assert/strict'
import {execFileSync} from 'node:child_process'
import {existsSync} from 'node:fs'
import {join, resolve} from 'node:path'
import {chromium} from '@playwright/test'

const profile = process.argv[2]
const python = resolve('src-tauri/target/release/runtime/python.exe')
const origin = 'http://127.0.0.1:1429'
assert.ok(existsSync(join(profile, '.trial')))

function request(payload) {
  const output = execFileSync(python, ['-I', '-B', '-X', 'utf8', join(profile, 'guard.py')], {
    cwd:profile, input:JSON.stringify(payload), encoding:'utf8', windowsHide:true, timeout:90000,
    env:{...process.env, LOCALAPPDATA:profile, PATH:join(process.env.SystemRoot,'System32')}
  })
  return JSON.parse(output)
}

const browser = await chromium.launch({channel:'msedge', headless:true})
try {
  const page = await browser.newPage({viewport:{width:1060,height:735}})
  page.setDefaultTimeout(60000)
  page.on('dialog', dialog => dialog.accept())
  await page.exposeFunction('localTrial', request)
  await page.addInitScript(() => {
    window.__TAURI_INTERNALS__ = {invoke:async (cmd,args) => {
      if (cmd !== 'calculate') throw Error('Unexpected command')
      return window.localTrial(args.payload)
    }}
  })
  // Fulfil only local build assets. No HTTP server and no outgoing requests.
  await page.route('**/*', route => {
    const url = new URL(route.request().url())
    const name = url.pathname === '/' ? 'index.html' : url.pathname.slice(1)
    if (url.origin !== origin || !/^(index\.html|assets\/[\w.-]+)$/.test(name)) return route.abort()
    return route.fulfill({path:resolve('dist', name)})
  })
  const click = name => page.getByRole('button',{name,exact:true}).click()
  await page.goto(origin + '/')
  await click('Yedekler')
  await click('Günlük kopyalar')
  await click('Etkinleştir')
  await page.getByText('Otomatik kopyalama açık').waitFor()
  await click('Değerlendirme')
  await page.getByLabel('Vaka etiketi').fill('Deneme 01')
  await click('Kopya kaydet')
  await page.getByText('Kaydedildi',{exact:true}).waitFor()
  await page.reload()
  await click('Kayıtlar')
  await page.getByText('Deneme 01',{exact:false}).click()
  assert.equal(await page.getByLabel('Vaka etiketi').inputValue(), 'Deneme 01')
  await click('Yedekler')
  const archive = join(profile,'sample.ncb')
  const restored = join(profile,'restored.sqlite3')
  const secret = 'synthetic-trial-only'
  await page.getByLabel('Yeni yedek dosyası (.ncb)').fill(archive)
  await page.getByLabel('Yedek parolası').fill(secret)
  await page.getByLabel('Parolayı tekrar gir').fill(secret)
  await click('Yedek oluştur')
  await page.getByText('Yedek oluşturuldu ve doğrulandı.',{exact:false}).waitFor()
  await click('Doğrula ve geri yükle')
  await page.getByLabel('Yedek dosyası (.ncb)').fill(archive)
  await page.getByLabel('Yedek parolası').fill(secret)
  await click('Yedeği doğrula')
  await page.getByLabel('Yeni danışan dosyası (.sqlite3)').fill(restored)
  await page.getByLabel('Geri yükleme için aynı parolayı gir').fill(secret)
  await click('Ayrı dosyaya geri yükle')
  await page.getByText('Yeni dosya doğrulandı.',{exact:false}).waitFor()
  assert.ok(existsSync(restored))
  await click('Günlük kopyalar')
  await page.getByText('Ayrı dosyaya çıkar',{exact:true}).waitFor()
} finally {
  await browser.close()
}
