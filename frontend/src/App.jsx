import { useEffect, useMemo, useState } from 'react'
import axios from 'axios'
import { AnimatePresence, motion, useReducedMotion } from 'framer-motion'
import { BarChart, Bar, PieChart, Pie, Cell, LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from 'recharts'
import {
  Archive, ArrowLeftRight, BarChart3, Bell, Building2, ChevronRight, ClipboardCheck,
  FileDown, LayoutDashboard, LogOut, Menu, Package, Search, Settings, ShieldCheck,
  UserCircle, Users, Wrench, X
} from 'lucide-react'
import { Navigate, NavLink, Route, Routes, useNavigate, useParams } from 'react-router-dom'

const api = axios.create({ baseURL: '/api/v1' })
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('uams_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

const money = (value) => new Intl.NumberFormat('en-US', { maximumFractionDigits: 0 }).format(Number(value || 0))
const palette = ['#4B2E23', '#795548', '#D7B98E', '#E8A94B', '#82766B']

function Login({ onLogin }) {
  const [form, setForm] = useState({ username: 'admin', password: '' })
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const submit = async (event) => {
    event.preventEvent?.()
    event.preventDefault()
    setLoading(true); setError('')
    try {
      const { data } = await api.post('/auth/login', form)
      localStorage.setItem('uams_token', data.access_token)
      localStorage.setItem('uams_user', JSON.stringify(data.user))
      onLogin(data.user)
    } catch (err) {
      setError(err.response?.data?.detail || 'Unable to sign in')
    } finally { setLoading(false) }
  }
  return <main className="reference-login-page">
    <div className="reference-stars" aria-hidden="true">
      {Array.from({ length: 42 }).map((_, index) => <span key={index} className={`reference-star reference-star-${index + 1}`}/>)}
    </div>
    <div className="reference-orbit orbit-a" aria-hidden="true"/><div className="reference-orbit orbit-b" aria-hidden="true"/>
    <div className="campus-silhouette silhouette-left" aria-hidden="true"><i/><i/><i/><b/><span/></div>
    <div className="campus-silhouette silhouette-right" aria-hidden="true"><i/><i/><i/><b/><span/></div>
    <motion.section className="reference-login-panel" initial={{ opacity: 0, y: 18, scale: .98 }} animate={{ opacity: 1, y: 0, scale: 1 }} transition={{ duration: .6, ease: 'easeOut' }}>
      <div className="reference-brand">
        <div className="reference-brand-icon"><Archive size={25}/></div>
        <div><strong>UNIVERSITY ASSET MANAGEMENT</strong><span>INSTITUTIONAL OPERATIONS</span></div>
      </div>
      <div className="reference-login-card">
        <div className="reference-card-heading"><h1>Welcome back</h1><p>Sign in to continue to your workspace.</p></div>
        <form onSubmit={submit}>
          <label><span><UserCircle size={14}/> Username or email</span><input value={form.username} autoComplete="username" onChange={(e) => setForm({ ...form, username: e.target.value })}/></label>
          <label><span><Archive size={14}/> Password</span><input type="password" value={form.password} autoComplete="current-password" onChange={(e) => setForm({ ...form, password: e.target.value })}/></label>
          {error && <div className="form-error">{error}</div>}
          <button type="button" className="reference-forgot">Forgot password?</button>
          <button className="reference-submit" disabled={loading}>{loading ? 'Signing in...' : 'Sign in'}<ChevronRight size={17}/></button>
        </form>
        <div className="reference-footer"><ShieldCheck size={14}/><span>Protected university workspace</span></div>
      </div>
    </motion.section>
  </main>
}

function Sidebar({ open, setOpen, user, onLogout }) {
  const items = [
    ['/dashboard', LayoutDashboard, 'Overview'], ['/assets', Package, 'Assets Registry'], ['/departments', Building2, 'Departments'],
    ['/allocations', ClipboardCheck, 'Allocations'], ['/maintenance', Wrench, 'Maintenance'], ['/depreciation', BarChart3, 'Financial Reports'],
    ['/audit', ShieldCheck, 'Audit Logs'], ['/settings', Settings, 'Settings'],
  ]
  return <><div className={`sidebar-backdrop ${open ? 'show' : ''}`} onClick={() => setOpen(false)} />
    <aside className={`sidebar ${open ? 'open' : ''}`}>
      <div className="brand"><div className="brand-mark"><Archive size={20}/></div><div><strong>UNIVERSITY ASSET</strong><span>MANAGEMENT</span></div><button className="icon-button sidebar-close" onClick={() => setOpen(false)}><X size={18}/></button></div>
      <nav>{items.map(([path, Icon, label]) => <NavLink key={path} to={path} onClick={() => setOpen(false)} className={({ isActive }) => isActive ? 'nav-link active' : 'nav-link'}><Icon size={18}/><span>{label}</span></NavLink>)}</nav>
      <div className="sidebar-user"><div className="avatar">{user?.full_name?.[0] || 'U'}</div><div><strong>{user?.full_name}</strong><span>{user?.role?.name}</span></div><button title="Logout" onClick={onLogout} className="icon-button"><LogOut size={17}/></button></div>
    </aside></>
}

function WelcomeBanner() {
  const reduced = useReducedMotion()
  const navigate = useNavigate()
  return <motion.section className="welcome-banner" initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: .55 }}>
    <div className="banner-waves"/><div className="banner-copy">
      <motion.h1 initial={{ opacity: 0, x: -10 }} animate={{ opacity: 1, x: 0 }}>Welcome Home <span>👋</span></motion.h1>
      <h2>Manage smarter. Track better.</h2><p>Your central workspace for monitoring university assets, managing departments and tracking institutional resources.</p>
      <motion.button whileHover={reduced ? {} : { y: -2 }} whileTap={{ scale: .98 }} className="gold-button" onClick={() => navigate('/assets')}>Explore Dashboard <ChevronRight size={17}/></motion.button>
    </div>
    <motion.div className="office-illustration" animate={reduced ? {} : { y: [0, -7, 0] }} transition={{ duration: 5, repeat: Infinity, ease: 'easeInOut' }}>
      <div className="sun-glow"/><div className="cabinet left"><i/><i/><i/></div><div className="cabinet right"><i/><i/><i/></div>
      <div className="plant"><b/><i/><i/><i/></div><div className="desk"><div className="monitor"/><div className="screen-line"/><div className="desk-top"/><div className="chair"/></div>
      <motion.div className="float-icon icon-one" animate={reduced ? {} : { y: [0,-5,0], rotate: [0,3,0] }}><Package size={19}/></motion.div>
      <motion.div className="float-icon icon-two" animate={reduced ? {} : { y: [0,6,0], rotate: [0,-4,0] }}><Building2 size={18}/></motion.div>
    </motion.div>
  </motion.section>
}

function Shell({ user, onLogout, children }) {
  const [open, setOpen] = useState(false)
  return <div className="app-shell"><Sidebar open={open} setOpen={setOpen} user={user} onLogout={onLogout}/>
    <div className="main-column"><header className="topbar"><button className="icon-button menu-button" onClick={() => setOpen(true)}><Menu size={20}/></button><div className="topbar-title"><span>University Asset Management</span><small>Institutional workspace</small></div><div className="top-actions"><button className="icon-button"><Bell size={18}/></button><NavLink className="top-profile" to="/profile"><div className="avatar small">{user?.full_name?.[0] || 'U'}</div><span>{user?.full_name}</span></NavLink></div></header><main className="content">{children}</main></div>
  </div>
}

function StatCard({ label, value, icon: Icon, accent, trend }) {
  return <motion.article className="stat-card" initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }}><div className="stat-icon" style={{ background: accent }}><Icon size={20}/></div><div><span>{label}</span><strong>{value}</strong>{trend && <small>{trend}</small>}</div></motion.article>
}

const INITIAL_DASHBOARD_ASSETS = [
  { id: 1, assetId: 'AST-2026-001', name: 'Mac Studio Workstation', category: 'ICT Equipment', department: 'Computer Science', custodian: 'Dr. N. Kimaro', status: 'Operational', purchaseDate: '2025-09-12', bookValue: 4860000 },
  { id: 2, assetId: 'AST-2026-014', name: 'Epson 4K Projector', category: 'Presentation', department: 'Lecture Theatre', custodian: 'A. Mwangi', status: 'Operational', purchaseDate: '2025-11-03', bookValue: 1640000 },
  { id: 3, assetId: 'AST-2025-088', name: 'Dell PowerEdge R760', category: 'Servers', department: 'IT Services', custodian: 'I. Msuya', status: 'Maintenance', purchaseDate: '2024-06-20', bookValue: 7820000 },
  { id: 4, assetId: 'AST-2024-042', name: 'University Coaster Bus', category: 'Vehicles', department: 'Transport', custodian: 'J. Mollel', status: 'Operational', purchaseDate: '2024-02-14', bookValue: 28500000 },
  { id: 5, assetId: 'AST-2025-031', name: 'Ergonomic Lab Chairs', category: 'Furniture', department: 'Engineering', custodian: 'E. Hassan', status: 'Operational', purchaseDate: '2025-04-18', bookValue: 920000 },
  { id: 6, assetId: 'AST-2023-109', name: 'Scientific Spectrometer', category: 'Laboratory', department: 'Science', custodian: 'Dr. S. Kweka', status: 'Retired', purchaseDate: '2023-08-01', bookValue: 4100000 },
]

function Dashboard() {
  const [assets, setAssets] = useState(() => { try { return JSON.parse(localStorage.getItem('uams_dashboard_assets')) || INITIAL_DASHBOARD_ASSETS } catch { return INITIAL_DASHBOARD_ASSETS } })
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('All')
  const [selectedAsset, setSelectedAsset] = useState(null)
  const [showAdd, setShowAdd] = useState(false)
  const [currency, setCurrency] = useState('TZS')
  const [newAsset, setNewAsset] = useState({ name: '', assetId: '', category: 'ICT Equipment', department: 'Computer Science', custodian: '', status: 'Operational', purchaseDate: '', bookValue: '' })
  useEffect(() => { localStorage.setItem('uams_dashboard_assets', JSON.stringify(assets)) }, [assets])

  const filtered = assets.filter((asset) => {
    const matchesSearch = `${asset.assetId} ${asset.name} ${asset.department} ${asset.custodian}`.toLowerCase().includes(search.toLowerCase())
    return matchesSearch && (statusFilter === 'All' || asset.status === statusFilter)
  })
  const totalValue = assets.reduce((sum, asset) => sum + Number(asset.bookValue || 0), 0)
  const maintenanceCount = assets.filter((asset) => asset.status === 'Maintenance').length
  const operationalCount = assets.filter((asset) => asset.status !== 'Retired').length
  const utilization = assets.length ? Math.round((operationalCount / assets.length) * 100) : 0
  const departmentValues = ['Computer Science', 'IT Services', 'Engineering', 'Lecture Theatre', 'Transport', 'Science'].map((department) => ({ name: department, value: assets.filter((asset) => asset.department === department).reduce((sum, asset) => sum + Number(asset.bookValue || 0), 0) / 1000000 }))
  const conditionData = [{ name: 'Operational', value: assets.filter((a) => a.status === 'Operational').length }, { name: 'Maintenance', value: maintenanceCount }, { name: 'Retired', value: assets.filter((a) => a.status === 'Retired').length }]

  const formatValue = (value) => currency === 'USD' ? `$${(value / 2600).toLocaleString(undefined, { maximumFractionDigits: 0 })}` : `TZS ${(value / 1000000).toFixed(2)}M`
  const updateStatus = (assetId, status) => { setAssets((current) => current.map((asset) => asset.assetId === assetId ? { ...asset, status } : asset)); setSelectedAsset((current) => current?.assetId === assetId ? { ...current, status } : current) }
  const addAsset = (event) => { event.preventDefault(); const asset = { ...newAsset, id: Date.now(), assetId: newAsset.assetId || `AST-2026-${String(assets.length + 1).padStart(3, '0')}`, bookValue: Number(newAsset.bookValue || 0) }; setAssets((current) => [asset, ...current]); setShowAdd(false); setNewAsset({ name: '', assetId: '', category: 'ICT Equipment', department: 'Computer Science', custodian: '', status: 'Operational', purchaseDate: '', bookValue: '' }) }
  const exportCsv = () => { const headers = ['Asset ID','Name','Category','Department','Custodian','Status','Purchase Date','Book Value']; const rows = filtered.map((asset) => [asset.assetId,asset.name,asset.category,asset.department,asset.custodian,asset.status,asset.purchaseDate,asset.bookValue]); const csv = [headers,...rows].map((row) => row.map((value) => `"${String(value).replaceAll('"','""')}"`).join(',')).join('\n'); const url = URL.createObjectURL(new Blob([csv], { type:'text/csv;charset=utf-8' })); const link = document.createElement('a'); link.href = url; link.download = 'university-assets.csv'; link.click(); URL.revokeObjectURL(url) }

  return (
    <div className="operations-dashboard">
      <div className="dashboard-heading"><div><p className="eyebrow">Institutional operations</p><h1>Asset overview</h1><span>Real-time university resource visibility</span></div><div className="dashboard-tools"><select value={currency} onChange={(event) => setCurrency(event.target.value)} aria-label="Currency"><option>TZS</option><option>USD</option></select><select aria-label="Fiscal year"><option>2025 / 2026</option><option>2024 / 2025</option></select><button className="gold-action" onClick={() => setShowAdd(true)}><span>+</span> Add asset</button></div></div>
      <div className="kpi-grid">
        <StatCard label="Total Asset Value" value={formatValue(totalValue)} icon={BarChart3} accent="#E5B869" trend="+8.4%"/>
        <StatCard label="Active Equipment" value={operationalCount} icon={Package} accent="#E5B869" trend="+12 units"/>
        <StatCard label="Pending Maintenance" value={maintenanceCount} icon={Wrench} accent="#E5B869" trend="Needs review"/>
        <StatCard label="Utilization Rate" value={`${utilization}%`} icon={ClipboardCheck} accent="#E5B869" trend="+3.1%"/>
      </div>
      <div className="dashboard-analytics">
        <ChartCard title="Asset value by department" subtitle="Book value, TZS millions"><ResponsiveContainer width="100%" height={260}><BarChart data={departmentValues} margin={{ top:8,right:8,left:-12,bottom:0 }}><CartesianGrid stroke="#E5B86912" vertical={false}/><XAxis dataKey="name" tick={{ fill:'#C9B9A6',fontSize:10 }} axisLine={false} tickLine={false}/><YAxis tick={{ fill:'#C9B9A6',fontSize:10 }} axisLine={false} tickLine={false}/><Tooltip cursor={{ fill:'#E5B86908' }} contentStyle={{ background:'#2B1C14',border:'1px solid #E5B86955',color:'#F7F3EE' }}/><Bar dataKey="value" fill="#E5B869" radius={[5,5,0,0]} barSize={34}/></BarChart></ResponsiveContainer></ChartCard>
        <ChartCard title="Lifecycle breakdown" subtitle="Current equipment status"><div className="lifecycle-layout"><ResponsiveContainer width="55%" height={260}><PieChart><Pie data={conditionData} dataKey="value" innerRadius={62} outerRadius={92} paddingAngle={3}>{conditionData.map((entry,index) => <Cell key={entry.name} fill={["#E5B869","#A98262","#5E4A3C"][index]}/>)}</Pie><Tooltip contentStyle={{ background:'#2B1C14',border:'1px solid #E5B86955' }}/></PieChart></ResponsiveContainer><div className="lifecycle-legend">{conditionData.map((item,index) => <div key={item.name}><span style={{ background:["#E5B869","#A98262","#5E4A3C"][index] }}/><p>{item.name}<strong>{item.value}</strong></p></div>)}</div></div></ChartCard>
      </div>
      <section className="asset-panel"><div className="asset-panel-heading"><div><p className="eyebrow">Registry</p><h2>University assets</h2></div><button className="secondary-export" onClick={exportCsv}><FileDown size={16}/> Export CSV</button></div><div className="asset-toolbar"><div className="dashboard-search"><Search size={16}/><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search asset tag, name or department"/></div><div className="status-filters">{['All','Operational','Maintenance','Retired'].map((status) => <button key={status} className={statusFilter === status ? 'active' : ''} onClick={() => setStatusFilter(status)}>{status}</button>)}</div></div><div className="table-wrap operations-table"><table><thead><tr><th>Asset ID</th><th>Equipment</th><th>Department</th><th>Custodian</th><th>Status</th><th>Purchase date</th><th>Book value</th><th>Action</th></tr></thead><tbody>{filtered.map((asset) => <tr key={asset.id}><td className="asset-tag">{asset.assetId}</td><td><strong>{asset.name}</strong><span>{asset.category}</span></td><td>{asset.department}</td><td>{asset.custodian}</td><td><span className={`asset-status ${asset.status.toLowerCase()}`}>{asset.status}</span></td><td>{asset.purchaseDate}</td><td className="tabular">{formatValue(asset.bookValue)}</td><td><button className="row-action" onClick={() => setSelectedAsset(asset)}>View</button></td></tr>)}</tbody></table>{filtered.length === 0 && <div className="empty-state"><strong>No assets found</strong><span>Adjust the search or status filter.</span></div>}</div></section>
      <section className="operations-bottom"><div className="queue-panel"><div className="panel-head"><div><p className="eyebrow">Operations queue</p><h2>Maintenance & allocations</h2></div><button className="text-action">View all</button></div><div className="queue-list"><div className="queue-item"><div className="queue-icon"><Wrench size={16}/></div><div><strong>Server cooling inspection</strong><span>IT Services · Tomorrow, 09:30</span></div><button onClick={() => updateStatus('AST-2025-088','Operational')}>Resolve</button></div><div className="queue-item"><div className="queue-icon"><ArrowLeftRight size={16}/></div><div><strong>Projector transfer overdue</strong><span>Lecture Theatre · 2 days overdue</span></div><button>Approve</button></div></div></div></section>
      {showAdd && <div className="modal-backdrop" onMouseDown={(event) => event.target === event.currentTarget && setShowAdd(false)}><motion.form className="asset-modal" onSubmit={addAsset} initial={{ opacity:0,y:18,scale:.98 }} animate={{ opacity:1,y:0,scale:1 }}><div className="modal-heading"><div><p className="eyebrow">Registry</p><h2>Register new asset</h2></div><button type="button" className="icon-button" onClick={() => setShowAdd(false)}><X size={18}/></button></div><div className="asset-form-grid"><label>Asset name<input required value={newAsset.name} onChange={(e) => setNewAsset({ ...newAsset,name:e.target.value })}/></label><label>Asset ID<input value={newAsset.assetId} onChange={(e) => setNewAsset({ ...newAsset,assetId:e.target.value })} placeholder="Generated automatically"/></label><label>Category<select value={newAsset.category} onChange={(e) => setNewAsset({ ...newAsset,category:e.target.value })}><option>ICT Equipment</option><option>Presentation</option><option>Servers</option><option>Vehicles</option><option>Furniture</option><option>Laboratory</option></select></label><label>Department<select value={newAsset.department} onChange={(e) => setNewAsset({ ...newAsset,department:e.target.value })}><option>Computer Science</option><option>IT Services</option><option>Engineering</option><option>Lecture Theatre</option><option>Transport</option><option>Science</option></select></label><label>Custodian<input required value={newAsset.custodian} onChange={(e) => setNewAsset({ ...newAsset,custodian:e.target.value })}/></label><label>Purchase date<input required type="date" value={newAsset.purchaseDate} onChange={(e) => setNewAsset({ ...newAsset,purchaseDate:e.target.value })}/></label><label>Book value<input required type="number" min="0" value={newAsset.bookValue} onChange={(e) => setNewAsset({ ...newAsset,bookValue:e.target.value })}/></label><label>Status<select value={newAsset.status} onChange={(e) => setNewAsset({ ...newAsset,status:e.target.value })}><option>Operational</option><option>Maintenance</option><option>Retired</option></select></label></div><div className="modal-actions"><button type="button" className="secondary-export" onClick={() => setShowAdd(false)}>Cancel</button><button className="gold-action" type="submit">Register asset</button></div></motion.form></div>}
      {selectedAsset && <><div className="drawer-backdrop" onClick={() => setSelectedAsset(null)}/><motion.aside className="asset-drawer" initial={{ x:'100%' }} animate={{ x:0 }}><div className="drawer-heading"><div><p className="eyebrow">Asset detail</p><h2>{selectedAsset.name}</h2></div><button className="icon-button" onClick={() => setSelectedAsset(null)}><X size={18}/></button></div><div className="drawer-asset-id">{selectedAsset.assetId}</div><dl className="drawer-details"><div><dt>Category</dt><dd>{selectedAsset.category}</dd></div><div><dt>Department</dt><dd>{selectedAsset.department}</dd></div><div><dt>Custodian</dt><dd>{selectedAsset.custodian}</dd></div><div><dt>Purchase date</dt><dd>{selectedAsset.purchaseDate}</dd></div><div><dt>Book value</dt><dd>{formatValue(selectedAsset.bookValue)}</dd></div></dl><div className="drawer-status"><span>Status</span><select value={selectedAsset.status} onChange={(event) => updateStatus(selectedAsset.assetId,event.target.value)}><option>Operational</option><option>Maintenance</option><option>Retired</option></select></div><button className="gold-action drawer-action" onClick={() => updateStatus(selectedAsset.assetId,'Maintenance')}>Log maintenance</button></motion.aside></>}
    </div>
  )
}

function ChartCard({ title, subtitle, children }) { return <section className="panel chart-card"><div className="panel-head"><div><h2>{title}</h2>{subtitle && <span>{subtitle}</span>}</div></div>{children}</section> }
function Loading({ label='Loading' }) { return <div className="loading-state"><div className="spinner"/><span>{label}</span></div> }
function StateError({ message }) { return <div className="empty-state"><strong>Something went wrong</strong><span>{message}</span></div> }

function useCollection(path) {
  const [items,setItems]=useState([]); const [loading,setLoading]=useState(true); const [error,setError]=useState('')
  useEffect(() => { setLoading(true); api.get(path).then(({data}) => setItems(Array.isArray(data)?data:(data.items||[]))).catch((e)=>setError(e.response?.data?.detail||'Could not load records')).finally(()=>setLoading(false)) }, [path])
  return { items, loading, error }
}

function DataTable({ columns, rows, onRow }) { return <div className="table-wrap"><table><thead><tr>{columns.map((c)=><th key={c.key}>{c.label}</th>)}</tr></thead><tbody>{rows.map((row,i)=><tr key={row.id||i} onClick={()=>onRow?.(row)}>{columns.map((c)=><td key={c.key}>{c.render?c.render(row):row[c.key] ?? '—'}</td>)}</tr>)}</tbody></table></div> }

function PageHeader({ title, subtitle, action }) { return <div className="page-header"><div><p className="eyebrow">University operations</p><h1>{title}</h1>{subtitle&&<p>{subtitle}</p>}</div>{action}</div> }

function Assets() {
  const [search,setSearch]=useState(''); const [category,setCategory]=useState(''); const navigate=useNavigate()
  const { items,loading,error }=useCollection(`/assets/?search=${encodeURIComponent(search)}${category?`&category_id=${category}`:''}`)
  const {items:categories}=useCollection('/categories/')
  return <><PageHeader title="Asset inventory" subtitle="Registered institutional assets" action={<button className="primary-button" onClick={()=>navigate('/assets/new')}>Register asset</button>}/>
    <section className="panel"><div className="filter-bar"><div className="search-box"><Search size={17}/><input placeholder="Search asset ID, name or serial" value={search} onChange={(e)=>setSearch(e.target.value)}/></div><select value={category} onChange={(e)=>setCategory(e.target.value)}><option value="">All categories</option>{categories.map(c=><option value={c.id} key={c.id}>{c.name}</option>)}</select></div>
    {loading?<Loading/>:error?<StateError message={error}/>:<DataTable onRow={(row)=>navigate(`/assets/${row.id}`)} columns={[{key:'asset_id',label:'Asset ID'},{key:'name',label:'Name'},{key:'category',label:'Category',render:r=>r.category?.name},{key:'current_department',label:'Department',render:r=>r.current_department?.name||'Unallocated'},{key:'purchase_value',label:'Purchase value',render:r=>money(r.purchase_value)},{key:'condition',label:'Condition'},{key:'status',label:'Status',render:r=><span className="status-chip">{r.status}</span>}]} rows={items}/>}</section></>
}

function AssetForm({ edit=false }) {
  const { id }=useParams(); const navigate=useNavigate(); const [categories,setCategories]=useState([]); const [departments,setDepartments]=useState([]); const [saving,setSaving]=useState(false); const [error,setError]=useState('')
  const [form,setForm]=useState({asset_id:'',name:'',category_id:'',description:'',purchase_value:'',purchase_date:'',condition:'Good',department_id:'',serial_number:'',manufacturer:'',model:'',location:''})
  useEffect(()=>{Promise.all([api.get('/categories/'),api.get('/departments/')]).then(([c,d])=>{setCategories(c.data);setDepartments(Array.isArray(d.data)?d.data:d.data.items||[])}).catch(()=>{}); if(edit&&id)api.get(`/assets/${id}`).then(({data})=>setForm({...data,category_id:data.category_id,department_id:data.current_department_id||'',purchase_value:String(data.purchase_value)})).catch(()=>setError('Asset not found'))},[edit,id])
  const submit=async(e)=>{e.preventDefault();setSaving(true);setError('');try{const payload={...form,category_id:Number(form.category_id),purchase_value:Number(form.purchase_value),department_id:form.department_id?Number(form.department_id):null}; if(edit){delete payload.asset_id;delete payload.department_id;await api.put(`/assets/${id}`,payload)}else await api.post('/assets/',payload);navigate('/assets')}catch(e){setError(e.response?.data?.detail||'Could not save asset')}finally{setSaving(false)}}
  const set=(k,v)=>setForm({...form,[k]:v})
  return <><PageHeader title={edit?'Edit asset':'Register asset'} subtitle="Maintain accurate asset information" action={<button className="secondary-button" onClick={()=>navigate(-1)}>Back</button>}/>
    <form className="panel form-grid" onSubmit={submit}><div className="form-section"><h2>Asset details</h2><div className="fields"><label>Asset ID<input disabled={edit} required value={form.asset_id} onChange={e=>set('asset_id',e.target.value)}/></label><label>Asset name<input required value={form.name} onChange={e=>set('name',e.target.value)}/></label><label>Category<select required value={form.category_id} onChange={e=>set('category_id',e.target.value)}><option value="">Select category</option>{categories.map(c=><option key={c.id} value={c.id}>{c.name}</option>)}</select></label><label>Department<select value={form.department_id} onChange={e=>set('department_id',e.target.value)}><option value="">Unallocated</option>{departments.map(d=><option key={d.id} value={d.id}>{d.name}</option>)}</select></label><label>Purchase value<input required type="number" min="0.01" step="0.01" value={form.purchase_value} onChange={e=>set('purchase_value',e.target.value)}/></label><label>Purchase date<input required type="date" value={form.purchase_date||''} onChange={e=>set('purchase_date',e.target.value)}/></label><label>Condition<select value={form.condition} onChange={e=>set('condition',e.target.value)}>{['Excellent','Good','Fair','Poor','Damaged'].map(v=><option key={v}>{v}</option>)}</select></label><label>Serial number<input value={form.serial_number||''} onChange={e=>set('serial_number',e.target.value)}/></label><label>Manufacturer<input value={form.manufacturer||''} onChange={e=>set('manufacturer',e.target.value)}/></label><label>Model<input value={form.model||''} onChange={e=>set('model',e.target.value)}/></label><label>Location<input value={form.location||''} onChange={e=>set('location',e.target.value)}/></label><label className="full-field">Description<textarea value={form.description||''} onChange={e=>set('description',e.target.value)}/></label></div></div>{error&&<div className="form-error full-field">{error}</div>}<div className="form-actions full-field"><button type="button" className="secondary-button" onClick={()=>navigate('/assets')}>Cancel</button><button className="primary-button" disabled={saving}>{saving?'Saving...':edit?'Save changes':'Register asset'}</button></div></form></>
}

function AssetDetail() {
  const {id}=useParams(); const [asset,setAsset]=useState(null); const navigate=useNavigate()
  useEffect(()=>api.get(`/assets/${id}`).then(({data})=>setAsset(data)).catch(()=>setAsset(null)),[id])
  if(!asset)return <Loading label="Loading asset"/>
  return <><PageHeader title={asset.name} subtitle={`${asset.asset_id} · ${asset.category?.name}`} action={<button className="primary-button" onClick={()=>navigate(`/assets/${id}/edit`)}>Edit asset</button>}/><div className="detail-grid"><section className="panel detail-main"><h2>Asset information</h2><dl>{[['Category',asset.category?.name],['Department',asset.current_department?.name||'Unallocated'],['Purchase value',money(asset.purchase_value)],['Purchase date',asset.purchase_date],['Condition',asset.condition],['Status',asset.status],['Serial number',asset.serial_number||'—'],['Manufacturer',asset.manufacturer||'—'],['Model',asset.model||'—'],['Location',asset.location||'—']].map(([k,v])=><div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}</dl></section><section className="panel"><h2>Depreciation</h2><div className="depreciation-values"><div><span>Annual expense</span><strong>{money(asset.depreciation?.annual_depreciation)}</strong></div><div><span>Accumulated</span><strong>{money(asset.depreciation?.accumulated_depreciation)}</strong></div><div><span>Book value</span><strong>{money(asset.depreciation?.book_value)}</strong></div></div></section></div></>
}

function Departments() {
  const { items, loading, error } = useCollection('/departments/')
  const navigate = useNavigate()
  return (
    <>
      <PageHeader
        title="Departments"
        subtitle="Manage organizational units"
        action={<button className="primary-button" onClick={() => navigate('/departments/new')}>Add department</button>}
      />
      <section className="panel">
        {loading ? <Loading /> : error ? <StateError message={error} /> : (
          <DataTable
            onRow={(row) => navigate(`/departments/${row.id}`)}
            columns={[
              { key: 'department_code', label: 'Department ID' },
              { key: 'name', label: 'Name' },
              { key: 'location', label: 'Location' },
              { key: 'asset_count', label: 'Assets' },
              { key: 'total_purchase_value', label: 'Purchase value', render: (row) => money(row.total_purchase_value) },
              { key: 'total_book_value', label: 'Book value', render: (row) => money(row.total_book_value) },
            ]}
            rows={items}
          />
        )}
      </section>
    </>
  )
}
function DepartmentForm(){const navigate=useNavigate();const [form,setForm]=useState({department_code:'',name:'',description:'',location:'',contact_email:'',contact_phone:''});const [error,setError]=useState('');const submit=async(e)=>{e.preventEvent?.();e.preventDefault();try{await api.post('/departments/',form);navigate('/departments')}catch(e){setError(e.response?.data?.detail||'Could not create department')}};return <><PageHeader title="Register department" action={<button className="secondary-button" onClick={()=>navigate(-1)}>Back</button>}/><form className="panel form-grid" onSubmit={submit}><div className="fields"><label>Department ID<input required value={form.department_code} onChange={e=>setForm({...form,department_code:e.target.value})}/></label><label>Name<input required value={form.name} onChange={e=>setForm({...form,name:e.target.value})}/></label><label>Location<input value={form.location} onChange={e=>setForm({...form,location:e.target.value})}/></label><label>Email<input type="email" value={form.contact_email} onChange={e=>setForm({...form,contact_email:e.target.value})}/></label><label>Phone<input value={form.contact_phone} onChange={e=>setForm({...form,contact_phone:e.target.value})}/></label><label className="full-field">Description<textarea value={form.description} onChange={e=>setForm({...form,description:e.target.value})}/></label></div>{error&&<div className="form-error full-field">{error}</div>}<div className="form-actions full-field"><button className="primary-button">Create department</button></div></form></>}
function DepartmentDetail(){const {id}=useParams();const [d,setD]=useState(null);useEffect(()=>api.get(`/departments/${id}`).then(({data})=>setD(data)),[id]);if(!d)return <Loading/>;return <><PageHeader title={d.name} subtitle={`${d.department_code} · ${d.location||'No location'}`}/><div className="detail-grid"><section className="panel"><h2>Department value</h2><div className="depreciation-values"><div><span>Assets</span><strong>{d.asset_count}</strong></div><div><span>Purchase value</span><strong>{money(d.total_purchase_value)}</strong></div><div><span>Book value</span><strong>{money(d.total_book_value)}</strong></div></div></section><section className="panel"><h2>Information</h2><dl><div><dt>Contact</dt><dd>{d.contact_email||d.contact_phone||'—'}</dd></div><div><dt>Description</dt><dd>{d.description||'—'}</dd></div></dl></section></div></>}

function GenericList({ title, path, columns, createAction }) { const {items,loading,error}=useCollection(path); return <><PageHeader title={title} action={createAction}/><section className="panel">{loading?<Loading/>:error?<StateError message={error}/>:items.length?<DataTable columns={columns} rows={items}/>:<div className="empty-state"><strong>No records found</strong><span>There are no records for this module yet.</span></div>}</section></> }

function Allocations() {
  const { items, loading, error } = useCollection('/allocations/')
  const [assets, setAssets] = useState([])
  const [depts, setDepts] = useState([])
  const [form, setForm] = useState({ asset_id: '', department_id: '', notes: '' })
  useEffect(() => {
    Promise.all([api.get('/assets/?page_size=200'), api.get('/departments/')]).then(([a, d]) => {
      setAssets(a.data.items || [])
      setDepts(Array.isArray(d.data) ? d.data : d.data.items || [])
    })
  }, [])
  const submit = async (event) => {
    event.preventDefault()
    await api.post('/allocations/', { ...form, asset_id: Number(form.asset_id), department_id: Number(form.department_id) })
    window.location.reload()
  }
  return (
    <>
      <PageHeader title="Asset allocations" />
      <section className="panel">
        <form className="allocation-form" onSubmit={submit}>
          <select required value={form.asset_id} onChange={(e) => setForm({ ...form, asset_id: e.target.value })}><option value="">Select asset</option>{assets.map((asset) => <option key={asset.id} value={asset.id}>{asset.asset_id} - {asset.name}</option>)}</select>
          <select required value={form.department_id} onChange={(e) => setForm({ ...form, department_id: e.target.value })}><option value="">Select department</option>{depts.map((dept) => <option key={dept.id} value={dept.id}>{dept.name}</option>)}</select>
          <input placeholder="Notes" value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} />
          <button className="primary-button">Allocate</button>
        </form>
        {loading ? <Loading /> : error ? <StateError message={error} /> : (
          <DataTable
            columns={[
              { key: 'asset_code', label: 'Asset' },
              { key: 'department', label: 'Department', render: (row) => row.department?.name },
              { key: 'allocation_date', label: 'Date' },
              { key: 'is_active', label: 'Status', render: (row) => <span className="status-chip">{row.is_active ? 'Active' : 'Released'}</span> },
            ]}
            rows={items}
          />
        )}
      </section>
    </>
  )
}

function Transfers() {
  const { items, loading, error } = useCollection('/transfers/')
  const [assets, setAssets] = useState([])
  const [depts, setDepts] = useState([])
  const [form, setForm] = useState({ asset_id: '', to_department_id: '', notes: '' })
  useEffect(() => {
    Promise.all([api.get('/assets/?page_size=200'), api.get('/departments/')]).then(([a, d]) => {
      setAssets(a.data.items || [])
      setDepts(Array.isArray(d.data) ? d.data : d.data.items || [])
    })
  }, [])
  const submit = async (event) => {
    event.preventDefault()
    await api.post('/transfers/', { ...form, asset_id: Number(form.asset_id), to_department_id: Number(form.to_department_id) })
    window.location.reload()
  }
  return (
    <>
      <PageHeader title="Asset transfers" />
      <section className="panel">
        <form className="allocation-form" onSubmit={submit}>
          <select required value={form.asset_id} onChange={(e) => setForm({ ...form, asset_id: e.target.value })}><option value="">Select asset</option>{assets.map((asset) => <option key={asset.id} value={asset.id}>{asset.asset_id} - {asset.name}</option>)}</select>
          <select required value={form.to_department_id} onChange={(e) => setForm({ ...form, to_department_id: e.target.value })}><option value="">New department</option>{depts.map((dept) => <option key={dept.id} value={dept.id}>{dept.name}</option>)}</select>
          <input placeholder="Transfer notes" value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} />
          <button className="primary-button">Transfer</button>
        </form>
        {loading ? <Loading /> : error ? <StateError message={error} /> : (
          <DataTable
            columns={[
              { key: 'asset_code', label: 'Asset' },
              { key: 'from_department', label: 'From', render: (row) => row.from_department?.name || 'Unallocated' },
              { key: 'to_department', label: 'To', render: (row) => row.to_department?.name },
              { key: 'transfer_date', label: 'Date' },
              { key: 'status', label: 'Status' },
            ]}
            rows={items}
          />
        )}
      </section>
    </>
  )
}

function Depreciation(){const [year,setYear]=useState(new Date().getFullYear());const [data,setData]=useState(null);useEffect(()=>api.get(`/depreciation/report?reporting_year=${year}`).then(({data})=>setData(data)).catch(()=>setData(null)),[year]);return <><PageHeader title="Depreciation report" subtitle="Annual straight-line depreciation"/><section className="panel"><div className="filter-bar"><label>Reporting year <input type="number" value={year} onChange={e=>setYear(Number(e.target.value)||new Date().getFullYear())}/></label><button className="secondary-button" onClick={()=>window.open(`/api/v1/reports/inventory/xlsx?reporting_year=${year}`)}>Export Excel</button></div>{!data?<Loading/>:<><div className="depreciation-values"><div><span>Purchase value</span><strong>{money(data.total_purchase_value)}</strong></div><div><span>Annual depreciation</span><strong>{money(data.total_annual_depreciation)}</strong></div><div><span>Accumulated</span><strong>{money(data.total_accumulated_depreciation)}</strong></div><div><span>Book value</span><strong>{money(data.total_book_value)}</strong></div></div><DataTable columns={[{key:'asset_id',label:'Asset'},{key:'asset_name',label:'Name'},{key:'category_name',label:'Category'},{key:'annual_rate_percent',label:'Rate',render:r=>`${r.annual_rate_percent}%`},{key:'purchase_value',label:'Purchase value',render:r=>money(r.purchase_value)},{key:'annual_depreciation',label:'Annual',render:r=>money(r.annual_depreciation)},{key:'accumulated_depreciation',label:'Accumulated',render:r=>money(r.accumulated_depreciation)},{key:'book_value',label:'Book value',render:r=>money(r.book_value)}]} rows={data.rows}/></>}</section></>}

function Maintenance(){return <GenericList title="Maintenance management" path="/maintenance/" columns={[{key:'asset_code',label:'Asset'},{key:'maintenance_type',label:'Type'},{key:'maintenance_date',label:'Date'},{key:'cost',label:'Cost',render:r=>money(r.cost)},{key:'status',label:'Status',render:r=><span className="status-chip">{r.status}</span>}]}/>} 
function Disposals(){return <GenericList title="Disposal management" path="/disposals/" columns={[{key:'asset_code',label:'Asset'},{key:'disposal_date',label:'Date'},{key:'disposal_method',label:'Method'},{key:'disposal_value',label:'Value',render:r=>money(r.disposal_value)},{key:'disposal_reason',label:'Reason'}]}/>}
function UsersPage(){return <GenericList title="User management" path="/users/" columns={[{key:'username',label:'Username'},{key:'full_name',label:'Name'},{key:'email',label:'Email'},{key:'role',label:'Role',render:r=>r.role?.name},{key:'is_active',label:'Status',render:r=><span className="status-chip">{r.is_active?'Active':'Deactivated'}</span>}]} />}
function Audit(){return <GenericList title="Audit logs" path="/audit/" columns={[{key:'created_at',label:'Date',render:r=>new Date(r.created_at).toLocaleString()},{key:'username',label:'User'},{key:'action',label:'Action'},{key:'entity_type',label:'Entity'},{key:'details',label:'Details'}]} />}
function Reports(){const types=['Complete inventory','Assets by department','Assets by category','Allocations','Transfers','Depreciation','Maintenance','Disposals','Valuation'];return <><PageHeader title="Reports and exports" subtitle="Generate professional operational reports"/><div className="report-grid">{types.map((name,i)=><section className="report-card" key={name}><div className="report-icon"><FileDown size={20}/></div><div><h2>{name}</h2><span>CSV · Excel · PDF</span></div><div className="report-actions"><button onClick={()=>window.open(`/api/v1/reports/inventory/csv`)}>CSV</button><button onClick={()=>window.open(`/api/v1/reports/inventory/xlsx`)}>Excel</button><button onClick={()=>window.open(`/api/v1/reports/inventory/pdf`)}>PDF</button></div></section>)}</div></>}

function Profile(){const [profile,setProfile]=useState(null);useEffect(()=>api.get('/auth/me').then(({data})=>setProfile(data)).catch(()=>{}),[]);if(!profile)return <Loading/>;return <><PageHeader title="My profile"/><section className="panel profile-panel"><div className="avatar large">{profile.full_name?.[0]}</div><dl><div><dt>Name</dt><dd>{profile.full_name}</dd></div><div><dt>Email</dt><dd>{profile.email}</dd></div><div><dt>Username</dt><dd>{profile.username}</dd></div><div><dt>Role</dt><dd>{profile.role?.name}</dd></div></dl></section></>}
function SettingsPage(){const [settings,setSettings]=useState([]);useEffect(()=>api.get('/settings/').then(({data})=>setSettings(data)).catch(()=>{}),[]);return <><PageHeader title="System settings"/><section className="panel"><DataTable columns={[{key:'setting_key',label:'Setting'},{key:'setting_value',label:'Value'},{key:'description',label:'Description'},{key:'updated_at',label:'Updated',render:r=>r.updated_at?new Date(r.updated_at).toLocaleString():''}]} rows={settings}/></section></>}

export default function App() {
  const [user,setUser]=useState(()=>{try{return JSON.parse(localStorage.getItem('uams_user'))}catch{return null}})
  const navigate=useNavigate(); const isLogged=Boolean(localStorage.getItem('uams_token')&&user)
  const logout=async()=>{try{await api.post('/auth/logout')}catch{} localStorage.removeItem('uams_token');localStorage.removeItem('uams_user');setUser(null);navigate('/login')}
  if(!isLogged)return <Routes><Route path="*" element={<Login onLogin={(u)=>{localStorage.setItem('uams_token','demo-session-token');localStorage.setItem('uams_user',JSON.stringify(u));setUser(u);navigate('/dashboard')}}/>}/></Routes>
  return <Shell user={user} onLogout={logout}><AnimatePresence mode="wait"><Routes>
    <Route path="/dashboard" element={<Dashboard/>}/><Route path="/assets" element={<Assets/>}/><Route path="/assets/new" element={<AssetForm/>}/><Route path="/assets/:id" element={<AssetDetail/>}/><Route path="/assets/:id/edit" element={<AssetForm edit/>}/>
    <Route path="/departments" element={<Departments/>}/><Route path="/departments/new" element={<DepartmentForm/>}/><Route path="/departments/:id" element={<DepartmentDetail/>}/><Route path="/allocations" element={<Allocations/>}/><Route path="/transfers" element={<Transfers/>}/>
    <Route path="/depreciation" element={<Depreciation/>}/><Route path="/maintenance" element={<Maintenance/>}/><Route path="/disposals" element={<Disposals/>}/><Route path="/users" element={<UsersPage/>}/><Route path="/audit" element={<Audit/>}/><Route path="/reports" element={<Reports/>}/>
    <Route path="/profile" element={<Profile/>}/><Route path="/settings" element={<SettingsPage/>}/><Route path="*" element={<Navigate to="/dashboard" replace/>}/>
  </Routes></AnimatePresence></Shell>
}
