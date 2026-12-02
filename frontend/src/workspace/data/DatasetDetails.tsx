import { ExternalLink } from 'lucide-react'
import { ChartContainer, EmptyState, MetricCard } from '@/components/ui/feedback'
import type { Baseline, Indicator, Quality } from './api'
import { indicatorInfo } from './indicators'
import { HistoricalChart } from './HistoricalChart'

import { periodLabel, qualityLabels } from './observations'

function QualityBadge({ quality }: { quality: Quality }) {
  return <span className={`data-quality data-quality-${quality}`}>{qualityLabels[quality]}</span>
}

export function DatasetDetails({ data }: { data: Baseline }) {
  return (
    <div className="data-details">
      <div className="ws-metrics">
        {(Object.keys(indicatorInfo) as Indicator[]).map(indicator => {
          const { label, icon } = indicatorInfo[indicator]
          const record = data.baseline[indicator]
          return (
            <MetricCard key={indicator} title={indicator === 'temperature' && record?.data_quality === 'derived' ? `${label} proxy` : label} icon={icon}
              value={record ? `${record.value} ${record.unit}` : 'Unavailable'}
              description={record ? [record.scope, periodLabel(record.observation_period), qualityLabels[record.data_quality]].filter(Boolean).join(' · ') : 'No baseline record for this region.'} />
          )
        })}
      </div>

      <section className="ws-card" aria-labelledby="dataset-title">
        <h2 id="dataset-title">Dataset records</h2>
        <p className="ws-muted">Observation periods, coverage and source details for {data.region.name}.</p>
        {data.records.length === 0 ? (
          <EmptyState title="No dataset records" description="This region has no observations. Import a CSV to add records." />
        ) : (
          <div className="data-table-wrap" tabIndex={0} role="region" aria-label="Scrollable dataset records">
            <table className="data-table" aria-labelledby="dataset-title">
              <thead><tr>
                <th scope="col">Indicator</th><th scope="col">Value</th><th scope="col">Period</th>
                <th scope="col">Quality</th><th scope="col">Source and coverage</th>
              </tr></thead>
              <tbody>
                {data.records.map(record => (
                  <tr key={`${record.indicator}-${record.observation_period}`}>
                    <th scope="row">{indicatorInfo[record.indicator].label}</th>
                    <td className="data-number">{record.value} {record.unit}</td>
                    <td className="data-period">{periodLabel(record.observation_period)}</td>
                    <td><QualityBadge quality={record.data_quality} /></td>
                    <td>
                      {record.source_url && (record.data_quality === 'verified' || record.data_quality === 'derived') ? (
                        <a className="data-source" href={record.source_url} target="_blank" rel="noreferrer">
                          {record.source} <ExternalLink size={13} aria-hidden="true" />
                        </a>
                      ) : <span>{record.source}</span>}
                      {record.scope && <p className="data-scope">{record.scope}</p>}
                      {record.notes && <p className="ws-muted">{record.notes}</p>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <ChartContainer title="Historical assessments" description="Only verified results from comparable observations of the same indicator and coverage are charted.">
        <HistoricalChart data={data} />
      </ChartContainer>
    </div>
  )
}
