import assert from 'node:assert/strict'
import {spawn} from 'node:child_process'
import {mkdtemp, readFile} from 'node:fs/promises'
import {createRequire} from 'node:module'
import {tmpdir} from 'node:os'
import {join,resolve} from 'node:path'
import {setTimeout as delay} from 'node:timers/promises'
import {once} from 'node:events'

const require = createRequire(resolve('frontend/package.json'))
const {chromium} = require('@playwright/test')
const directory = await mkdtemp(join(tmpdir(), 'rulebreak-dist-smoke-'))
const processes = []
let browser, currentPage
const responses = []
const browserEvents = []
function launch(command, args, added) {
  const child = spawn(command, args, {env: {...process.env, ...added}, detached: true, stdio:'ignore'})
  processes.push(child)
}
async function ready(url) {
  for(let i=0;i<150;i++){
    if(processes.some(p => p.exitCode !== null)) throw Error('Server stopped before health check')
    try { if((await fetch(url)).ok) return } catch {}
    await delay(100)
  }
  throw Error('Health check timed out at '+url)
}
try {
  launch('.venv/bin/uvicorn',['rulebreak.api.main:app','--host','127.0.0.1','--port','8012'],{RULEBREAK_DB_PATH:join(directory,'rules.sqlite')})
  launch('npm',['run','preview','--prefix','frontend','--','--port','4173','--strictPort'],{RULEBREAK_API_PORT:'8012'})
  const url = 'http://127.0.0.1:4173'
  await ready(url+'/api/v1/health')
  browser = await chromium.launch({headless:true})
  const context = await browser.newContext({serviceWorkers:'block'})
  const destinations = new Set()
  const external = []
  const errors = []
  function collect(raw) {
    const u = new URL(raw)
    destinations.add(u.origin)
    if(u.hostname !== '127.0.0.1') { external.push(raw); return false }
    return true
  }
  await context.route(/^https?:\/\//, route => collect(route.request().url()) ? route.continue() : route.abort())
  await context.routeWebSocket(/.*/, ws => collect(ws.url()) ? ws.connectToServer() : ws.close())
  const page = currentPage = await context.newPage()
  page.on('response', response => responses.push([response.status(),new URL(response.url()).pathname]))
  page.on('pageerror', e => browserEvents.push(e.message))
  page.on('console', msg => { if (msg.type() === 'error') browserEvents.push(msg.text()) })
  page.on('pageerror', e => errors.push(e.message))
  page.setDefaultTimeout(15000)
  await page.goto(url)
  const button = name => page.getByRole('button',{name,exact:true})
  await button('커넥트 포 · 마지막 네 칸 열기').click()
  await page.getByText('규칙 검증 V2',{exact:true}).click()
  await button('현재 규칙 검사').click()
  await page.getByText('확정 결함',{exact:true}).first().waitFor()
  const downloading = page.waitForEvent('download')
  await button('검증 보고서 내보내기').click()
  const download = await downloading
  const report = JSON.parse(await readFile(await download.path(),'utf8'))
  assert.equal(report.analysis.status,'CONFIRMED')
  assert.ok(report.analysis.findings[0].moves.length)
  assert.equal(report.source,await page.getByLabel('YAML 소스').inputValue())
  assert.deepEqual(external,[])
  assert.deepEqual(errors,[])
  console.log(JSON.stringify({chromium:browser.version(),frontend:'vite preview (dist)',origins:[...destinations],external,page_errors:errors,status:report.analysis.status,findings:report.analysis.findings.length,source_matches:true},null,2))
} catch (error) {
  if (currentPage) console.error(JSON.stringify({responses, browserEvents, body: (await currentPage.locator('body').innerText()).slice(0,8000)},null,2))
  throw error
} finally {
  if(browser) await browser.close()
  await Promise.all(processes.map(child => {
    if(child.exitCode !== null) return
    const stopped = once(child,'exit')
    try { process.kill(-child.pid,'SIGTERM') } catch {}
    return stopped
  }))
}
