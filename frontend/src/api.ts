const BASE = (import.meta as any).env?.VITE_API_URL || '';
export const API_BASE = BASE;
export async function api(path:string, options:any={}){
  const token = localStorage.getItem('tg_token');
  const res = await fetch(BASE+path, {headers:{'Content-Type':'application/json', ...(token?{Authorization:`Bearer ${token}`}:{})}, ...options});
  if(!res.ok) throw new Error(`API ${res.status}: ${await res.text()}`);
  const ct=res.headers.get('content-type')||'';
  return ct.includes('application/pdf') ? res.blob() : res.json();
}
export const post=(p:string,b:any)=>api(p,{method:'POST',body:JSON.stringify(b)});
export const inr=(n:number)=>'₹'+Math.round(n).toLocaleString('en-IN');

export interface MyLocation {
  city: string; state?: string; country?: string; label: string;
  lat: number; lng: number; nearest_origin?: string; distance_to_nearest_km?: number; source?: string;
}

export function getSavedLocation(): MyLocation | null {
  try { const raw = localStorage.getItem('tg_my_location'); return raw ? JSON.parse(raw) : null; }
  catch { return null; }
}

export async function detectMyLocation(): Promise<MyLocation> {
  if (!navigator.geolocation) throw new Error('Geolocation is not supported by your browser.');
  const pos = await new Promise<GeolocationPosition>((res, rej) =>
    navigator.geolocation.getCurrentPosition(res, rej, { enableHighAccuracy: false, timeout: 10000 })
  );
  const { latitude: lat, longitude: lng } = pos.coords;
  const resolved: MyLocation = await api(`/api/location/resolve?lat=${lat}&lng=${lng}`);
  localStorage.setItem('tg_my_location', JSON.stringify(resolved));
  return resolved;
}
