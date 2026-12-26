export const cities = {
  Peshawar: {name:"Peshawar",country:"Pakistan",latitude:34.015,longitude:71.58},
  Islamabad: {name:"Islamabad",country:"Pakistan",latitude:33.684,longitude:73.047},
  Rome: {name:"Rome",country:"Italy",latitude:41.9028,longitude:12.4964},
  Berlin: {name:"Berlin",country:"Germany",latitude:52.52,longitude:13.405}
};
export function formatTemperature(n, unit="C") {
  return Number.isFinite(n) ? Math.round(unit==="F"? n*9/5+32:n)+"°"+unit : "—";
}
export function condition(code) {
  if(code===0)return ["Clear sky","☀️"];
  if(code===1||code===2)return ["Partly cloudy","🌤️"];
  if(code===3)return ["Overcast","☁️"];
  if(code===45||code===48)return ["Fog","🌫️"];
  if([51,53,55,56,57].includes(code))return ["Drizzle","🌦️"];
  if([61,63,65,66,67,80,81,82].includes(code))return ["Rain","🌧️"];
  if([71,73,75,77,85,86].includes(code))return ["Snow","🌨️"];
  if([95,96,99].includes(code))return ["Thunderstorm","⛈️"];
  return ["Unknown","—"];
}
export function demoWeather(city) {
  const base = {Peshawar:24,Islamabad:22,Rome:16,Berlin:10}[city.name]??20;
  const ts = Array.from({length:168},(_,i)=>new Date(Date.UTC(2025,5,15, i)).toISOString().slice(0,16));
  const temp = ts.map((_,i)=>Math.round((base+5*Math.sin((i-8)*Math.PI/12)+2*Math.sin(i/40))*10)/10);
  const prob = ts.map((_,i)=>Math.round(15+10*Math.sin(i/6)**2));
  return {timezone:"Illustrative local time",current:{time:ts[10],temperature_2m:temp[10],apparent_temperature:temp[10]+1,relative_humidity_2m:48,wind_speed_10m:12,weather_code:2},hourly:{time:ts,temperature_2m:temp,precipitation_probability:prob},daily:{time:Array.from({length:7},(_,i)=>ts[i*24].slice(0,10)),temperature_2m_max:Array.from({length:7},(_,i)=>Math.max(...temp.slice(i*24,(i+1)*24))),temperature_2m_min:Array.from({length:7},(_,i)=>Math.min(...temp.slice(i*24,(i+1)*24))),weather_code:[2,0,3,2,61,2,0],precipitation_probability_max:[25,15,20,30,65,20,10]}};
}
export function hourlyRows(data) {
  const h=data.hourly;
  const current=String(data.current.time).slice(0,13);
  const start=h.time.findIndex(t=>String(t).slice(0,13)>=current);
  return start<0?[]:h.time.slice(start,start+24).map((time,i)=>({time,temperature:h.temperature_2m[start+i],rain:h.precipitation_probability[start+i]}));
}
export function csv(rows) {
  return ["time_local,temperature_c,precipitation_probability_pct",...rows.map(r=>[r.time,r.temperature??"",r.rain??""].join(","))].join("\n")+"\n";
}
export function forecastUrl(city) {
  const q = new URLSearchParams({latitude:String(city.latitude),longitude:String(city.longitude),current:"temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m",hourly:"temperature_2m,precipitation_probability",daily:"weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",timezone:"auto",forecast_days:"7"});
  return "https://api.open-meteo.com/v1/forecast?"+q;
}
export async function fetchJson(url, signal) {
  const res=await fetch(url,{signal});
  if(!res.ok) throw new Error("HTTP "+res.status);
  return res.json();
}
export function validateForecast(data) {
  if (!data?.current?.time || !Array.isArray(data?.hourly?.time) || !Array.isArray(data?.daily?.time)) throw new Error("Invalid forecast response");
  for (const [group,fields] of [["hourly",["temperature_2m","precipitation_probability"]],["daily",["weather_code","temperature_2m_max","temperature_2m_min","precipitation_probability_max"]]]) {
    if(!data[group].time.length || fields.some(f=>!Array.isArray(data[group][f])||data[group][f].length!==data[group].time.length)) throw new Error("Incomplete forecast response");
  }
  return data;
}
export function rowsForDay(data, date="next") {
  if(date==="next")return hourlyRows(data);
  const h=data.hourly;
  return h.time.flatMap((time,i)=>time.slice(0,10)===date?[{time,temperature:h.temperature_2m[i],rain:h.precipitation_probability[i]}]:[]);
}
export function sceneForCode(code) {
  if([71,73,75,77,85,86].includes(code))return "snow";
  if([51,53,55,56,57,61,63,65,66,67,80,81,82,95,96,99].includes(code))return "rain";
  if([3,45,48].includes(code))return "cloudy";
  return "clear";
}
export function validSavedLocation(city) {
  return !!(city&&typeof city.name==="string"&&typeof city.country==="string"&&Number.isFinite(city.latitude)&&Number.isFinite(city.longitude)&&Math.abs(city.latitude)<=90&&Math.abs(city.longitude)<=180);
}
export function cityKey(city) {
  return [city.latitude.toFixed(3),city.longitude.toFixed(3)].join(",");
}
