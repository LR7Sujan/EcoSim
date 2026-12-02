import { useEffect } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { ArrowUpRight, BookOpen, MapPin } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Workflow } from './Workflow'
import './methodology.css'

const sections = [
  ['project', 'Project overview'],
  ['datasets', 'Study region and data'],
  ['model', 'Simulation model'],
  ['architecture', 'System architecture'],
  ['limits', 'Assumptions and limits'],
] as const

const indicators = [
  {
    name: 'Average annual temperature proxy', unit: '°C', baseline: '24.65 °C',
    coverage: 'Mysuru station · 1981–2010',
    details: 'EcoSim averages the IMD annual mean daily minimum (19.1 °C) and maximum (30.2 °C). This gives a temperature proxy, which the app labels as derived.',
  },
  {
    name: 'Mean annual rainfall', unit: 'mm', baseline: '798.6 mm',
    coverage: 'Mysuru station · 1981–2010',
    details: 'The long-term average of annual rainfall totals in the IMD station table.',
  },
  {
    name: 'Forest cover', unit: '% of area', baseline: '16.86%',
    coverage: 'Mysuru district · 2021 assessment',
    details: 'The share of the district area reported as forest cover. EcoSim also includes the 2017 and 2019 assessments for historical comparison.',
  },
] as const

const sources = [
  { label: 'India Meteorological Department · Mysuru climatological table', note: '1981–2010 station normals. See the Annual row in the climatological table.', href: 'https://city.imd.gov.in/citywx/extreme/SEP/mysuru2.htm' },
  { label: 'Forest Survey of India · India State of Forest Report', note: 'Karnataka district tables for Mysuru, listed as Mysore in some editions.', links: [
    { label: '2017 Karnataka assessment', href: 'https://fsi.nic.in/isfr2017/karnataka-isfr-2017.pdf' },
    { label: '2019 Karnataka assessment', href: 'https://fsi.nic.in/isfr19/vol2/isfr-2019-vol-ii-karnataka.pdf#page=4' },
    { label: '2021 Karnataka assessment', href: 'https://fsi.nic.in/uploads/documents/application-attach_168.pdf' },
  ] },
] as const

const calculations = [
  { name: 'Temperature', rule: 'Baseline + temperature change (°C)', example: '24.65 °C + 1.5 °C = 26.15 °C', change: '+1.5 °C' },
  { name: 'Rainfall', rule: 'Baseline × (1 + rainfall change ÷ 100)', example: '798.6 mm × (1 − 10 ÷ 100) = 718.74 mm', change: '−79.86 mm (−10% relative)' },
  { name: 'Forest cover', rule: 'Baseline × (1 + forest cover change ÷ 100)', example: '16.86% × (1 − 5 ÷ 100) = 16.017%', change: '−0.843 percentage points (−5% relative)' },
] as const

const layers = [
  { name: 'Browser interface', stack: 'React, TypeScript and Vite', detail: 'The workspace collects inputs, shows a live preview, and presents results through Recharts. Tailwind CSS, reusable controls and Framer Motion support the interface.' },
  { name: 'Backend API', stack: 'Python, FastAPI and Pydantic', detail: 'The API validates requests and supplies the official result shown by EcoSim. Python Decimal is used for the calculations. Directional rules turn the computed changes into educational insights.' },
  { name: 'Data and saved runs', stack: 'CSV, JSON, pandas and SQLite', detail: 'CSV contains the bundled baseline records. JSON holds the region catalog and local imports. pandas supports CSV handling, and SQLite preserves saved results with their original source records.' },
  { name: 'Reports and exports', stack: 'ReportLab and Python', detail: 'The backend builds PDF reports and CSV/JSON downloads from the saved simulation and baseline snapshot.' },
] as const

export function Methodology() {
  const { hash } = useLocation()
  useEffect(() => {
    if (!hash) return
    const frame = requestAnimationFrame(() => document.getElementById(hash.slice(1))?.scrollIntoView())
    return () => cancelAnimationFrame(frame)
  }, [hash])

  return (
    <article className="method-page">
      <header className="method-hero">
        <p className="method-kicker"><BookOpen size={17} aria-hidden="true" /> EcoSim project guide</p>
        <h1>About and Methodology</h1>
        <p>How EcoSim turns environmental records and user assumptions into a scenario you can trace, compare and explain.</p>
        <p className="method-model-note">EcoSim models user-defined hypothetical changes for learning. It is not a scientifically validated climate forecasting system.</p>
      </header>

      <nav className="ws-card method-contents" aria-label="On this page">
        <span>On this page</span>
        {sections.map(([id, label]) => <a key={id} href={`#${id}`}>{label}</a>)}
      </nav>

      <section className="ws-card method-section" id="project" tabIndex={-1} aria-labelledby="project-title">
        <h2 id="project-title">Project overview</h2>
        <p>EcoSim is an educational web application for exploring what-if questions about the environment. It starts with a regional baseline and shows how the values change when a user applies specific assumptions.</p>
        <div className="method-pair">
          <div>
            <h3>Problem statement</h3>
            <p>When a scenario shows only a final number, it can be difficult to tell which part came from source data and which part came from an assumption. EcoSim keeps both visible so users can check the calculation.</p>
          </div>
          <div>
            <h3>Environmental relevance</h3>
            <p>Temperature, rainfall and forest cover give students a way to discuss questions about heat, water availability and habitat. The comparisons make it easier to ask what local information would be needed before drawing conclusions.</p>
          </div>
        </div>
        <h3>Project objectives</h3>
        <ul>
          <li>Record where each baseline value came from and what period it covers.</li>
          <li>Let users apply transparent assumptions and compare scenarios against the same baseline.</li>
          <li>Explain results in plain language and preserve saved runs for review and export.</li>
        </ul>
        <Workflow />
      </section>

      <section className="ws-card method-section" id="datasets" tabIndex={-1} aria-labelledby="datasets-title">
        <h2 id="datasets-title">Study region and datasets</h2>
        <p className="method-location"><MapPin size={18} aria-hidden="true" /> Mysuru, Karnataka, India</p>
        <p>Mysuru provides the original complete worked example. The nationwide simulator can also run partial scenarios using available location-level indicators. The Environmental Data page also links to the nationwide geographic catalog. The climate records describe a station, while forest cover describes the district. Their observation periods differ, and the app keeps each record’s coverage and period attached to the result.</p>
        <div className="method-indicators">
          {indicators.map(item => (
            <div key={item.name}>
              <h3>{item.name}</h3>
              <p className="method-value">{item.baseline}</p>
              <p className="method-meta">{item.coverage} · {item.unit}</p>
              <p>{item.details}</p>
            </div>
          ))}
        </div>
        <h3>Original dataset sources</h3>
        <ul className="method-sources" role="list">
          {sources.map(source => (
            <li key={source.label}>
              {'href' in source ? (
                <a href={source.href}>{source.label} <ArrowUpRight size={14} aria-hidden="true" /></a>
              ) : <strong>{source.label}</strong>}
              <p>{source.note}</p>
              {'links' in source && <div className="method-source-links">
                {source.links.map(link => <a key={link.href} href={link.href}>{link.label} <ArrowUpRight size={14} aria-hidden="true" /></a>)}
              </div>}
            </li>
          ))}
        </ul>
        <Button asChild variant="outline"><Link to="/app/data">Open Environmental Data <ArrowUpRight size={16} aria-hidden="true" /></Link></Button>
      </section>

      <section className="ws-card method-section" id="model" tabIndex={-1} aria-labelledby="model-title">
        <h2 id="model-title">Simulation methodology</h2>
        <p>Select an exact observation period or use the recommended period per indicator. The regional engine prefers documented, compatible records. When data are missing, it calculates only the available indicators. Each run keeps the records, geography and periods used.</p>
        <p>Temperature takes an additive change in degrees Celsius. Rainfall and forest cover take percentage changes relative to their starting values. The engine rejects negative rainfall and forest cover outside 0% to 100%.</p>
        <h3>Formulas and worked example</h3>
        <p>A city may offer a documented district or climate-grid substitute. Using it requires acknowledgment and the resulting records retain their original footprint. Area weighting is available only for a reviewed complete, non-overlapping partition with matching periods and source series.</p>
        <p>This example uses the bundled Mysuru baselines and the illustrative Moderate case. A target year such as 2050 labels the scenario and does not enter the formulas.</p>
        <div className="method-calculations">
          {calculations.map(item => (
            <div key={item.name}>
              <h4>{item.name}</h4>
              <p>{item.rule}</p>
              <p className="method-equation">{item.example}</p>
              <p className="method-meta">Change from baseline · {item.change}</p>
            </div>
          ))}
        </div>
        <p>Absolute change subtracts the baseline from the scenario value. Relative change divides that difference by the baseline and multiplies by 100. For forest cover, the absolute difference is in percentage points. Relative change is unavailable when the baseline is zero.</p>
        <Button asChild><Link to="/app/simulator">Try the Scenario Simulator <ArrowUpRight size={16} aria-hidden="true" /></Link></Button>
      </section>

      <section className="ws-card method-section" id="architecture" tabIndex={-1} aria-labelledby="architecture-title">
        <h2 id="architecture-title">System architecture and technology stack</h2>
        <p>The browser calls the FastAPI backend for data, calculation and storage. Charts use the returned values. Downloads use the original values and baseline recorded in the saved run.</p>
        <p>The versioned geography database links official place IDs. A separate observation database stores values and their spatial and temporal scope. When a reviewed complete, non-overlapping area partition is available, the engine can weight matching indicator series by the area of each member. The bundled national forest baseline is a published assessment.</p>
        <dl className="method-stack">
          {layers.map(layer => <div key={layer.name}><dt>{layer.name}</dt><dd><strong>{layer.stack}</strong><p>{layer.detail}</p></dd></div>)}
        </dl>
      </section>

      <section className="ws-card method-section" id="limits" tabIndex={-1} aria-labelledby="limits-title">
        <h2 id="limits-title">Model assumptions, limitations and future scope</h2>
        <div className="method-pair">
          <div>
            <h3>Assumptions</h3>
            <ul>
              <li>Each indicator changes independently from its selected baseline.</li>
              <li>User inputs and presets describe hypothetical changes. They have no assigned probability.</li>
              <li>Scenario comparisons use a shared baseline. Saved runs keep their original records and results.</li>
            </ul>
          </div>
          <div>
            <h3>Limitations</h3>
            <ul>
              <li>The formulas do not model interactions, time trends or uncertainty.</li>
              <li>The temperature proxy and station normals do not describe conditions in every part of the district.</li>
              <li>A percentage calculated from a Celsius reading is arithmetic and has no physical ratio interpretation.</li>
              <li>Rule-based insights suggest topics and actions to explore. They do not predict impacts or guarantee outcomes.</li>
            </ul>
          </div>
        </div>
        <h3>Future scope</h3>
        <p>Add more regions with well-documented observations, include finer time and geographic detail where supported, and evaluate more advanced models against independent observations before using them for forecasting.</p>
      </section>
    </article>
  )
}
