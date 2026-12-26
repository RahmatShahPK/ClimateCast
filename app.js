import {cities,formatTemperature,condition,demoWeather,hourlyRows,csv,forecastUrl,fetchJson,validateForecast,rowsForDay,sceneForCode,validSavedLocation,cityKey} from "./weather.js";
const $=id=>document.getElementById(id);
let city=cities.Peshawar, weather=demoWeather(city), unit="C", isLive=false, request, searchRequest, report, view="forecast";
let selectedDay="next", chartVariable="temperature", currentRows=[], horizon="1", algorithm="selected";
let saved=[];
try{const stored=JSON.parse(localStorage.getItem("climatecast-saved")||"[]");if(Array.isArray(stored))saved=stored.filter(validSavedLocation).slice(0,8);}catch{}
const modelNames={persistence:"Persistence",seasonal:"Daily seasonal",ridge:"Ridge regression",boosting:"Gradient boosting"};
function storeFavorites(){try{localStorage.setItem("climatecast-saved",JSON.stringify(saved));}catch{}}
function renderFavorites(){
  const isSaved=saved.some(p=>cityKey(p)===cityKey(city));$("favorite").textContent=isSaved?"★ Saved location":"☆ Save location";$("favorite").setAttribute("aria-pressed",String(isSaved));
  $("saved-places").hidden=saved.length===0;$("saved-list").replaceChildren();
  for(const place of saved){const button=document.createElement("button");button.type="button";button.textContent=place.name+", "+place.country;button.onclick=()=>live(place);$("saved-list").append(button);}
}
$("favorite").onclick=()=>{const i=saved.findIndex(p=>cityKey(p)===cityKey(city));if(i>=0)saved.splice(i,1);else if(saved.length<8)saved.push({name:city.name,country:city.country,latitude:city.latitude,longitude:city.longitude});else{set("status","Up to eight locations can be saved. Remove one first.");return;}storeFavorites();renderFavorites();};
const temp=n=>formatTemperature(n,unit), numeric=(v,suffix)=>Number.isFinite(v)?Math.round(v)+suffix:"—";
const set=(id,value)=>$(id).textContent=value;
function cell(row, value){const td=document.createElement("td");td.textContent=value;row.append(td);}
function draw(canvas, labels, lines, options={}){
  const rect=canvas.getBoundingClientRect();if(rect.width===0)return;
  const dpr=window.devicePixelRatio||1,w=rect.width,h=rect.height;
  canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr);
  const ctx=canvas.getContext("2d");ctx.scale(dpr,dpr);ctx.clearRect(0,0,w,h);
  const bounds={l:48,r:24,t:19,b:32};
  const vals=[...lines.flatMap(l=>l.values),...(options.band?.lower||[]),...(options.band?.upper||[])].filter(Number.isFinite);
  if(!vals.length){ctx.fillStyle="#a0b3cb";ctx.fillText("No data available",20,30);return;}
  const rawMin=Math.min(...vals),rawMax=Math.max(...vals);
  const mn=options.percent?0:Math.floor(rawMin/5)*5,mx=options.percent?100:Math.max(mn+5,Math.ceil(rawMax/5)*5);
  const x=i=>bounds.l+(w-bounds.l-bounds.r)*i/Math.max(labels.length-1,1);
  const y=v=>bounds.t+(h-bounds.t-bounds.b)*(mx-v)/(mx-mn);
  ctx.font="11px system-ui"; ctx.textAlign="right";ctx.fillStyle="#a0b3cb";
  for(let i=0;i<=4;i++){const v=mn+(mx-mn)*i/4,py=y(v);ctx.strokeStyle="#304358";ctx.lineWidth=1;ctx.setLineDash([3,4]);ctx.beginPath();ctx.moveTo(bounds.l,py);ctx.lineTo(w-bounds.r,py);ctx.stroke();ctx.setLineDash([]);ctx.fillText((options.percent?v.toFixed(0):v.toFixed(1))+(options.percent?"%":"°"),bounds.l-8,py+4);}
  ctx.textAlign="center";
  for(let i=0;i<labels.length;i+=Math.max(1,Math.ceil(labels.length/(w<450?4:8))))ctx.fillText(labels[i],x(i),h-8);
  if(options.band){const b=options.band;if(b.upper.every(Number.isFinite)&&b.lower.every(Number.isFinite)){
      ctx.fillStyle="rgba(119,207,198,0.16)";ctx.beginPath();b.upper.forEach((v,i)=>i?ctx.lineTo(x(i),y(v)):ctx.moveTo(x(i),y(v)));for(let i=b.lower.length-1;i>=0;i--)ctx.lineTo(x(i),y(b.lower[i]));ctx.closePath();ctx.fill();
  }}
  lines.forEach(l=>{
    if(options.percent){const barW=Math.min(20,(w-bounds.l-bounds.r)/Math.max(labels.length,1)*.68);ctx.fillStyle="rgba(100,190,226,.7)";l.values.forEach((v,i)=>{if(Number.isFinite(v))ctx.fillRect(x(i)-barW/2,y(v),barW,Math.max(0,y(0)-y(v)));});return;}
    if(options.area&&l.values.every(Number.isFinite)){const grad=ctx.createLinearGradient(0,bounds.t,0,h-bounds.b);grad.addColorStop(0,"rgba(116,227,207,.25)");grad.addColorStop(1,"rgba(116,227,207,0)");ctx.fillStyle=grad;ctx.beginPath();ctx.moveTo(x(0),y(mn));l.values.forEach((v,i)=>ctx.lineTo(x(i),y(v)));ctx.lineTo(x(l.values.length-1),y(mn));ctx.closePath();ctx.fill();}
    ctx.strokeStyle=l.color;ctx.lineWidth=2.5;ctx.lineJoin="round";ctx.setLineDash(l.dash||[]);ctx.beginPath();let started=false;l.values.forEach((v,i)=>{if(!Number.isFinite(v)){started=false;return;}if(!started){ctx.moveTo(x(i),y(v));started=true;}else ctx.lineTo(x(i),y(v));});ctx.stroke();ctx.setLineDash([]);
  });
}
function updateDayOptions(){
  const select=$("day-select");if(selectedDay!=="next"&&!weather.daily.time.includes(selectedDay))selectedDay="next";
  select.replaceChildren(new Option("Next 24 hours","next"));
  for(const d of weather.daily.time)select.add(new Option(new Date(d+"T12:00:00Z").toLocaleDateString("en",{weekday:"short",month:"short",day:"numeric",timeZone:"UTC"}),d));select.value=selectedDay;
}
function drawHourly(){
  const rows=rowsForDay(weather,selectedDay);currentRows=rows;$("chart-tooltip").hidden=true;
  const isRain=chartVariable==="rain",values=rows.map(r=>isRain?r.rain:!Number.isFinite(r.temperature)?null:unit==="F"?r.temperature*9/5+32:r.temperature);
  draw($("hour-chart"),rows.map(r=>r.time.slice(11,16)),[{values,color:"#74e3cf"}],{area:!isRain,percent:isRain});
  set("hour-description",(selectedDay==="next"?"Next 24 hours":selectedDay)+" · local time");
  $("hour-chart").setAttribute("aria-label",isRain?"Hourly precipitation probability in percent":"Hourly temperature in degrees "+(unit==="C"?"Celsius":"Fahrenheit"));
  $("hour-table").replaceChildren();for(const r of rows){const tr=document.createElement("tr");cell(tr,r.time.replace("T"," "));cell(tr,temp(r.temperature));cell(tr,numeric(r.rain,"%"));$("hour-table").append(tr);}
}
function changeDay(day){selectedDay=day;$("day-select").value=day;document.querySelectorAll(".day").forEach(el=>{const active=el.dataset.date===day;el.classList.toggle("selected",active);el.setAttribute("aria-pressed",String(active));});drawHourly();}
$("day-select").onchange=e=>changeDay(e.target.value);
function changeChart(variable){chartVariable=variable;for(const [id,v] of [["chart-temp","temperature"],["chart-rain","rain"]]){$(id).classList.toggle("active",v===variable);$(id).setAttribute("aria-pressed",String(v===variable));}drawHourly();}
$("chart-temp").onclick=()=>changeChart("temperature");$("chart-rain").onclick=()=>changeChart("rain");
$("hour-chart").addEventListener("pointermove",e=>{
  if(!currentRows.length)return;const rect=e.currentTarget.getBoundingClientRect(),x=e.clientX-rect.left;
  const i=Math.max(0,Math.min(currentRows.length-1,Math.round((x-48)/(rect.width-72)*(currentRows.length-1))));
  const r=currentRows[i],tip=$("chart-tooltip");tip.textContent=r.time.slice(11,16)+" · "+temp(r.temperature)+" · rain "+numeric(r.rain,"%");tip.hidden=false;
  tip.style.left=Math.max(0,Math.min(rect.width-tip.offsetWidth,x+12))+"px";tip.style.top="14px";
});
$("hour-chart").addEventListener("pointerleave",()=>$("chart-tooltip").hidden=true);
function render(){
  set("location",city.name+", "+city.country);set("source",isLive?"Live provider forecast · "+weather.timezone:"Illustrative offline demo · not current weather");set("hero-label",isLive?"Provider conditions":"Demo conditions");
  const c=weather.current,d=weather.daily, rows=hourlyRows(weather), [name,icon]=condition(c.weather_code);
  document.querySelector(".hero").dataset.scene=sceneForCode(c.weather_code);set("temperature",temp(c.temperature_2m));set("condition",name);set("weather-symbol",icon);set("feels","Feels like "+temp(c.apparent_temperature));set("high",temp(d.temperature_2m_max[0]));set("low",temp(d.temperature_2m_min[0]));set("humidity",numeric(c.relative_humidity_2m,"%"));set("wind",numeric(c.wind_speed_10m," km/h"));set("rain",numeric(rows[0]?.rain,"%"));set("local-time",String(c.time).slice(11,16));set("timezone",weather.timezone);
  const days=$("daily");days.replaceChildren();
  d.time.forEach((date,i)=>{const el=document.createElement("button");el.type="button";el.className="day";el.dataset.date=date;el.onclick=()=>changeDay(date);el.setAttribute("aria-pressed",String(selectedDay===date));el.classList.toggle("selected",selectedDay===date);const label=document.createElement("p");label.textContent=new Date(date+"T12:00:00Z").toLocaleDateString("en",{weekday:"short",month:"short",day:"numeric",timeZone:"UTC"});const ico=document.createElement("span");ico.className="ico";const [desc,symbol]=condition(d.weather_code[i]);ico.textContent=symbol;ico.title=desc;ico.setAttribute("aria-label",desc);const high=document.createElement("strong");high.textContent=temp(d.temperature_2m_max[i]);const low=document.createElement("small");low.textContent="Low "+temp(d.temperature_2m_min[i]);const rain=document.createElement("div");rain.className="precip";rain.textContent="Rain "+numeric(d.precipitation_probability_max[i],"%");el.append(label,ico,high,low,rain);days.append(el);});
  updateDayOptions();drawHourly();renderFavorites();
}
async function live(next){
  request?.abort();const controller=new AbortController();request=controller;
  city=next;selectedDay="next";weather=demoWeather(city);isLive=false;render();set("status","Loading live forecast…");$("refresh").disabled=true;
  const timeout=setTimeout(()=>controller.abort(),12000);
  try{const data=validateForecast(await fetchJson(forecastUrl(next),controller.signal));if(request!==controller)return;weather=data;isLive=true;render();set("status","Live provider data received.");}
  catch(e){if(request!==controller)return;set("status","Live data unavailable. Showing clearly labelled illustrative demo instead.");}
  finally{clearTimeout(timeout);if(request===controller)$("refresh").disabled=false;}
}
$("presets").addEventListener("click",e=>{const name=e.target.dataset.city;if(name)live(cities[name]);});
$("refresh").addEventListener("click",()=>live(city));
$("search-form").addEventListener("submit",async e=>{
  e.preventDefault();searchRequest?.abort();const controller=new AbortController();searchRequest=controller;
  const q=$("search").value.trim();if(q.length<2)return;
  $("results").hidden=true;set("status","Searching cities…");
  const timeout=setTimeout(()=>controller.abort(),12000);
  try{const params=new URLSearchParams({name:q,count:"6",language:"en",format:"json"});const data=await fetchJson("https://geocoding-api.open-meteo.com/v1/search?"+params,controller.signal);
    if(searchRequest!==controller)return;
    $("results").replaceChildren();
    if(!Array.isArray(data.results)||!data.results.some(validSavedLocation)){set("status","No cities found. Try a different name.");return;}
    for(const place of data.results.filter(validSavedLocation)){const b=document.createElement("button");b.type="button";b.textContent=[place.name,place.admin1,place.country].filter(Boolean).join(", ");b.addEventListener("click",()=>{$("results").hidden=true;$("search").value="";live(place);});$("results").append(b);}
    $("results").hidden=false;set("status","Choose a matching location.");
  }catch(err){if(searchRequest===controller)set("status","City search unavailable. Try a preset or retry when online.");}finally{clearTimeout(timeout);}
});
document.addEventListener("click",e=>{if(!$("search-form").contains(e.target))$("results").hidden=true;});
document.addEventListener("keydown",e=>{if(e.key==="Escape")$("results").hidden=true;});
function changeUnit(next){unit=next;for(const [id,u] of [["celsius","C"],["fahrenheit","F"]]){$(id).classList.toggle("active",u===unit);$(id).setAttribute("aria-pressed",String(u===unit));}render();}
$("celsius").onclick=()=>changeUnit("C");$("fahrenheit").onclick=()=>changeUnit("F");
$("export").onclick=()=>{const blob=new Blob([csv(rowsForDay(weather,selectedDay))],{type:"text/csv"}),url=URL.createObjectURL(blob),a=document.createElement("a");a.href=url;a.download="climatecast-"+city.name.replace(/[^a-z0-9-]/gi,"-")+"-"+(isLive?"provider":"DEMO")+".csv";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
function renderModel(){
  if(!report)return;const result=report.horizons[horizon],selected=result.selected_model,series=algorithm==="selected"?selected:algorithm, active=result.models[series];
  set("model-source",report.source);set("dataset-size",report.observations.toLocaleString()+" hourly observations");set("selected-model",modelNames[selected]);set("mae",active.test.mae_c.toFixed(2)+" °C");set("rmse",active.test.rmse_c.toFixed(2)+" °C");set("coverage",active.test_coverage_pct.toFixed(1)+"%");
  for(const [id,key] of [["train-size","train_rows"],["valid-size","validation_rows"],["test-size","test_rows"]])set(id,result[key].toLocaleString());
  const split=$("split-bar");split.replaceChildren();for(const [cls,count] of [["train",result.train_rows],["valid",result.validation_rows],["test",result.test_rows]]){const p=document.createElement("span");p.className=cls;p.style.flex=String(count);p.title=cls+": "+count;split.append(p);}
  const bars=$("benchmark-bars");bars.replaceChildren();$("benchmark-table").replaceChildren();
  const entries=Object.entries(result.models),max=Math.max(...entries.map(([,m])=>m.test.mae_c),.01);
  for(const [name,m] of entries){
    const row=document.createElement("div");row.className="benchmark-row"+(name===selected?" selected":"");const title=document.createElement("span");title.textContent=modelNames[name];const bar=document.createElement("div");bar.className="bar";const fill=document.createElement("div");fill.className="bar-fill";fill.style.width=(100*m.test.mae_c/max)+"%";bar.append(fill);const val=document.createElement("strong");val.textContent=m.test.mae_c.toFixed(2);row.append(title,bar,val);bars.append(row);
    const tr=document.createElement("tr");for(const v of [modelNames[name],m.validation.mae_c.toFixed(2),m.test.rmse_c.toFixed(2),m.test_coverage_pct.toFixed(1)+"%"])cell(tr,v);$("benchmark-table").append(tr);
  }
  const rows=result.sample, radius=active.interval_half_width_c,upper=rows.map(r=>r[series]+radius),lower=rows.map(r=>r[series]-radius);
  set("prediction-description",horizon+"-hour horizon · "+modelNames[series]+" · last "+rows.length+" predictions · UTC");
  $("model-table").replaceChildren();rows.forEach((r,i)=>{const tr=document.createElement("tr");for(const v of [r.time.slice(0,16).replace("T"," "),r.actual,r[series],lower[i].toFixed(2),upper[i].toFixed(2)])cell(tr,v);$("model-table").append(tr);});
  const lines=[{values:rows.map(r=>r.actual),color:"#7be3ce"},{values:rows.map(r=>r[series]),color:"#a4baff"}];if(series!=="persistence")lines.push({values:rows.map(r=>r.persistence),color:"#f4b46e",dash:[4,4]});
  draw($("model-chart"),rows.map(r=>r.time.slice(5,10)+" "+r.time.slice(11,13)+"h"),lines,{band:$("show-band").checked?{lower,upper}:null});
  const hist=report.monthly;draw($("history-chart"),hist.map(r=>r.month.slice(2)),[{values:hist.map(r=>r.mean),color:"#7be3ce"}],{band:{lower:hist.map(r=>r.min),upper:hist.map(r=>r.max)}});
  $("history-table").replaceChildren();for(const r of hist){const tr=document.createElement("tr");for(const v of [r.month,r.mean,r.min,r.max,r.count])cell(tr,v);$("history-table").append(tr);}
}
$("horizons").addEventListener("click",e=>{if(!e.target.dataset.horizon)return;horizon=e.target.dataset.horizon;for(const b of $("horizons").querySelectorAll("button")){const active=b.dataset.horizon===horizon;b.classList.toggle("active",active);b.setAttribute("aria-pressed",String(active));}renderModel();});
$("algorithm").onchange=e=>{algorithm=e.target.value;renderModel();};$("show-band").onchange=renderModel;
async function loadModel(){try{report=await fetchJson("./model/research.json");renderModel();}catch(e){report=null;set("model-source","Research evaluation data unavailable");}}
document.querySelectorAll(".nav").forEach(b=>b.addEventListener("click",()=>{view=b.dataset.view;document.querySelectorAll(".nav").forEach(n=>n.classList.toggle("active",n===b));$("forecast").hidden=view!=="forecast";$("lab").hidden=view!=="lab";if(view==="lab"){if(report)renderModel();else loadModel();}else render();}));
window.addEventListener("resize",()=>view==="forecast"?render():renderModel());
render();
