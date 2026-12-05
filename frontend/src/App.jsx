import React, { useCallback, useEffect, useState } from 'react'

// 页序：传感册 → 关节态 → 教索核，三页齐了才挂力矩闩模块。
const PAGES = ["教索屏", "录点链", "回放轨", "急停栓", "围栏区", "传感册", "关节态", "教索核", "力矩闩"]
const LIST_MAP = {
  录点链: '录点链',
  回放轨: '回放轨',
  急停栓: '急停栓',
  围栏区: '围栏区',
  关节态: '关节态',
  传感册: '传感册',
  教索核: null,
  教索屏: null,
  力矩闩: null,
}

async function api(path, opts) {
  const r = await fetch(path, {
    headers: { 'Content-Type': 'application/json' },
    ...opts,
  })
  if (!r.ok) throw new Error(await r.text())
  return r.json()
}

function post(path, body) {
  return api(path, { method: 'POST', body: body ? JSON.stringify(body) : undefined })
}

function 回执文案(path, r) {
  if (!r || typeof r !== 'object') return String(r)
  if (r.ok === false) return `未成：${r.错码 || '未知原因'}`
  if (path.includes('清场归零')) return `已清场。急停${r.急停 || '松'}，围栏 ${r.围栏 ?? '—'} 区开着。`
  if (path.includes('灌一撮录点')) {
    const rows = r.行 || []
    const list = rows.map((x) => `${x.点号}（序 ${x.序}）`).join('、')
    return `已灌录点 ${rows.length} 条${list ? '：' + list : '。'}`
  }
  if (path.includes('开回放')) return `已开回放。轨号 ${r.轨号 || '—'}，进度序 ${r.进度序 ?? '—'}。`
  if (path.includes('扳急停')) return `急停已扳。打断回放轨 ${r.打断轨 ?? 0} 条。`
  if (path.includes('松急停')) return `急停已松。`
  if (path.includes('半截录点')) return r.半截脏 ? '已打半截录点脏标，教索核会未齐。' : '半截录点已执行。'
  return '操作完成。'
}

function 表({ rows }) {
  const cols = rows[0] ? Object.keys(rows[0]) : []
  if (!rows.length) return <p className="hint">暂无行。</p>
  return (
    <table>
      <thead>
        <tr>{cols.map((c) => <th key={c}>{c}</th>)}</tr>
      </thead>
      <tbody>
        {rows.map((row, i) => (
          <tr key={i}>
            {cols.map((c) => <td key={c}>{String(row[c] ?? '')}</td>)}
          </tr>
        ))}
      </tbody>
    </table>
  )
}

// 传感册页：对曲线快照（通道名与冻录入口拆开录入）。
function 快照面板({ notify, refresh }) {
  const [f, setF] = useState({ 传感号: '感甲', 通道名: '力矩通道甲', 冻录入口: '冻录甲', 峰值: '12.5', 阈值: '10' })
  const [快照号, set快照号] = useState('')
  const [导, set导] = useState({ 行: [] })
  const load = useCallback(() => api('/api/力矩闩/快照导出').then(set导), [])
  useEffect(() => { load() }, [load])
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })

  async function 记快照() {
    const r = await post('/api/力矩闩/记曲线快照', {
      传感号: f.传感号, 通道名: f.通道名, 冻录入口: f.冻录入口,
      峰值: Number(f.峰值), 阈值: Number(f.阈值),
    })
    if (r.ok === false) return notify(`未成：${r.错码}`)
    set快照号(r.快照号)
    notify(`快照已记：${r.快照号}（臂 ${r.臂号}，世代 ${r.力矩世代}，超限 ${r.超限 ? '是' : '否'}）`)
    await load()
  }
  async function 触闩() {
    const r = await post('/api/力矩闩/触闩记账', { 快照号: 快照号 || 导.行[0]?.快照号 })
    if (r.ok === false) return notify(`未成：${r.错码}`)
    notify(r.幂等 ? `该快照已触闩：证号 ${r.证号}` : `触闩记账落闩：证号 ${r.证号}，世代 ${r.力矩世代}`)
    set快照号('')
    await Promise.all([load(), refresh()])
  }
  return (
    <section className="子面">
      <h3>曲线快照 → 触闩记账（权威轴）</h3>
      <div className="form">
        <label>传感号<input value={f.传感号} onChange={set('传感号')} /></label>
        <label>示波器通道名<input value={f.通道名} onChange={set('通道名')} /></label>
        <label>冻录入口<input value={f.冻录入口} onChange={set('冻录入口')} /></label>
        <label>峰值<input value={f.峰值} onChange={set('峰值')} inputMode="decimal" /></label>
        <label>阈值<input value={f.阈值} onChange={set('阈值')} inputMode="decimal" /></label>
      </div>
      <div className="actions">
        <button className="jog" onClick={记快照}>记曲线快照</button>
        <button className="warn" onClick={触闩}>触闩记账</button>
        <span className="hint">待触快照号：{快照号 || 导.行[0]?.快照号 || '—'}</span>
      </div>
      <p className="hint">快照号与闩证号同屏可对拍；通道名与冻录入口拆列。</p>
      <表 rows={导.行} />
    </section>
  )
}

// 关节态页：看拒位旁注；旁注轴封死，持闩恒 0，双轴并行即错。
function 旁注面板({ notify }) {
  const [臂号, set臂号] = useState('臂甲')
  const [摘要, set摘要] = useState('拒位摘要-x')
  const [rows, setRows] = useState([])
  const load = useCallback(() => api('/api/力矩闩/列表/旁注账').then(setRows), [])
  useEffect(() => { load() }, [load])
  async function 旁注() {
    const r = await post('/api/力矩闩/关节态旁注', { 臂号, 拒位摘要: 摘要 })
    notify(r.ok === false ? `旁注被拒（预期）：${r.错码}；注号 ${r.注号 ?? '—'}，持闩恒 0` : '旁注已记')
    await load()
  }
  return (
    <section className="子面">
      <h3>拒位旁注（封死轴，不得持闩）</h3>
      <div className="form">
        <label>臂号<input value={臂号} onChange={(e) => set臂号(e.target.value)} /></label>
        <label>拒位摘要<input value={摘要} onChange={(e) => set摘要(e.target.value)} /></label>
      </div>
      <div className="actions">
        <button className="warn" onClick={旁注}>关节态拒位旁注</button>
      </div>
      <表 rows={rows} />
    </section>
  )
}

// 教索核页：闩列（臂号、闩证有无、闩态、力矩世代；证号与臂号同屏）。
function 闩核列面({ notify }) {
  const [d, setD] = useState({ 列: [] })
  const load = useCallback(() => api('/api/力矩闩/闩核列').then(setD), [])
  useEffect(() => { load() }, [load])
  const [证号, set证号] = useState('')
  async function 核证() {
    const r = await post('/api/力矩闩/核闩证', { 证号 })
    if (r.ok === false) return notify(`未成：${r.错码}`)
    notify(`核闩证：证号 ${r.证号}｜臂号 ${r.臂号}｜力矩世代 ${r.力矩世代}｜态 ${r.态}｜有效 ${r.有效}`)
  }
  return (
    <section className="子面">
      <h3>力矩闩核列（权威轴：{d.权威轴 || '—'}）</h3>
      <表 rows={d.列} />
      <div className="form">
        <label>闩证号<input placeholder="贴入证号核三要素" value={证号} onChange={(e) => set证号(e.target.value)} /></label>
      </div>
      <div className="actions"><button className="jog" onClick={核证}>核闩证（臂号/世代/证号）</button></div>
    </section>
  )
}

// 力矩闩页：力矩灯、点动与复位拆色、半写/砍半、点动账。
function 闩控面板({ notify, refresh }) {
  const [态, set态] = useState({ 臂: [] })
  const [票, set票] = useState({})
  const [账, set账] = useState([])
  const load = useCallback(async () => {
    set态(await api('/api/力矩闩/态概况'))
    set账(await api('/api/力矩闩/列表/点动账'))
  }, [])
  useEffect(() => { load() }, [load])
  const 票of = (臂号) => 票[臂号] ?? 态.臂.find((x) => x.臂号 === 臂号)?.证号 ?? ''

  async function 点动(臂号) {
    const r = await post('/api/力矩闩/点动', { 臂号, 证号: 票of(臂号) || null })
    notify(r.ok ? `点动绿：步号 ${r.步号}` : `点动红：${r.错码}`)
    await Promise.all([load(), refresh()])
  }
  async function 复位(臂号) {
    const r = await post('/api/力矩闩/复位复测', { 臂号 })
    if (r.ok === false) return notify(`未成：${r.错码}`)
    set票({ ...票, [臂号]: r.证号 })
    notify(`复位复测：${臂号} 松闩，新证号 ${r.证号}，世代 ${r.力矩世代}`)
    await Promise.all([load(), refresh()])
  }
  async function 半写(臂号) {
    const r = await post('/api/力矩闩/半写闩证', { 臂号 })
    notify(r.ok ? `半写残票：${r.证号}（可点=${r.可点}，禁止假可点）` : `未成：${r.错码}`)
    await load()
  }
  async function 砍半() {
    const r = await post('/api/力矩闩/砍半回空')
    notify(r.ok ? `砍半回空：清残票 ${r.清回空} 张，闩态不动` : `未成：${r.错码}`)
    await load()
  }
  return (
    <section className="子面">
      <h3>力矩灯与点动</h3>
      <div className="灯列">
        {态.臂.map((x) => {
          const 落 = x.闩态 === '落'
          return (
            <div className={`灯卡 ${落 ? '落' : '松'}`} key={x.臂号}>
              <div className="灯-row">
                <span className={`lamp ${落 ? 'red' : 'green'}`} />
                <b>{x.臂号}</b>
                <span>{落 ? '闩落·禁点' : '松闩'}</span>
                <span className="hint">世代 {x.力矩世代}</span>
              </div>
              <p className="hint">证号：{x.证号 || '无'}</p>
              <label className="票入">闩证号<input value={票of(x.臂号)} onChange={(e) => set票({ ...票, [x.臂号]: e.target.value })} /></label>
              <div className="actions">
                {/* 力矩灯禁止闩落画可点：落闩时点动键直接置灰 */}
                <button className="jog" disabled={落} onClick={() => 点动(x.臂号)}>
                  {落 ? '点动（闩落禁点）' : '点动'}
                </button>
                <button className="reset" onClick={() => 复位(x.臂号)}>复位复测</button>
                <button onClick={() => 半写(x.臂号)}>半写闩证</button>
              </div>
            </div>
          )
        })}
      </div>
      <div className="actions"><button className="warn" onClick={砍半}>砍半回空</button></div>
      <h3>点动账</h3>
      <表 rows={账.slice().reverse()} />
    </section>
  )
}

export default function App() {
  const [page, setPage] = useState('教索屏')
  const [概, set概] = useState(null)
  const [rows, setRows] = useState([])
  const [核, set核] = useState(null)
  const [msg, setMsg] = useState('')

  const refresh = useCallback(async () => {
    const g = await api('/api/情概况')
    set概(g)
    if (page === '教索核') {
      set核(await api('/api/教索核'))
      setRows([])
    } else if (LIST_MAP[page]) {
      setRows(await api('/api/列表/' + LIST_MAP[page]))
      set核(null)
    } else {
      setRows([])
      set核(null)
    }
  }, [page])

  useEffect(() => { refresh().catch((e) => setMsg(String(e))) }, [refresh])
  const notify = useCallback((m) => setMsg(m), [])

  async function act(path, body) {
    setMsg('')
    try {
      const r = await post(path, body)
      setMsg(回执文案(path, r))
      await refresh()
    } catch (e) {
      setMsg(`失败：${e.message || String(e)}`)
    }
  }

  return (
    <div className="shell">
      <header className="hero">
        <div>
          <p className="eyebrow">机器人示教控制</p>
          <h1>教索</h1>
          <p className="lede">录点成链，回放受急停与围栏约束；力矩曲线越阈触闩，闩落拒步、核证放行。</p>
        </div>
        <div className="stats">
          <div><b>{概?.录点活 ?? '—'}</b><span>录点活</span></div>
          <div><b>{概?.回放中 ?? '—'}</b><span>回放中</span></div>
          <div className={概?.急停态 === '扳' ? 'danger' : ''}><b>{概?.急停态 ?? '—'}</b><span>急停</span></div>
        </div>
      </header>

      <main className="panel">
        {page === '教索屏' && (
          <section>
            <h2>教索屏</h2>
            <div className="actions">
              <button onClick={() => act('/api/清场归零')}>清场归零</button>
              <button onClick={() => act('/api/灌一撮录点', { 条数: 3 })}>灌一撮录点</button>
              <button onClick={() => act('/api/开回放')}>开回放</button>
              <button className="warn" onClick={() => act('/api/扳急停')}>扳急停</button>
              <button onClick={() => act('/api/松急停')}>松急停</button>
              <button onClick={() => act('/api/半截录点')}>半截录点</button>
            </div>
            <p className="hint">先清场灌点，再开回放；急停扳起后回放须停。力矩闩 seed：臂甲已超限闩落。</p>
          </section>
        )}

        {page === '教索核' && 核 && (
          <section>
            <h2>教索核</h2>
            <p className={核.核对位 === '通过' ? 'ok' : 'bad'}>核对位：{核.核对位}</p>
            <table>
              <tbody>
                {Object.entries(核).map(([k, v]) => (
                  <tr key={k}><th>{k}</th><td>{String(v)}</td></tr>
                ))}
              </tbody>
            </table>
            <闩核列面 notify={notify} />
          </section>
        )}

        {page === '传感册' && (
          <section>
            <h2>传感册</h2>
            <表 rows={rows} />
            <快照面板 notify={notify} refresh={refresh} />
          </section>
        )}

        {page === '关节态' && (
          <section>
            <h2>关节态（主写底座，力矩闩旁听不写）</h2>
            <表 rows={rows} />
            <旁注面板 notify={notify} />
          </section>
        )}

        {page === '力矩闩' && (
          <section>
            <h2>力矩闩 gate</h2>
            <p className="hint">权威轴唯一：传感册力矩曲线快照触闩记账；关节态拒位旁注轴封死。点动键与复位复测键拆色。</p>
            <闩控面板 notify={notify} refresh={refresh} />
          </section>
        )}

        {LIST_MAP[page] && page !== '传感册' && page !== '关节态' && (
          <section>
            <h2>{page}</h2>
            <div className="actions">
              {page === '录点链' && <button onClick={() => act('/api/灌一撮录点', { 条数: 3 })}>灌一撮录点</button>}
              {page === '回放轨' && <button onClick={() => act('/api/开回放')}>开回放</button>}
              {page === '急停栓' && (
                <>
                  <button className="warn" onClick={() => act('/api/扳急停')}>扳急停</button>
                  <button onClick={() => act('/api/松急停')}>松急停</button>
                </>
              )}
            </div>
            <表 rows={rows} />
          </section>
        )}

        {msg && <p className="msg">{msg}</p>}
      </main>

      <nav className="dock">
        {PAGES.map((p) => (
          <button key={p} className={page === p ? 'on' : ''} onClick={() => setPage(p)}>{p}</button>
        ))}
      </nav>
    </div>
  )
}
