import {PieChart as PC,Pie,Cell,Tooltip,ResponsiveContainer} from 'recharts'
export const CHART_COLORS=['#0284c7','#059669','#f59e0b','#8b5cf6','#f43f5e','#64748b']
export function PieChart({data=[]}:{data?:any[]}){
  if(!data.length) return <p className="text-sm text-slate-400">Category chart appears after planning.</p>
  return <ResponsiveContainer width="100%" height={220}><PC><Pie data={data} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={80} label>{data.map((_:any,i:number)=><Cell key={i} fill={CHART_COLORS[i%CHART_COLORS.length]}/>)}</Pie><Tooltip/></PC></ResponsiveContainer>
}
