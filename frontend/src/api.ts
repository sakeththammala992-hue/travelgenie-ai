const BASE = (import.meta as any).env?.VITE_API_URL || '';
export const API_BASE = BASE;
export async function api(path:string, options:any={}){
  const token = localStorage.getItem('tg_token');
  const res = await fetch(BASE+path, {headers:{'Content-Type':'application/json', ...(token?{Authorization:`Bearer ${token}`}:{})}, ...options});
  if(!res.ok){
    const txt = await res.text();
    throw new Error(`API ${res.status}: ${txt || 'Backend unreachable (make sure uvicorn is running on port 8000)'}`);
  }
  const ct=res.headers.get('content-type')||'';
  return ct.includes('application/pdf') ? res.blob() : res.json();
}
export const post=(p:string,b:any)=>api(p,{method:'POST',body:JSON.stringify(b)});
export const inr=(n:number)=>'₹'+Math.round(n).toLocaleString('en-IN');
