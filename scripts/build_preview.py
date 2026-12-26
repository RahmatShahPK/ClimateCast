"""Build a self-contained HTML preview from the application source and research JSON."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def build():
    html=(ROOT/"index.html").read_text()
    css=(ROOT/"styles.css").read_text()
    weather=(ROOT/"weather.js").read_text().replace("export function ","function ").replace("export async function ","async function ").replace("export const ","const ")
    app=(ROOT/"app.js").read_text().split("\n",1)[1]
    evaluation=json.loads((ROOT/"model"/"research.json").read_text())
    # JSON can contain untrusted data labels after a custom benchmark. Escape HTML script close sequence.
    serialized=json.dumps(evaluation,ensure_ascii=True).replace("<","\\u003c")
    app=app.replace('report=await fetchJson("./model/research.json")','report=embeddedResearch')
    html=html.replace('<link rel="stylesheet" href="styles.css">',"<style>"+css+"</style>")
    html=html.replace('<a class="outline link-button" href="model/research.json" download>↓ Evaluation JSON</a>','<button id="download-research" class="outline">↓ Evaluation JSON</button>')
    handler='''document.getElementById("download-research").onclick=()=>{const url=URL.createObjectURL(new Blob([JSON.stringify(embeddedResearch,null,2)],{type:"application/json"}));const a=document.createElement("a");a.href=url;a.download="climatecast-research.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};'''
    html=html.replace('<script type="module" src="app.js"></script>',"<script>\nconst embeddedResearch="+serialized+";\n"+weather+"\n"+app+"\n"+handler+"\n</script>")
    (ROOT/"preview.html").write_text(html)
if __name__=="__main__":build()
