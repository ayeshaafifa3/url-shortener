import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

function formatDay(value) {
  return new Date(`${value}T00:00:00`).toLocaleDateString(undefined, {
    month: 'short',
    day: 'numeric',
  })
}

function AnalyticsCharts({ analytics, error, isLoading }) {
  return (
    <section className="analytics-section" id="analytics">
      <div className="analytics-heading">
        <div className="list-title">
          <h2>Analytics overview</h2>
          <p>Redirect activity over the last {analytics?.days ?? 7} days.</p>
        </div>
        <span className="analytics-period">LAST {analytics?.days ?? 7} DAYS</span>
      </div>

      {error ? (
        <div className="load-error" role="alert">
          {error}
        </div>
      ) : isLoading || !analytics ? (
        <div className="analytics-loading" role="status">
          Loading analytics...
        </div>
      ) : (
        <div className="analytics-grid">
          <article className="chart-card">
            <div className="chart-heading">
              <div>
                <h3>Clicks over time</h3>
                <p>Daily redirects across all your links</p>
              </div>
              <span className="chart-total">
                {analytics.total_clicks.toLocaleString()} total
              </span>
            </div>
            {analytics.daily_clicks.length === 0 ? (
              <div className="chart-empty">No click data yet.</div>
            ) : (
              <div className="chart-area">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart
                    data={analytics.daily_clicks}
                    margin={{ top: 8, right: 8, left: -22, bottom: 0 }}
                  >
                    <defs>
                      <linearGradient id="clickFill" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="0%" stopColor="#6176f4" stopOpacity={0.2} />
                        <stop offset="95%" stopColor="#6176f4" stopOpacity={0.01} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid
                      vertical={false}
                      stroke="#eef0f5"
                      strokeDasharray="3 4"
                    />
                    <XAxis
                      dataKey="date"
                      tickFormatter={formatDay}
                      tickLine={false}
                      axisLine={false}
                      tick={{ fill: '#9298aa', fontSize: 10 }}
                      dy={8}
                    />
                    <YAxis
                      allowDecimals={false}
                      tickLine={false}
                      axisLine={false}
                      tick={{ fill: '#9298aa', fontSize: 10 }}
                    />
                    <Tooltip
                      labelFormatter={(label) => formatDay(label)}
                      formatter={(value) => [value, 'Clicks']}
                      contentStyle={{
                        border: '1px solid #e5e8f0',
                        borderRadius: 8,
                        fontSize: 11,
                        boxShadow: '0 6px 18px #27304b12',
                      }}
                    />
                    <Area
                      type="monotone"
                      dataKey="clicks"
                      stroke="#6176f4"
                      strokeWidth={2.5}
                      fill="url(#clickFill)"
                      activeDot={{ r: 5, fill: '#5368e9', stroke: '#fff', strokeWidth: 2 }}
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            )}
          </article>

          <article className="chart-card">
            <div className="chart-heading">
              <div>
                <h3>Most visited links</h3>
                <p>Your top links by all-time clicks</p>
              </div>
              <span className="chart-badge">TOP 5</span>
            </div>
            {analytics.most_visited.length === 0 ? (
              <div className="chart-empty">Create a link to see it here.</div>
            ) : (
              <div className="chart-area">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={analytics.most_visited}
                    margin={{ top: 8, right: 8, left: -22, bottom: 0 }}
                  >
                    <CartesianGrid
                      vertical={false}
                      stroke="#eef0f5"
                      strokeDasharray="3 4"
                    />
                    <XAxis
                      dataKey="short_code"
                      tickLine={false}
                      axisLine={false}
                      tick={{ fill: '#9298aa', fontSize: 10 }}
                      dy={8}
                    />
                    <YAxis
                      allowDecimals={false}
                      tickLine={false}
                      axisLine={false}
                      tick={{ fill: '#9298aa', fontSize: 10 }}
                    />
                    <Tooltip
                      formatter={(value) => [value, 'Clicks']}
                      labelFormatter={(code) => `/${code}`}
                      contentStyle={{
                        border: '1px solid #e5e8f0',
                        borderRadius: 8,
                        fontSize: 11,
                        boxShadow: '0 6px 18px #27304b12',
                      }}
                    />
                    <Bar
                      dataKey="click_count"
                      name="Clicks"
                      fill="#6176f4"
                      radius={[5, 5, 0, 0]}
                      maxBarSize={36}
                    />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </article>
        </div>
      )}
    </section>
  )
}

export default AnalyticsCharts
