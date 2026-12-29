import {
  Area,
  AreaChart,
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

function UrlClickChart({ data }) {
  return (
    <ResponsiveContainer width="100%" height="100%">
      <AreaChart data={data} margin={{ top: 8, right: 8, left: -22, bottom: 0 }}>
        <defs>
          <linearGradient id="urlClickFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#6176f4" stopOpacity={0.2} />
            <stop offset="95%" stopColor="#6176f4" stopOpacity={0.01} />
          </linearGradient>
        </defs>
        <CartesianGrid vertical={false} stroke="#eef0f5" strokeDasharray="3 4" />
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
          labelFormatter={formatDay}
          formatter={(value) => [value, 'Clicks']}
          contentStyle={{
            border: '1px solid #e5e8f0',
            borderRadius: 8,
            fontSize: 11,
          }}
        />
        <Area
          type="monotone"
          dataKey="clicks"
          stroke="#6176f4"
          strokeWidth={2.5}
          fill="url(#urlClickFill)"
          activeDot={{ r: 5, fill: '#5368e9', stroke: '#fff', strokeWidth: 2 }}
        />
      </AreaChart>
    </ResponsiveContainer>
  )
}

export default UrlClickChart
